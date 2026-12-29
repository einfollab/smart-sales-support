"""명세 읽기. docs/ 의 표와 규칙을 그대로 읽어 파이썬 자료로 바꾼다. 여기서 의미를 지어내지 않는다."""
from __future__ import annotations

import ast
import csv
import hashlib
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import gen_table_doc, trace  # noqa: E402

# (업무, 요구사항 번호의 모양, 계약 문서, 상태 표). 승인본이 있는 업무만 문서에 넣는다
BUSINESS = [b for b in (("고객사", re.compile(r"^REQ-C"), "customer.md", None),
                        ("영업일지", re.compile(r"^REQ-\d"), "journal-sign.md", "결재상태.md"),
                        ("영업비용", re.compile(r"^REQ-E"), "expense.md", "영업비용상태.md"),
                        ("근태", re.compile(r"^REQ-D"), "diligence.md", "근태상태.md"),
                        ("공지사항", re.compile(r"^REQ-N"), "notice.md", None),
                        ("나의메뉴", re.compile(r"^REQ-M"), "mymenu.md", None),
                        ("영업정보", re.compile(r"^REQ-I"), "info.md", None),
                        ("일정관리", re.compile(r"^REQ-S"), "schedule.md", None)
                        if (ROOT / "docs/approved/일정관리-v1.md").exists() else ("시스템", re.compile(r"^REQ-S"), "system.md", None))
            if any(b[1].match(rid) for rid in trace.read_approved(ROOT))]
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"


def read(rel: str) -> str:
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def clean(s: str) -> str:
    """마크다운 표시(굵게·코드·줄바꿈)를 빼고 글만 남긴다. 낱말은 바꾸지 않는다."""
    s = re.sub(r"<br\s*/?>", "\n", s)
    parts = re.split(r"`([^`]*)`", s.replace("\\|", "|"))                  # 홀수 번째가 코드 표시 안쪽: 별표도 내용이다
    return "".join(p if i % 2 else p.replace("**", "") for i, p in enumerate(parts)).strip()


