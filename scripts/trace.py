"""추적표 생성기. 흩어진 파일을 읽어 docs/generated/trace.md 를 만든다.

    python scripts/trace.py            # docs/generated/trace.md 를 다시 쓴다
    python scripts/trace.py --check    # 쓰지 않고 검사만 (scripts/check_all.py 가 부른다)
    python scripts/trace.py --root <폴더> --out <파일>   # 다른 폴더를 읽는다 (테스트용)

추적표는 원본이 아니라 "보기"다. 이 파일이 만든 결과를 손으로 수정하지 않는다.
틀린 줄이 있으면 원본(승인본·테스트 이름·코드 주석·검증 기록·CHK.md)이나 이 스크립트를 수정하고 다시 만든다.

읽는 곳 (모두 이름 규칙으로 잇는다: docs/guides/이름-규칙.md의 '테스트')
  docs/approved/업무이름-vN.md  업무마다 명세 하나. 그 안의 '## REQ-xx 기능 이름' 절이 요구 하나이고, 절 안의 수용 기준에서
                               AC ID 를 읽는다. 버전이 여러 개면 가장 높은 파일을 읽는다. 요구의 버전은 '변경 이력' 표에
                               그 요구가 마지막으로 적힌 버전이다 (바뀌지 않은 기능은 v1 그대로).
  docs/contracts/*.md          '## 함수' 절 표의 함수 이름과 '요구' 칸의 REQ ID
  tests/**/test_*.py           test_AC_05_1_… → AC-05-1 (parametrize 가 글자 목록이면 실행 수도 센다),
                               test_보조_… 수, 파일 머리의 '기준: docs/approved/업무이름-vN.md의 REQ-xx'
  app/**/*.py                  파일 안에 적힌 요구 ID (REQ-05, REQ-C01~C04 처럼 물결 범위도 편다)
  docs/plans/*.md              파일 이름 업무이름-vN-plan.md (그 명세의 모든 요구), 없으면 첫 제목 줄의 REQ ID
  docs/verification/*.md       파일 이름 업무이름-vN-result.md
  docs/CHK.md                  상태가 '결정'이 아닌 줄의 '관련 요구사항' 칸
  tests/acceptance/*.csv       전이표 테스트 데이터 (st10 → ST-10)

지키는 것
  - 표준 라이브러리만 쓴다 (Windows 에서도 같은 명령. 한글이 깨지면 PowerShell 에서 $env:PYTHONUTF8=1).
  - 결정적 출력: 같은 파일이면 같은 결과. 생성 시각·커밋 번호를 넣지 않고, 모든 목록을 정렬한다.
  - 사람이 판정할 것(테스트가 AC 를 정말 확인하나, 검증 기록의 판정)은 만들지 않는다. 연결 후보만 보인다.

종료 코드: 테스트가 어느 승인본에도 없는 AC 번호를 가리키면 1 (이름 오타·기존 번호: 사람이 봐야 한다). 그 밖에는 0.
"""
from __future__ import annotations

import argparse
import ast
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("docs/generated/trace.md")

SPEC_FILE = re.compile(r"^(.+)-v(\d+)\.md$")
RESULT_FILE = re.compile(r"^(.+)-v(\d+)-result\.md$")
PLAN_FILE = re.compile(r"^(.+)-v\d+-plan\.md$")
AC_ROW = re.compile(r"^(?:\|\s*|- )(AC-[A-Z]?\d+-\d+)\b")
# test_AC_05_1_… → AC-05-1. 한 테스트가 여러 AC 를 맡으면 번호를 잇는다: test_AC_D03_1_2_… → AC-D03-1, AC-D03-2
AC_TEST = re.compile(r"^test_AC_([A-Z]?\d+)((?:_\d+)+)(?:_|$)")
BASIS = re.compile(r"docs/approved/([\w가-힣]+)-v(\d+)\.md")
# REQ-05, REQ-C01~C04, REQ-C01~REQ-C04, REQ-05~08, REQ-05·07·08
REQ_REF = re.compile(r"REQ-([A-Z]?)(\d{2})((?:\s*[~·]\s*(?:REQ-)?[A-Z]?\d{2})*)")
REQ_TAIL = re.compile(r"\s*([~·])\s*(?:REQ-)?([A-Z]?)(\d{2})")
SECTION = re.compile(r"^## (REQ-[A-Z]?\d+)\s+(.*?)\s*$")
CHANGE = re.compile(r"^\|\s*v(\d+)\s*\|([^|]*)\|")          # 변경 이력 표: | 버전 | 바뀐 기능 | 바뀐 내용 |


def _req_ids(text: str) -> list[str]:
    """글 속의 요구 ID 를 모두 (물결 범위는 펼쳐서). 순서대로, 겹침 없이."""
    found: list[str] = []
    for m in REQ_REF.finditer(text):
        pre, last = m.group(1), int(m.group(2))
        ids = [f"REQ-{pre}{last:02d}"]
        for sep, pre2, num in REQ_TAIL.findall(m.group(3)):
            if (pre2 or pre) != pre:            # 'REQ-05·C01' 처럼 업무가 바뀌면 거기서 멈춘다
                break
            n = int(num)
            ids += [f"REQ-{pre}{k:02d}" for k in range(last + 1, n + 1)] if sep == "~" else [f"REQ-{pre}{n:02d}"]
            last = n
        for i in ids:
            if i not in found:
                found.append(i)
    return found


def _rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


@dataclass
class Req:
    rid: str
    versions: dict[int, str] = field(default_factory=dict)       # 이 요구가 바뀐 버전 → 파일
    acs: dict[int, list[str]] = field(default_factory=dict)      # 버전 → AC 목록
    title: str = ""
    file: str = ""                                                # 지금 따르는 명세 파일 (버전이 가장 높은 것)
    spec: str = ""                                                # 명세 이름 (고객사관리 …)

    @property
    def latest(self) -> int:
        return max(self.versions)


@dataclass
class TestFn:
    file: str
    name: str
    runs: str          # parametrize 실행 수 ("1", "3", "?")


@dataclass
class Data:
    reqs: dict[str, Req]
    tests_by_ac: dict[str, list[TestFn]]
    test_files: dict[str, dict]              # 파일 → {"ac": n, "aux": n, "other": n, "basis": [...]}
    contract_fns: dict[str, list[str]]       # REQ → ["journal-sign.md reject", …]
    code_by_req: dict[str, list[str]]        # REQ → [파일]
    code_without_req: list[str]
    plans_by_req: dict[str, list[str]]
    results: dict[tuple[str, int], str]      # (명세 이름, 버전) → 파일
    open_chk: dict[str, list[str]]           # REQ → [CHK-xx (상태)]
    transitions: list[tuple[str, str, int, str, str]]   # (ST, csv, 줄 수, 테스트 파일, 검증 파일)


# ── 읽기 ───────────────────────────────────────────────
def split_spec(text: str) -> dict[str, tuple[str, str]]:
    """명세 하나를 기능별로 나눈다: 요구 ID → (이름, 절의 본문)"""
    out: dict[str, tuple[str, list[str]]] = {}
    cur = None
    for line in text.splitlines():
        m = SECTION.match(line)
        if m:
            cur = m.group(1)
            out[cur] = (m.group(2), [])
        elif line.startswith("## "):
            cur = None
        elif cur:
            out[cur][1].append(line)
    return {k: (title, "\n".join(body) + "\n") for k, (title, body) in out.items()}