def split_row(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    """글 속의 마크다운 표를 모두 (머리, 줄들)로."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head, rows, i = split_row(lines[i]), [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                r = split_row(lines[i])
                rows.append((r + [""] * len(head))[:len(head)])
                i += 1
            out.append((head, rows))
        else:
            i += 1
    return out


def sections(text: str, level: int = 2) -> dict[str, str]:
    """'## 제목' → 본문. 더 깊은 제목(###)은 본문에 남는다."""
    out: dict[str, str] = {}
    cur = None
    for line in text.splitlines():
        m = re.match(r"^(#+)\s+(.*)$", line)
        if m and len(m.group(1)) <= level:
            cur = m.group(2).strip() if len(m.group(1)) == level else None
            if cur is not None:
                out[cur] = ""
        elif cur is not None:
            out[cur] += line + "\n"
    return out


def find_section(secs: dict[str, str], word: str) -> str:
    return next((b for t, b in secs.items() if word in t), "")


def front_matter(text: str) -> dict[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M)) if m else {}


# ── 승인본 ─────────────────────────────────────────────
@dataclass
class Case:
    id: str
    given: str
    when: str
    then: str
    check: str
    tests: list = field(default_factory=list)


@dataclass
class Req:
    id: str
    ver: int
    versions: list[int]
    title: str
    date: str
    approver: str
    change: str
    rules: list[str]
    order: str
    out_of_scope: list[str]
    open_chk: str
    cases: list[Case]
    secs: dict[str, str]
    spec: str                # 명세 이름 (고객사관리 …)
    file: str

    @property
    def label(self) -> str:
        return f"{self.id} v{self.ver}"

    @property
    def business(self) -> str:
        return next(n for n, pat, *_ in BUSINESS if pat.match(self.id))


def _numbered(body: str) -> list[str]:
    rules: list[str] = []
    for line in re.split(r"^#", body, flags=re.M)[0].splitlines():
        if re.match(r"^\d+\.\s", line):
            rules.append(clean(re.sub(r"^\d+\.\s+", "", line)))
        elif rules and line.strip():
            rules[-1] += "\n" + clean(re.sub(r"^\s*-\s+", "- ", line.strip()))
    return rules


def _bullets(body: str) -> list[str]:
    return [clean(b[2:]) for b in body.splitlines() if b.startswith("- ")]


def _sentence(text: str) -> tuple[str, str, str]:
    """수용 기준 문장을 (상황, 행동, 결과)로 나눈다. '하면,' 앞의 마지막 문장이 행동이고 그 앞이 상황이다."""
    m = re.match(r"(.*?면,) (.*)$", text)
    if not m:
        return "", "", text
    head, then = m.groups()
    cut = re.match(r"(.*[다]\.) (.*)$", head)
    given, when = (cut.group(1), cut.group(2)) if cut else ("", head)
    who = re.match(r"(\S*(?:사원|팀장|작성자|결재자))(?:이|가) ", when)
    if not given and who:                                                  # 상황이 따로 없으면 행동하는 사람을 적는다
        given = f"{who.group(1)}{'이' if who.group(1)[-1] in '원장' else '가'} 로그인했다."
    when = re.sub(r"바꾸면,$", "바꾼다.", re.sub(r"열면,$", "연다.", re.sub(r"(하|되)면,$", lambda m: {"하": "한다.", "되": "된다."}[m.group(1)], when)))
    return given, when, then


def status_rows() -> dict[str, dict[str, str]]:
    """docs/README.md 의 현황표: 업무(명세 이름) → {열 이름: 내용}"""
    return {r[0]: dict(zip(head, map(clean, r))) for head, rows in tables(read("docs/README.md"))
            if head[0] == "업무" and "승인본" in head for r in rows}


def approved() -> dict[str, Req]:
    """요구마다 가장 최근 승인본 하나. 승인한 사람과 날짜, 관련 미결은 현황표에서 그 업무의 줄을 읽는다."""
    tests, _ = trace.read_tests(ROOT)
    status = status_rows()
    reqs: dict[str, Req] = {}
    for rid, r in trace.read_approved(ROOT).items():
        whole = read(r.file)
        text = trace.split_spec(whole)[rid][1]
        secs = sections(text, 3)
        cases: list[Case] = []
        for head, rows in tables(find_section(secs, "수용 기준")):
            if head[0] not in ("번호", "ID"):
                continue
            for row in rows:
                m = re.match(r"(AC-[A-Z]?\d+-\d+)", row[0])
                if not m:
                    continue
                cells = [clean(c) for c in row[1:5]] + [""] * 4
                cells = [(getattr(cases[-1], k) if v == "〃" and cases else v)
                         for k, v in zip(("given", "when", "then", "check"), cells)]
                cases.append(Case(m.group(1), *cells[:4], tests=tests.get(m.group(1), [])))
        for line in find_section(secs, "수용 기준").splitlines():
            m = re.match(r"- (AC-[A-Z]?\d+-\d+) (.*)$", line)               # - AC-05-1 상황. 행동하면, 결과.
            if m:
                cases.append(Case(m.group(1), *_sentence(clean(m.group(2))), "", tests=tests.get(m.group(1), [])))
        order = re.search(r"^#### 검사 순서[^\n]*\n(.*?)(?=\n#|\Z)", text, re.S | re.M)
        row = status.get(r.spec, {})
        chk = [c for c, only in re.findall(r"(CHK-\d+)(?: \((REQ-\w+)\))?", row.get("관련 미결", "")) if only in ("", rid)]
        who, _, when = row.get("승인 (사람, 날짜)", "").partition(", ")
        reqs[rid] = Req(rid, r.latest, sorted(r.versions), clean(r.title), when, who, "",
                        _numbered(secs.get("규칙", "")), clean(order.group(1)) if order else "",
                        _bullets(secs.get("범위 밖", "")), ", ".join(chk), cases, secs, r.spec, r.file)
    order_key = {n: i for i, (n, *_) in enumerate(BUSINESS)}
    return dict(sorted(reqs.items(), key=lambda kv: (order_key[kv[1].business], kv[0])))


@dataclass
class SpecDoc:
    """명세 파일 하나: 여러 기능이 함께 쓰는 공통 규칙과 범위 밖."""
    name: str
    file: str
    business: str
    common: list[str]
    out_of_scope: list[str]
    reqs: list[Req]

    @property
    def label(self) -> str:
        return Path(self.file).stem


def documents(reqs: dict[str, Req]) -> list[SpecDoc]:
    out = []
    for name in dict.fromkeys(r.spec for r in reqs.values()):
        mine = [r for r in reqs.values() if r.spec == name]
        secs = sections(read(mine[0].file))
        out.append(SpecDoc(name, mine[0].file, mine[0].business, _numbered(secs.get("공통 규칙", "")), _bullets(secs.get("범위 밖", "")), mine))
    return out


def history(reqs: dict[str, Req]) -> list[tuple[str, str, str]]:
    """개정 이력: 처음 승인과, 승인본의 '변경 이력' 표에 적힌 새 버전 (날짜, 버전, 내용)."""
    rows = [(min(r.date for r in reqs.values()), "v1", "처음 승인")]
    for s in documents(reqs):
        for head, changes in tables(sections(read(s.file)).get("변경 이력", "")):
            rows += [(max(r.date for r in reqs.values() if r.spec == s.name), f"{s.name} {clean(c[0])}", f"{clean(c[1])}: {clean(c[2])}")
                     for c in changes if clean(c[0]) != "v1"]
    return rows[:1] + sorted(rows[1:])


# ── 전이표 (docs/common) ───────────────────────────────
@dataclass
class Edge:
    before: str
    action: str
    actor: str
    after: str


@dataclass
class Flow:
    id: str
    title: str
    file: str
    states: dict[str, tuple[str, str]]          # 코드 → (이름, 의미)
    head: list[str]
    matrix: list[list[str]]
    edges: list[Edge]
    starts: list[tuple[str, str, str]]           # (행동, 하는 사람, 상태 코드)
    effects: list[list[str]]
    concurrency: list[str]
    messages: list[list[str]]
    notes: list[str]


def flow(file: str) -> Flow:
    text = read(f"docs/common/{file}")
    secs = sections(text)
    title = re.search(r"^# (?:공통: )?(.*?) \((ST-\d+)\)", text, re.M)
    states: dict[str, tuple[str, str]] = {}
    for head, rows in tables(find_section(secs, ".1 ")):
        for r in rows:
            states[r[0]] = (clean(r[1]), clean(r[2]) if len(r) > 2 else "")
    head, matrix = tables(find_section(secs, ".3 "))[0]
    excluded = {i for i, h in enumerate(head) if "※" in h}               # 범위 밖이라고 표시한 열
    edges = []
    for row in matrix:
        m = re.search(r"\d{3}", row[0])
        for i, cell in enumerate(row[1:], 1):
            t = re.match(r"(\S+) → (\d{3})", clean(cell))
            if m and t and i not in excluded:
                edges.append(Edge(m.group(), clean(head[i]), t.group(1), t.group(2)))
    names = {v[0]: k for k, v in states.items()}
    starts = []
    for to, label in re.findall(r"^\s*\[\*\] --> (\S+) : (.+)$", text, re.M):
        who = "판정 배치" if "판정" in label else edges[0].actor
        starts.append((label.strip(), who, names.get(to, to)))
    fx = tables(find_section(secs, ".4 "))
    conc = re.search(r"### 동시 행동 규칙[^\n]*\n(.*?)(?=\n## |\Z)", text, re.S) or re.search(r"^(두 사람이 동시에.*)$", text, re.M)
    return Flow(title.group(2), title.group(1), f"docs/common/{file}", states, [clean(h) for h in head],
                [[clean(c) for c in r] for r in matrix], edges, starts,
                [[clean(c) for c in r] for r in (fx[0][1] if fx else [])],
                [clean(b.lstrip("- ")) for b in conc.group(1).splitlines() if b.strip()] if conc else [],
                [[clean(c) for c in r] for r in tables(find_section(secs, ".5 "))[0][1]],
                _bullets(find_section(secs, ".3 ")))


# ── 계약 (docs/contracts) ──────────────────────────────
@dataclass
class Fn:
    name: str
    module: str              # app/services/journal_service.py
    args_spec: str           # 계약에 적힌 인자
    reqs: list[str]
    returns: str
    contract: str
    display_only: bool = False


@dataclass
class Contract:
    file: str
    title: str
    fns: list[Fn]
    results: list[list[str]]
    errors: list[list[str]]
    order: dict[str, str]     # '' = 상태를 바꾸는 함수 모두, '작성' = 작성만


def contract(file: str) -> Contract:
    text = read(f"docs/contracts/{file}")
    title = re.search(r"^# (.*)$", text, re.M).group(1)
    modules = re.findall(r"app/services/\w+\.py", title)
    fns, secs = [], sections(text)
    for t, body in secs.items():
        if not t.startswith("함수"):
            continue
        module = next((m for m in modules if Path(m).stem in t), modules[0])
        for _, rows in tables(body):
            for r in rows:
                cell = clean(r[0])
                names = [n.strip() for n in cell.split("(")[0].split(" / ")]
                args = re.search(r"\((.*)\)", cell)
                for n in names:
                    if re.fullmatch(r"[a-z_]+", n):
                        fns.append(Fn(n, module, args.group(1) if args else "", trace._req_ids(r[1]), clean(r[2]),
                                      file, "화면용" in r[1]))
    order: dict[str, str] = {}
    for m in re.finditer(r"^(판정 순서|검사 순서|작성|가상 재무 경로)(?: \([^)]*\))?: (.*)$", text, re.M):
        order["" if "순서" in m.group(1) else m.group(1)] = clean(m.group(2))
    res = tables(find_section(secs, "결과"))
    err = tables(find_section(secs, "실패 코드"))
    return Contract(file, clean(title.split(":", 1)[1]), fns, [[clean(c) for c in r] for r in (res[0][1] if res else [])],
                    [[clean(c) for c in r] for r in err[0][1]], order)


# ── 화면 (docs/mockup) ─────────────────────────────────
@dataclass
class Screen:
    id: str
    name: str
    url: str
    who: str
    reqs: list[str]
    template: str
    prefixes: list[str]
    goes: list[str]


def screens() -> list[Screen]:
    t = tables(read("docs/mockup/화면-목록.md"))
    return [Screen(r[0], clean(r[1]), clean(r[2]), clean(r[3]), trace._req_ids(r[4]), clean(r[5]),
                   r[6].split(), r[7].split()) for r in (t[0][1] if t else [])]


def screen_items() -> dict[str, tuple[str, str, str]]:
    """항목 번호 → (이름, 출처·규칙, 요구). 원본은 화면-항목-정의.md"""
    out = {}
    for head, rows in tables(read("docs/mockup/화면-항목-정의.md")):
        if head[0] == "항목":
            for r in rows:
                out[r[0]] = (clean(r[1]), clean(r[2]), clean(r[3]))
    return out


def template_items() -> dict[str, str]:
    """실제 화면 템플릿에 있는 항목 번호 → 템플릿 파일."""
    out = {}
    for p in sorted((ROOT / "app/ui/templates").glob("*.html")):
        text = p.read_text(encoding="utf-8")
        for i in re.findall(r"\b([A-Z]{2}-\d{2})\b", text):
            out.setdefault(i, p.name)
        for pre in re.findall(r'emp_fields\("([A-Z]{2})"', text):          # 직원 입력 칸 넷은 매크로가 번호를 붙인다
            for n in range(1, 5):
                out.setdefault(f"{pre}-{n:02d}", p.name)
    return out


# ── 화면 시나리오 ──────────────────────────────────────
@dataclass
class Scenario:
    id: str
    given: str
    steps: str
    then: str
    reqs: str
    more: list[str]
    items: list[str]
    acs: list[str]
    test: str
    files: list[str]


def scenarios() -> list[Scenario]:
    found: dict[str, Scenario] = {}
    link = {r["scenario"]: r for r in csv.DictReader(read("docs/scenarios/ui-trace.csv").splitlines())}
    e2e = read("e2e/test_flows.py")
    names = [n.name for n in ast.parse(e2e).body if isinstance(n, ast.FunctionDef)] if e2e else []
    for p in sorted((ROOT / "docs/scenarios").glob("*.md")):
        text = p.read_text(encoding="utf-8")
        for head, rows in tables(text):
            for r in rows:
                sid, c = r[0], [clean(x) for x in r]
                joined = len(head) == 4                                    # '상황·행동'을 한 칸에 적은 표
                given, steps = ("", c[1]) if joined else (c[1], c[2])
                lk = link.get(sid, {})
                test = next((n for n in names if n.startswith("test_" + sid.replace("-", "_") + "_")), "")
                found[sid] = Scenario(sid, given, steps, c[-2], c[-1], [], lk.get("items", "").split(),
                                      lk.get("criteria", "").split(), test, [p.name])
    for p in sorted((ROOT / "docs/scenarios").glob("*.md")):
        for sid, body in re.findall(r"^- (SC-\d+): (.*)$", p.read_text(encoding="utf-8"), re.M):
            if sid not in found:
                lk = link.get(sid, {})
                m = re.match(r"(.+?) 시 (.+)$", clean(body))
                test = next((n for n in names if n.startswith("test_" + sid.replace("-", "_") + "_")), "")
                reqs = " ".join(sorted({c.split(":")[0].replace("-v", " v") for c in lk.get("criteria", "").split()}))
                found[sid] = Scenario(sid, "", m.group(1) if m else clean(body), m.group(2) if m else "", reqs, [],
                                      lk.get("items", "").split(), lk.get("criteria", "").split(), test, [p.name])
            else:
                found[sid].more.append(clean(body))
                found[sid].files.append(p.name)
    return [found[k] for k in sorted(found)]


# ── 이름 사전 (docs/domain/이름사전.md: 섹션 18에서 채운다) ─
def names() -> tuple[dict, dict, dict, dict]:
    """(표, 칸) → 한글 이름 / 표 → 한글 이름 / 함수 인자 → 의미 / (전이표, 상태 코드) → 의미"""
    cols, tabs, args, states = {}, {}, {}, {}
    for head, rows in tables(read("docs/domain/이름사전.md")):
        for r in rows:
            c = [clean(x) for x in r]
            if head[:2] == ["표", "컬럼"]:
                cols[(c[0], c[1])] = c[2]
            elif head[0] == "표":
                tabs[c[0]] = c[1]
            elif head[0] == "인자":
                args[c[0]] = c[1]
            elif head[0] == "전이표":
                states[(c[0], c[1])] = c[2]
    return cols, tabs, args, states


# ── DB ─────────────────────────────────────────────────
def schema() -> tuple[list[dict], dict[str, list[tuple]], dict[str, str]]:
    """빈 임시 DB 에 마이그레이션을 적용해 읽는다: 표 구조, 공통코드, 표를 만든 마이그레이션 파일."""
    from db.migrate import migrate
    conn = sqlite3.connect(":memory:")
    try:
        migrate(conn)
        t = gen_table_doc.read_schema(conn)
        codes: dict[str, list[tuple]] = {}
        cols = [r[1] for r in conn.execute("PRAGMA table_info(TB_SPEC_CODE)")]
        for row in conn.execute("SELECT * FROM TB_SPEC_CODE ORDER BY 1, 2"):
            d = dict(zip(cols, row))
            codes.setdefault(row[0], []).append(tuple(d.values()))
    finally:
        conn.close()
    made = {}
    for p in sorted((ROOT / "db/migrations").glob("V*.sql")):
        for name in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(TB_\w+)", p.read_text(encoding="utf-8")):
            made.setdefault(name, p.name)
    return t, codes, made


def design_columns() -> dict[tuple[str, str], str]:
    """design.md 칸 표의 '의미'을 줄이지 않고 그대로."""
    out, cur = {}, None
    text = read("docs/design.md")
    for block in re.split(r"^(?=#{2,4} )", text, flags=re.M):
        m = re.match(r"#{2,4}\s+[\d.]*\s*(TB_\w+)\s+(?!·)", block)
        cur = m.group(1) if m else None
        for head, rows in tables(block):
            if cur and head[0] == "컬럼" and "의미" in head:
                for r in rows:
                    out[(cur, r[0])] = clean(r[head.index("의미")])
    return out


def design_tables(head0: str, head1: str) -> list[tuple[str, list[list[str]]]]:
    """design.md 에서 머리가 (head0, head1 …)인 표를 절 제목과 함께."""
    out = []
    for block in re.split(r"^(?=#{2,4} )", read("docs/design.md"), flags=re.M):
        title = re.sub(r"^#+\s*[\d.]*\s*", "", block.splitlines()[0]) if block.strip() else ""
        for head, rows in tables(block):
            if head[:2] == [head0, head1]:
                out.append((clean(title), [[clean(c) for c in r] for r in rows]))
    return out


# ── 코드 (구조만 읽는다. 의미는 명세에서) ─────────────────
@dataclass
class CodeFn:
    line: int
    args: list[tuple[str, str | None]]     # (이름, 기본값 글자 또는 None=필수)
    returns: str
    repo_calls: list[str]                  # ['journal_repo.find', …]
    code_set: list[str]                    # 코드에 나오는 실패 코드


def module_functions(rel: str) -> dict[str, CodeFn]:
    tree = ast.parse(read(rel))
    defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

    def walk(name: str, seen: set[str]) -> tuple[list[str], set[str]]:
        calls, codes = [], set()
        for n in ast.walk(defs[name]):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"E-[A-Z]+", n.value):
                codes.add(n.value)
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id.endswith("_repo"):
                    calls.append(f"{f.value.id}.{f.attr}")
                elif isinstance(f, ast.Name) and f.id in defs and f.id not in seen:
                    c, k = walk(f.id, seen | {f.id})
                    calls += c
                    codes |= k
        return calls, codes

    out = {}
    for name, d in defs.items():
        a = d.args
        pad = [None] * (len(a.args) - len(a.defaults)) + [ast.unparse(x) for x in a.defaults]
        args = [(x.arg, dv) for x, dv in zip(a.args, pad)]
        args += [(x.arg, ast.unparse(dv) if dv else None) for x, dv in zip(a.kwonlyargs, a.kw_defaults)]
        calls, codes = walk(name, {name})
        out[name] = CodeFn(d.lineno, args, ast.unparse(d.returns) if d.returns else "",
                           list(dict.fromkeys(calls)), sorted(codes))
    return out