def read_approved(root: Path) -> dict[str, Req]:
    reqs: dict[str, Req] = {}
    folder = root / "docs" / "approved"
    found = [(m.group(1), int(m.group(2)), p) for p in (folder.glob("*.md") if folder.exists() else []) if (m := SPEC_FILE.match(p.name))]
    for name, ver, p in sorted(found, key=lambda x: (x[0], x[1])):
        text = _read(p)
        changed = {rid for m in map(CHANGE.match, text.splitlines()) if m and int(m.group(1)) == ver for rid in _req_ids(m.group(2))}
        for rid, (title, body) in split_spec(text).items():
            r = reqs.setdefault(rid, Req(rid))
            r.title, r.file, r.spec = title, _rel(root, p), name
            if not r.versions or rid in changed:             # 처음 나온 버전이거나 이 버전에서 바뀐 기능
                r.versions[ver] = _rel(root, p)
            r.acs[r.latest] = sorted({a.group(1) for a in map(AC_ROW.match, body.splitlines()) if a}, key=_ac_key)
    return reqs


def _ac_key(ac: str) -> tuple:
    _, mid, num = ac.split("-")
    return (mid.rjust(4, "0"), int(num))


def _literal_len(node: ast.AST, consts: dict[str, ast.AST]) -> int | None:
    if isinstance(node, ast.Name) and node.id in consts:
        node = consts[node.id]
    if isinstance(node, (ast.List, ast.Tuple)):
        return len(node.elts)
    return None


def _runs(fn: ast.FunctionDef, consts: dict[str, ast.AST]) -> str:
    total = 1
    for d in fn.decorator_list:
        if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "parametrize":
            values = d.args[1] if len(d.args) > 1 else next((k.value for k in d.keywords if k.arg == "argvalues"), None)
            n = _literal_len(values, consts) if values is not None else None
            if n is None:
                return "?"
            total *= n
    return str(total)


def read_tests(root: Path) -> tuple[dict[str, list[TestFn]], dict[str, dict]]:
    by_ac: dict[str, list[TestFn]] = {}
    files: dict[str, dict] = {}
    folder = root / "tests"
    for p in sorted(folder.rglob("test_*.py")) if folder.exists() else []:
        rel = _rel(root, p)
        tree = ast.parse(_read(p), filename=rel)
        consts = {t.id: n.value for n in tree.body if isinstance(n, ast.Assign)
                  for t in n.targets if isinstance(t, ast.Name)}
        doc = ast.get_docstring(tree) or ""
        info = {"ac": 0, "aux": 0, "other": 0,
                "basis": sorted({f"{m.group(1)}-v{m.group(2)}" for m in BASIS.finditer(doc)})}
        for fn in tree.body:
            if not isinstance(fn, ast.FunctionDef) or not fn.name.startswith("test_"):
                continue
            m = AC_TEST.match(fn.name)
            if m:
                info["ac"] += 1
                for num in m.group(2).strip("_").split("_"):
                    ac = f"AC-{m.group(1)}-{num}"
                    by_ac.setdefault(ac, []).append(TestFn(rel, fn.name, _runs(fn, consts)))
            elif fn.name.startswith("test_보조_"):
                info["aux"] += 1
            else:
                info["other"] += 1
        files[rel] = info
    return by_ac, files