def repo_tables() -> dict[str, list[tuple[str, str]]]:
    """'journal_repo.find' → [(표, C/R/U/D)]. 저장소 함수 안의 SQL 글자를 읽는다."""
    out = {}
    for p in sorted((ROOT / "app/repository").glob("*_repo.py")):
        for d in ast.parse(p.read_text(encoding="utf-8")).body:
            if not isinstance(d, ast.FunctionDef):
                continue
            sql = " ".join(n.value for n in ast.walk(d) if isinstance(n, ast.Constant) and isinstance(n.value, str))
            found = []
            for verb, letter in (("INSERT INTO", "C"), ("UPDATE", "U"), ("DELETE FROM", "D"), ("FROM", "R"), ("JOIN", "R")):
                for t in re.findall(rf"(?<!DELETE )\b{verb}\s+(TB_\w+)", sql):
                    if (t, letter) not in found:
                        found.append((t, letter))
            out[f"{p.stem}.{d.name}"] = found
    return out


def ui_callers() -> dict[tuple[str, str], list[str]]:
    """(서비스 모듈 이름, 함수) → ['app/ui/journal.py act()']"""
    out: dict[tuple[str, str], list[str]] = {}
    for p in sorted((ROOT / "app/ui").glob("*.py")):
        tree, alias, const = ast.parse(p.read_text(encoding="utf-8")), {}, {}
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module == "app.services":
                alias.update({(a.asname or a.name): a.name for a in n.names})

        def uses(node):
            return [(alias[n.value.id], n.attr) for n in ast.walk(node)
                    if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in alias]
        for n in tree.body:
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
                const[n.targets[0].id] = uses(n)
        for d in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
            hits = uses(d) + [u for n in ast.walk(d) if isinstance(n, ast.Name) for u in const.get(n.id, [])]
            for h in dict.fromkeys(hits):
                out.setdefault(h, []).append(f"app/ui/{p.name} {d.name}()")
    return out


def fingerprint(*globs: str) -> str:
    """파일 묶음의 지문. 줄바꿈 차이(Windows)는 무시한다."""
    h = hashlib.sha256()
    for g in globs:
        for p in sorted(ROOT.glob(g)):
            if p.is_file():
                h.update(p.relative_to(ROOT).as_posix().encode())
                h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]