def read_contracts(root: Path) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    folder = root / "docs" / "contracts"
    for p in sorted(folder.glob("*.md")) if folder.exists() else []:
        in_fn = False
        for line in _read(p).splitlines():
            if line.startswith("## "):
                in_fn = line.startswith("## 함수")
                continue
            if not in_fn or not line.startswith("|") or line.startswith("|---"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2 or cells[0] == "함수":
                continue
            names = [n.split("(")[0].strip() for n in cells[0].split(" / ")]
            for rid in _req_ids(cells[1]):
                for n in names:
                    item = f"{p.name} {n}"
                    if item not in out.setdefault(rid, []):
                        out[rid].append(item)
    return out


def read_code(root: Path) -> tuple[dict[str, list[str]], list[str]]:
    by_req: dict[str, list[str]] = {}
    without: list[str] = []
    folder = root / "app"
    for p in sorted(folder.rglob("*.py")) if folder.exists() else []:
        text = _read(p)
        if not text.strip():                    # 빈 __init__.py
            continue
        rel = _rel(root, p)
        ids = _req_ids(text)
        if not ids:
            without.append(rel)
        for rid in ids:
            by_req.setdefault(rid, []).append(rel)
    return by_req, without


def read_plans(root: Path, reqs: dict[str, Req]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    folder = root / "docs" / "plans"
    for p in sorted(folder.glob("*.md")) if folder.exists() else []:
        rel = _rel(root, p)
        m = PLAN_FILE.match(p.name)
        ids = [r.rid for r in reqs.values() if m and r.spec == m.group(1)]
        if not ids:
            first = next((ln for ln in _read(p).splitlines() if ln.startswith("# ")), "")
            ids = _req_ids(first)
        for rid in ids:
            out.setdefault(rid, []).append(rel)
    return out


def read_results(root: Path) -> dict[tuple[str, int], str]:
    out: dict[tuple[str, int], str] = {}
    folder = root / "docs" / "verification"
    for p in sorted(folder.glob("*.md")) if folder.exists() else []:
        m = RESULT_FILE.match(p.name)
        if m:
            out[(m.group(1), int(m.group(2)))] = _rel(root, p)
    return out


def read_open_chk(root: Path) -> dict[str, list[str]]:
    """CHK.md 표에서 '결정'이 아닌 줄. '관련 요구사항' 칸의 REQ ID 와 업무 이름을 요구로 편다."""
    out: dict[str, list[str]] = {}
    p = root / "docs" / "CHK.md"
    if not p.exists():
        return out
    header: list[str] = []
    for line in _read(p).splitlines():
        if not line.startswith("|") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "ID":
            header = cells
            continue
        if not header or not cells[0].startswith("CHK-") or len(cells) != len(header):
            continue
        row = dict(zip(header, cells))
        state = row.get("상태", "").replace("*", "")
        if state == "결정":
            continue
        target = row.get("관련 요구사항", "")
        # 'REQ-05~08, E02~E03, D01~D03' 처럼 앞의 REQ- 를 생략한 조각도 편다
        target = re.sub(r"(?<![A-Z-])([CDE]\d{2})", r"REQ-\1", target)
        ids = _req_ids(target)
        for word, prefix in (("고객사", "C"), ("영업비용", "E"), ("근태", "D"), ("공지사항", "N"), ("일정", "S")):
            if word in target and not any(i.startswith(f"REQ-{prefix}") for i in ids):
                ids.append(f"REQ-{prefix}*")
        for rid in ids:
            out.setdefault(rid, []).append(f"{cells[0]} ({state})")
    return out


def read_transitions(root: Path) -> list[tuple[str, str, int, str, str]]:
    out = []
    folder = root / "tests" / "acceptance"
    for p in sorted(folder.glob("st*_transitions.csv")) if folder.exists() else []:
        num = re.match(r"st(\d+)_", p.name).group(1)
        st = f"ST-{num}"
        with p.open(encoding="utf-8", newline="") as f:
            rows = sum(1 for _ in csv.DictReader(f))
        test = root / "tests" / f"test_st{num}_transitions.py"
        res = root / "docs" / "verification" / f"{st}-result.md"
        out.append((st, _rel(root, p), rows, _rel(root, test) if test.exists() else "—",
                    _rel(root, res) if res.exists() else "—"))
    return out


def collect(root: Path) -> Data:
    reqs = read_approved(root)
    by_ac, files = read_tests(root)
    code, without = read_code(root)
    return Data(reqs, by_ac, files, read_contracts(root), code, without, read_plans(root, reqs),
                read_results(root), read_open_chk(root), read_transitions(root))


# ── 연결이 끊어진 곳 ────────────────────────────────────────
def broken(d: Data) -> dict[str, list[tuple]]:
    latest_acs = {ac: r.rid for r in d.reqs.values() for ac in r.acs.get(r.latest, [])}
    old_acs = {ac: f"{r.rid}-v{v}" for r in d.reqs.values() for v, acs in r.acs.items()
               if v != r.latest for ac in acs if ac not in latest_acs}
    down = [(r.rid, f"v{r.latest}", ac) for r in _sorted_reqs(d) for ac in r.acs.get(r.latest, [])
            if ac not in d.tests_by_ac]
    up_tests = []
    for ac in sorted(d.tests_by_ac, key=_ac_key):
        if ac in latest_acs:
            continue
        why = f"기존 승인본({old_acs[ac]})에만 있는 AC" if ac in old_acs else "어느 승인본에도 없는 AC"
        for t in d.tests_by_ac[ac]:
            up_tests.append((f"{t.file}::{t.name}", ac, why))
    up_code = [(rid, ", ".join(files)) for rid, files in sorted(d.code_by_req.items(), key=lambda x: _req_key(x[0]))
               if rid not in d.reqs]
    no_result = [(r.rid, f"v{r.latest}", f"docs/verification/{r.spec}-v{r.latest}-result.md")
                 for r in _sorted_reqs(d) if (r.spec, r.latest) not in d.results]
    return {"down": down, "up_tests": up_tests, "up_code": up_code,
            "no_req_code": [(f,) for f in d.code_without_req], "no_result": no_result}


def _req_key(rid: str) -> tuple:
    body = rid[4:]
    return (body[0] if body[0].isalpha() else "", body.lstrip("CDE*"))


def _sorted_reqs(d: Data) -> list[Req]:
    return [d.reqs[k] for k in sorted(d.reqs, key=_req_key)]


# ── 쓰기 ───────────────────────────────────────────────
def _cell(items: list[str]) -> str:
    return "<br>".join(items) if items else "—"


def render(d: Data) -> str:
    b = broken(d)
    L: list[str] = []
    w = L.append
    w("# 추적표 (생성본)")
    w("")
    w("> 이 파일은 `python scripts/trace.py` 가 만든다. **손으로 수정하지 않는다.** 틀린 줄은 원본(승인본·테스트 이름·코드 주석·검증 기록·CHK.md)을 수정하고 다시 만든다.")
    w("> 이름 규칙으로 찾은 **연결 후보**다. 테스트가 그 AC 를 정말 확인하는지, 검증 기록의 판정이 맞는지는 사람이 본다.")
    w("")
    w("## 1. 요약: 요구 한 줄")
    w("| 요구 | 이름 | 최신 승인본 | 기존 버전 | AC | 테스트 이어진 AC | 테스트 함수 (실행 수) | 계약 함수 | 코드 파일 | 계획 | 검증 기록 (최신) | 걸린 미결 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in _sorted_reqs(d):
        acs = r.acs.get(r.latest, [])
        tests = list({(t.file, t.name): t for ac in acs for t in d.tests_by_ac.get(ac, [])}.values())  # 여러 AC 를 맡은 테스트는 한 번
        runs = [t.runs for t in tests]
        run_txt = str(sum(int(x) for x in runs)) if runs and "?" not in runs else ("?" if runs else "0")
        olds = [f"v{v}" for v in sorted(r.versions) if v != r.latest]
        chk = d.open_chk.get(r.rid, []) + d.open_chk.get(f"REQ-{r.rid[4]}*", []) if r.rid[4].isalpha() else d.open_chk.get(r.rid, [])
        w(f"| {r.rid} | {r.title or '—'} | {r.file} | {', '.join(olds) or '—'} | {len(acs)} "
          f"| {sum(1 for ac in acs if ac in d.tests_by_ac)} | {len(tests)} ({run_txt}) "
          f"| {len(d.contract_fns.get(r.rid, []))} | {len(d.code_by_req.get(r.rid, []))} "
          f"| {_cell(d.plans_by_req.get(r.rid, []))} | {d.results.get((r.spec, r.latest), '없음')} | {_cell(sorted(set(chk)))} |")
    w("")
    w("## 2. 상세: 요구마다 AC 한 줄")
    for r in _sorted_reqs(d):
        w(f"### {r.rid} v{r.latest}: {r.title or '(제목 없음)'}")
        w(f"- 승인본: {r.file}" + (f" (기존 버전: {', '.join(r.versions[v] for v in sorted(r.versions) if v != r.latest)})" if len(r.versions) > 1 else ""))
        w(f"- 계약: {', '.join(d.contract_fns.get(r.rid, [])) or '—'}")
        w(f"- 코드: {', '.join(d.code_by_req.get(r.rid, [])) or '—'}")
        w("")
        w("| AC | 테스트 (파일::함수) | 실행 수 |")
        w("|---|---|---|")
        for ac in r.acs.get(r.latest, []):
            ts = d.tests_by_ac.get(ac, [])
            w(f"| {ac} | {_cell([f'{t.file}::{t.name}' for t in ts])} | {_cell([t.runs for t in ts])} |")
        w("")
    w("## 3. 테스트 파일")
    w("| 파일 | AC 테스트 | 보조 테스트 | 그 밖의 테스트 | 머리의 기준 승인본 |")
    w("|---|---|---|---|---|")
    for f, info in sorted(d.test_files.items()):
        w(f"| {f} | {info['ac']} | {info['aux']} | {info['other']} | {', '.join(info['basis']) or '—'} |")
    w("")
    w("## 4. 전이표 테스트")
    w("| 전이표 | 테스트 데이터 | 줄 | 테스트 | 검증 기록 |")
    w("|---|---|---|---|---|")
    for st, c, n, t, res in d.transitions:
        w(f"| {st} | {c} | {n} | {t} | {res} |")
    w("")
    w("## 5. 연결이 끊어진 곳")
    w("사람이 한 줄씩 보고 **수정할 것 / 그대로 둘 것(이유)** 을 정한다. 이 표만 보고 '빠졌다'고 단정하지 않는다.")
    w("")
    w(f"### 5.1 아래로: AC 인데 테스트 없음 ({len(b['down'])}건)")
    _table(w, ["요구", "버전", "AC"], b["down"])
    w(f"### 5.2 위로: 테스트가 없는 AC 번호를 가리킴 ({len(b['up_tests'])}건)")
    _table(w, ["테스트", "가리키는 AC", "왜"], b["up_tests"])
    w(f"### 5.3 위로: 코드가 승인본 없는 요구 ID 를 적음 ({len(b['up_code'])}건)")
    _table(w, ["요구 ID", "코드 파일"], b["up_code"])
    w(f"### 5.4 위로: 요구 ID 가 하나도 없는 코드 파일 ({len(b['no_req_code'])}건)")
    w("저장소 계층(app/repository)은 서비스를 거쳐 요구에 이어지는 것이 규칙이다. 화면·서비스 파일이 여기 있으면 명세 없이 만든 것인지 본다.")
    w("")
    _table(w, ["파일"], b["no_req_code"])
    w(f"### 5.5 검증 기록 없음: 최신 승인본의 결과 파일이 없음 ({len(b['no_result'])}건)")
    _table(w, ["요구", "버전", "있어야 할 파일"], b["no_result"])
    return "\n".join(L) + "\n"


def _table(w, head: list[str], rows: list[tuple]) -> None:
    if not rows:
        w("없음")
        w("")
        return
    w("| " + " | ".join(head) + " |")
    w("|" + "---|" * len(head))
    for row in rows:
        w("| " + " | ".join(str(c) for c in row) + " |")
    w("")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="추적표 생성 (docs/generated/trace.md)")
    p.add_argument("--root", default=str(ROOT), help="읽을 저장소 폴더 (기본: 이 저장소)")
    p.add_argument("--out", default=None, help="쓸 파일 (기본: <root>/docs/generated/trace.md)")
    p.add_argument("--check", action="store_true", help="파일을 쓰지 않고, 지금 파일이 최신인지와 연결이 끊어진 곳만 알려 준다")
    a = p.parse_args(argv)
    root = Path(a.root).resolve()
    out = Path(a.out) if a.out else root / OUT
    d = collect(root)
    text = render(d)
    b = broken(d)
    L: list[str] = []
    w = L.append
    w("# 추적표 (생성본)")
    w("")
    w("> 이 파일은 `python scripts/trace.py` 가 만든다. **손으로 수정하지 않는다.** 틀린 줄은 원본(승인본·테스트 이름·코드 주석·검증 기록·CHK.md)을 수정하고 다시 만든다.")
    w("> 이름 규칙으로 찾은 **연결 후보**다. 테스트가 그 AC 를 정말 확인하는지, 검증 기록의 판정이 맞는지는 사람이 본다.")
    w("")
    w("## 1. 요약: 요구 한 줄")
    w("| 요구 | 이름 | 최신 승인본 | 기존 버전 | AC | 테스트 이어진 AC | 테스트 함수 (실행 수) | 계약 함수 | 코드 파일 | 계획 | 검증 기록 (최신) | 걸린 미결 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in _sorted_reqs(d):
        acs = r.acs.get(r.latest, [])
        tests = list({(t.file, t.name): t for ac in acs for t in d.tests_by_ac.get(ac, [])}.values())  # 여러 AC 를 맡은 테스트는 한 번
        runs = [t.runs for t in tests]
        run_txt = str(sum(int(x) for x in runs)) if runs and "?" not in runs else ("?" if runs else "0")
        olds = [f"v{v}" for v in sorted(r.versions) if v != r.latest]
        chk = d.open_chk.get(r.rid, []) + d.open_chk.get(f"REQ-{r.rid[4]}*", []) if r.rid[4].isalpha() else d.open_chk.get(r.rid, [])
        w(f"| {r.rid} | {r.title or '—'} | {r.file} | {', '.join(olds) or '—'} | {len(acs)} "
          f"| {sum(1 for ac in acs if ac in d.tests_by_ac)} | {len(tests)} ({run_txt}) "
          f"| {len(d.contract_fns.get(r.rid, []))} | {len(d.code_by_req.get(r.rid, []))} "
          f"| {_cell(d.plans_by_req.get(r.rid, []))} | {d.results.get((r.spec, r.latest), '없음')} | {_cell(sorted(set(chk)))} |")
    w("")
    w("## 2. 상세: 요구마다 AC 한 줄")
    for r in _sorted_reqs(d):
        w(f"### {r.rid} v{r.latest}: {r.title or '(제목 없음)'}")
        w(f"- 승인본: {r.file}" + (f" (기존 버전: {', '.join(r.versions[v] for v in sorted(r.versions) if v != r.latest)})" if len(r.versions) > 1 else ""))
        w(f"- 계약: {', '.join(d.contract_fns.get(r.rid, [])) or '—'}")
        w(f"- 코드: {', '.join(d.code_by_req.get(r.rid, [])) or '—'}")
        w("")
        w("| AC | 테스트 (파일::함수) | 실행 수 |")
        w("|---|---|---|")
        for ac in r.acs.get(r.latest, []):
            ts = d.tests_by_ac.get(ac, [])
            w(f"| {ac} | {_cell([f'{t.file}::{t.name}' for t in ts])} | {_cell([t.runs for t in ts])} |")
        w("")
    w("## 3. 테스트 파일")
    w("| 파일 | AC 테스트 | 보조 테스트 | 그 밖의 테스트 | 머리의 기준 승인본 |")
    w("|---|---|---|---|---|")
    for f, info in sorted(d.test_files.items()):
        w(f"| {f} | {info['ac']} | {info['aux']} | {info['other']} | {', '.join(info['basis']) or '—'} |")
    w("")
    w("## 4. 전이표 테스트")
    w("| 전이표 | 테스트 데이터 | 줄 | 테스트 | 검증 기록 |")
    w("|---|---|---|---|---|")
    for st, c, n, t, res in d.transitions:
        w(f"| {st} | {c} | {n} | {t} | {res} |")
    w("")
    w("## 5. 연결이 끊어진 곳")
    w("사람이 한 줄씩 보고 **수정할 것 / 그대로 둘 것(이유)** 을 정한다. 이 표만 보고 '빠졌다'고 단정하지 않는다.")
    w("")
    w(f"### 5.1 아래로: AC 인데 테스트 없음 ({len(b['down'])}건)")
    _table(w, ["요구", "버전", "AC"], b["down"])
    w(f"### 5.2 위로: 테스트가 없는 AC 번호를 가리킴 ({len(b['up_tests'])}건)")
    _table(w, ["테스트", "가리키는 AC", "왜"], b["up_tests"])
    w(f"### 5.3 위로: 코드가 승인본 없는 요구 ID 를 적음 ({len(b['up_code'])}건)")
    _table(w, ["요구 ID", "코드 파일"], b["up_code"])
    w(f"### 5.4 위로: 요구 ID 가 하나도 없는 코드 파일 ({len(b['no_req_code'])}건)")
    w("저장소 계층(app/repository)은 서비스를 거쳐 요구에 이어지는 것이 규칙이다. 화면·서비스 파일이 여기 있으면 명세 없이 만든 것인지 본다.")
    w("")
    _table(w, ["파일"], b["no_req_code"])
    w(f"### 5.5 검증 기록 없음: 최신 승인본의 결과 파일이 없음 ({len(b['no_result'])}건)")
    _table(w, ["요구", "버전", "있어야 할 파일"], b["no_result"])
    return "\n".join(L) + "\n"


def _table(w, head: list[str], rows: list[tuple]) -> None:
    if not rows:
        w("없음")
        w("")
        return
    w("| " + " | ".join(head) + " |")
    w("|" + "---|" * len(head))
    for row in rows:
        w("| " + " | ".join(str(c) for c in row) + " |")
    w("")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="추적표 생성 (docs/generated/trace.md)")
    p.add_argument("--root", default=str(ROOT), help="읽을 저장소 폴더 (기본: 이 저장소)")
    p.add_argument("--out", default=None, help="쓸 파일 (기본: <root>/docs/generated/trace.md)")
    p.add_argument("--check", action="store_true", help="파일을 쓰지 않고, 지금 파일이 최신인지와 연결이 끊어진 곳만 알려 준다")
    a = p.parse_args(argv)
    root = Path(a.root).resolve()
    out = Path(a.out) if a.out else root / OUT
    d = collect(root)
    text = render(d)
    try:
        from scripts.trace_ui import render_ui
    except ModuleNotFoundError:
        try:
            from trace_ui import render_ui
        except ModuleNotFoundError:   # 화면 추적 파일이 없는 저장소에서는 요구와 테스트의 연결만 만든다
            def render_ui(_root): return "", []
    screen, ui_errors = render_ui(root)
    text += screen
    for err in ui_errors:
        print(f"[실패] {err}")
    b = broken(d)
    if a.check:
        old = out.read_text(encoding="utf-8") if out.exists() else None
        if old == text:
            print(f"{_rel(root, out) if out.is_relative_to(root) else out} 최신")
        else:
            print(f"[경고] {out.name} 가 지금 저장소와 다르다. python scripts/trace.py 로 다시 만들어 커밋한다")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"씀: {_rel(root, out) if out.is_relative_to(root) else out}")
    print(f"요구 {len(d.reqs)}개, AC {sum(len(r.acs.get(r.latest, [])) for r in d.reqs.values())}개, "
          f"AC↔테스트 연결 {sum(len(v) for v in d.tests_by_ac.values())}개")
    print(f"연결이 끊어진 곳: 테스트 없는 AC {len(b['down'])} / 없는 AC 를 가리키는 테스트 {len(b['up_tests'])} / "
          f"승인본 없는 요구 ID 를 적은 코드 {len(b['up_code'])} / 요구 ID 없는 코드 파일 {len(b['no_req_code'])} / "
          f"검증 기록 없음 {len(b['no_result'])}")
    for t, ac, why in b["up_tests"]:
        print(f"[실패] {t} → {ac} ({why})")
    return 1 if b["up_tests"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
