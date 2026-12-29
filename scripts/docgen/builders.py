"""문서 다섯 가지를 명세에서 조립한다. 여기에는 '어디에서 무엇을 가져와 어느 칸에 넣나'만 있다.
   명세에 없는 것은 doc.missing(...) 으로 남긴다. 그럴듯한 말로 채우지 않는다."""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

from scripts import gen_table_doc
from scripts.docgen import capture, diagram, spec
from scripts.docgen.blocks import Doc
from scripts.docgen.spec import BUSINESS, CIRCLED, ROOT, clean

PIC = capture.OUT
RESULT = ROOT / "docs/generated/산출물/시험결과.json"
CODE = ("app/**/*.py", "app/**/*.html", "app/**/*.css", "tests/**/*.py", "tests/**/*.csv", "tests/**/*.sql", "e2e/*.py",
        "db/migrations/*.sql", "db/*.py")


class Source:
    """다섯 문서가 함께 쓰는 자료. 한 번만 읽는다."""

    def __init__(self):
        self.reqs = spec.approved()
        self.specs = spec.documents(self.reqs)
        self.flows = {b: spec.flow(f) for b, _, _, f in BUSINESS if f}
        self.contracts = {b: spec.contract(c) for b, _, c, _ in BUSINESS}
        self.history = spec.history(self.reqs)
        self.date = max(r.date for r in self.reqs.values())
        self.dict_cols, self.dict_tabs, self.dict_args, self.dict_states = spec.names()
        self.results = json.loads(RESULT.read_text(encoding="utf-8")) if RESULT.exists() else None
        self.fresh = bool(self.results) and self.results["지문"] == spec.fingerprint(*CODE)

    def req(self, business: str) -> list[spec.Req]:
        return [r for r in self.reqs.values() if r.business == business]

    def doc(self, no, name, code, about, sources, landscape=False) -> Doc:
        d = Doc(no, name, code, about, sources, landscape)
        d.history, d.date = self.history, self.date
        newest = [s.label for s in self.specs if not s.label.endswith("-v1")]
        d.version = f"승인본 {len(self.specs)}개, 기능 {len(self.reqs)}개" + (f" (개정: {', '.join(newest)})" if newest else "")
        return d

    def result(self, name: str) -> tuple[int, int] | None:
        """테스트 함수 하나의 (통과 수, 실패 수). 실행하지 않았거나 그 뒤 코드가 바뀌었으면 None."""
        got = self.results["테스트"].get(name) if self.fresh else None
        return (got[0], got[1]) if got else None


def _intro(d: Doc, purpose: str):
    """1장 개요의 설명 글. docs/산출물설명/<문서>.md 에 사람이 확인한 글이 있으면 그것을 쓴다."""
    d.h1("개요")
    d.h2("목적")
    d.p(purpose)
    d.h2("한눈에 보기")
    text = spec.read(f"docs/산출물설명/{d.stem}.md")
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
    paras = [clean(x) for x in body.split("\n\n") if x.strip() and not x.lstrip().startswith(("#", ">"))]
    if paras:
        for x in paras:
            if x.startswith("- "):
                d.bullets([b[2:] for b in x.splitlines()])
            else:
                d.p(x.replace("\n", " "))
    else:
        d.p(d.missing("1.2 한눈에 보기", "문서 전체를 요약한 설명", f"docs/산출물설명/{d.stem}.md (AI 초안 → 사람 확인)"))


def _outcome(then: str) -> tuple[bool, bool]:
    """기대 결과의 문장을 (거부하는 문장이 있나, 되는 문장이 있나)로 나눈다. 따옴표 안의 화면 문구는 거부 문구일 때만 센다."""
    if re.search(r"거부|E-[A-Z]+", then):                                                    # 결과 코드로 적은 승인본
        return True, bool(re.search(r"성공(?!으로 표시)", then))
    quotes = re.findall(r'"([^"]+)"', then)
    plain = [x.strip() for x in re.split(r"[.,] ?", re.sub(r'"[^"]+"(?:이?라고 안내한다)?', "", then)) if x.strip()]
    no = r"않는다|않고|그대로|못하면|넘으면|없으면|빈 목록|나오지"
    bad = any(re.search(no, x) for x in plain) or any(re.search(r"없습니다|못했습니다|주십시오|수 있습니다\.$", q) for q in quotes)
    good = any(not re.search(no, x) for x in plain) or (not bad and bool(quotes))
    return bad, good


def _short(rid: str) -> str:
    return rid.replace("REQ-", "")


def _verdict(src: Source, names: list[str]) -> str:
    if not names:
        return "테스트 없음"
    got = [src.result(n) for n in names]
    if any(g is None for g in got):
        return "미실행"
    ok, bad = sum(g[0] for g in got), sum(g[1] for g in got)
    return f"실패 ({bad}/{ok + bad})" if bad else f"통과 ({ok})"


# ── 01 테스트시나리오 ──────────────────────────────────
def test_doc(src: Source) -> Doc:
    d = src.doc("01", "테스트시나리오", "SSS-TS-01", "승인된 수용 기준과 화면 시나리오에서 만든 테스트 항목",
                ["docs/approved/: 업무별 최신 승인본의 '수용 기준'", "docs/scenarios/: 확정한 화면 시나리오",
                 "docs/scenarios/ui-trace.csv: 시나리오와 화면 항목·수용 기준의 연결",
                 "tests/, e2e/: 테스트 이름 (수용 기준 번호로 잇는다)", "tests/fixtures/org.sql: 테스트용 사원"], True)
    items = spec.screen_items()
    cases = [(r, c) for r in src.reqs.values() for c in r.cases]
    fns = sorted({f"{t.file}::{t.name}" for _, c in cases for t in c.tests})
    _intro(d, "테스트할 조건, 입력, 기대 결과를 정리한 문서입니다. 기대 결과는 승인된 명세에서 가져왔습니다.")
    d.h2("요구별 요약")
    scs = spec.scenarios()
    d.table("요구별 테스트 항목 수", ["업무", "요구", "이름", "명세", "테스트 항목", "자동 테스트", "결과"],
            [[r.business, r.id, r.title.split(": ")[0], f"v{r.ver}", len(r.cases), len({(t.file, t.name) for c in r.cases for t in c.tests}),
              _verdict(src, sorted({f"{t.file}::{t.name}" for c in r.cases for t in c.tests}))] for r in src.reqs.values()],
            [1.1, 1.1, 3.4, 0.8, 1, 1, 1.3], (0, 1, 3, 4, 5, 6))
    if src.fresh:
        x = src.results
        d.p(f"테스트 항목 {len(cases)}개를 자동 테스트 함수 {len(fns)}개가 확인합니다. 마지막 실행은 {x['실행일']}이며, "
            f"전체 자동 테스트 {x['통과'] + x['실패']}건 가운데 {x['통과']}건이 통과하고 {x['실패']}건이 실패했습니다.")
    else:
        d.note("결과가 '미실행'으로 표시된 이유: 아직 테스트를 실행하지 않았거나, 실행한 뒤에 코드가 바뀌었습니다. "
               "python scripts/gen_docs.py --with-tests 로 실제로 실행하고 결과를 채웁니다.")
    d.h2("결과 칸 읽는 법")
    d.bullets(["통과 (3): 이 항목을 확인하는 자동 테스트가 3건 있고 모두 통과했습니다. 값만 바꿔 여러 번 실행한 것도 따로 셉니다.",
               "실패 (1/3): 3건 가운데 1건이 실패했습니다.", "미실행: 실행하지 않았습니다. 통과로 세지 않습니다.",
               "테스트 없음: 이 항목을 확인하는 자동 테스트를 찾지 못했습니다."])
    d.h1("테스트 준비")
    d.h2("테스트용 사원")
    conn = sqlite3.connect(":memory:")
    from db.migrate import migrate
    migrate(conn)
    conn.executescript(spec.read("tests/fixtures/org.sql"))
    emp = conn.execute("SELECT C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN FROM TB_EMP ORDER BY 1").fetchall()
    conn.close()
    d.table("테스트용 사원 (가상)", ["사원 번호", "이름", "부서", "구분", "재직"],
            [[a, b, c, "팀장" if l == "Y" else "사원", "재직" if y == "Y" else "퇴사"] for a, b, c, l, y in emp], center=(0, 1, 2, 3, 4))
    d.h2("실행하는 방법")
    d.table("자동 테스트 명령", ["무엇을", "명령", "DB"],
            [["업무 규칙·화면 테스트 (4장)", "python -m pytest", "테스트마다 빈 DB를 새로 만듭니다"],
             ["화면 시나리오 테스트 (3장)", "python -m pytest e2e", "시나리오마다 빈 DB를 새로 만듭니다"]], [2, 2, 3])
    d.h1("화면 시나리오")
    d.p("사용자가 화면을 사용하는 순서대로 확인하는 테스트입니다. 화면 항목 번호는 UI설계서와 같습니다.")
    for s in scs:
        title = s.test.split("_", 3)[-1].replace("_", " ") if s.test else s.steps
        d.h2(f"{s.id} {title}")
        parts = [x.strip() for x in re.split(r"(?<=다)\.\s+|,\s*(?![^(]*\))", s.steps) if x.strip()]     # 문장이나 괄호 밖의 쉼표에서 나눈다
        steps = "\n".join(f"{n}. {x}" for n, x in enumerate(parts, 1)) if len(parts) > 1 else s.steps
        for i in sorted(set(re.findall(r"[A-Z]{2}-\d{2}", steps))):
            name = items.get(i, ("",))[0] or d.missing(f"{s.id} 행동", f"화면 항목 {i}의 이름", "docs/mockup/화면-항목-정의.md")
            steps = steps.replace(i, f"{i}({name})")
        if s.given:
            given = s.given
        else:
            given = d.missing(f"{s.id} 상황", "시작할 때의 상황을 행동과 나눠 적은 것", f"docs/scenarios/{s.files[0]}")
        name = f"e2e/test_flows.py::{s.test}"
        d.kv([["상황", given], ["행동", steps],
              ["기대 결과", "\n".join([s.then] + [f"추가 확인: {m}" for m in s.more])],
              ["요구", s.reqs], ["수용 기준", ", ".join(a.split(":")[1] for a in s.acs) or "해당 없음"],
              ["자동 테스트", name if s.test else d.missing(s.id, "브라우저 테스트", "e2e/test_flows.py")],
              ["결과", _verdict(src, [name] if s.test else [])]])
    d.h1("요구별 테스트 항목")
    d.p("'상황'을 준비하고 '행동'을 실행하면 '기대 결과'가 나와야 합니다. "
        "구분은 기대 결과에 거부하는 문장이 있으면 예외, 되는 문장과 거부하는 문장이 함께 있으면 정상·예외로 나눴습니다.")
    for r in src.reqs.values():
        d.h2(f"{r.label} {r.title.split(': ')[0]}")
        rows = []
        for c in r.cases:
            bad, good = _outcome(c.then)
            kind = "정상·예외" if bad and good else "예외" if bad else "정상"
            tests = [f"{t.file}::{t.name}" for t in c.tests]
            rows.append([c.id.replace("AC-", "TC-"), kind, c.given, c.when, "\n".join(x for x in (c.then, c.check and f"확인: {c.check}") if x),
                         _verdict(src, tests)])
        d.table(f"{r.label} 테스트 항목 (TC 번호는 수용 기준 AC 번호와 같다)", ["번호", "구분", "상황", "행동", "기대 결과", "결과"], rows,
                [1.2, 1.2, 2.9, 2.9, 4.8, 1.05], (0, 1, 5))
    d.h1("테스트하지 않는 것")
    d.p("이번 범위에 포함되지 않거나 아직 결정되지 않아 테스트 항목을 만들지 않은 내용입니다.")
    d.table("범위 밖과 미결", ["명세", "범위 밖 (승인본)", "결정을 기다리는 것"],
            [[s.label, "\n".join("• " + x for x in s.out_of_scope + [y for r in s.reqs for y in r.out_of_scope]) or "적힌 것 없음",
              "\n".join(f"{r.id}: {r.open_chk}" for r in s.reqs if r.open_chk) or "없음"] for s in src.specs],
            [1.4, 5, 2.6], (0,))
    d.h1("테스트 항목과 자동 테스트의 연결")
    d.table("자동 테스트 함수", ["번호", "테스트 파일", "테스트 함수"],
            [[c.id.replace("AC-", "TC-"), "\n".join(dict.fromkeys(t.file for t in c.tests)), "\n".join(t.name for t in c.tests)]
             if c.tests else [c.id.replace("AC-", "TC-"), d.missing(c.id, "자동 테스트", "tests/"), ""] for _, c in cases], [1, 2.2, 6], (0,))
    return d


def _extra(means: str, name: str) -> str:
    """'의미' 칸에서 다른 칸에 이미 있는 말(이름, PK, 참조, 기본값, 길이 CHECK, 파일 번호)을 뺀 나머지."""
    s = means[len(name):] if means.startswith(name) else means
    s = re.sub(r"\s*— (V\d{3}.*|CHECK)$", "", s)
    old = None
    while old != s:
        old = s
        s = re.sub(r"^[\s.,]*(PK|기본키|→ TB_\w+|TB_\w+를 참조|기본 \w+|길이 CHECK)(?=[\s.,]|$)", "", s).lstrip(" .,—")
    return s


# ── 02 테이블설계서 ────────────────────────────────────
def table_doc(src: Source, draw: bool) -> Doc:
    d = src.doc("02", "테이블설계서", "SSS-DB-01", "데이터 설계와 실제 DB 구조에서 만든 표·컬럼·제약",
                ["docs/design.md: 표와 컬럼의 의미, 설계 판단", "docs/domain/이름사전.md: design.md 에 없는 한글 이름",
                 "db/migrations/: 빈 DB 에 적용해 실제 구조를 읽는다"], True)
    tabs, codes, made = spec.schema()
    tnames, cnames = gen_table_doc.read_design(ROOT / "docs/design.md")
    full = spec.design_columns()
    tnames.update(src.dict_tabs)

    def tname(t):
        return tnames.get(t) or d.missing(t, "표의 한글 이름", "docs/domain/이름사전.md '표 이름'")

    def cname(t, c):
        return cnames.get((t, c)) or src.dict_cols.get((t, c)) or d.missing(t, f"{c} 의 한글 이름", "docs/domain/이름사전.md '컬럼 이름'")
    _intro(d, "데이터를 저장하는 테이블과 컬럼, 제약을 정리한 문서입니다. 타입과 제약은 실제 DB에서 읽었고, 의미는 데이터 설계에서 가져왔습니다.")
    groups = [("공통", ["TB_EMP", "TB_DEPT", "TB_GRP_CODE", "TB_SPEC_CODE"]), ("고객사", ["TB_CUST"]), ("영업일지", ["TB_BUSI", "TB_SIGN"]),
              ("영업비용", ["TB_EXP"]), ("근태", ["TB_DILIG"]), ("공지사항", ["TB_NOTICE"]), ("일정관리", ["TB_SCHED"]),
              ("그 밖의 업무", ["TB_"])]

    def group(n):
        return next(g for g, pre in groups if any(n.startswith(p) for p in pre))
    tabs = sorted(tabs, key=lambda t: ([g for g, _ in groups].index(group(t["name"])), list(made).index(t["name"])))
    d.h1("표 목록과 관계")
    d.h2("표 목록")
    d.table("표 목록", ["번호", "업무", "표", "한글 이름", "컬럼 수", "기본 키", "처음 만든 파일"],
            [[i, group(t["name"]), t["name"], tname(t["name"]), len(t["cols"]),
              ", ".join(c["name"] for c in sorted(t["cols"], key=lambda c: c["pk"]) if c["pk"]), made[t["name"]]] for i, t in enumerate(tabs, 1)],
            [0.6, 1, 2.2, 2, 0.8, 2.4, 2.6], (0, 1, 4))
    d.h2("표 사이의 관계")
    d.figure(diagram.erd(tabs, lambda t: tnames.get(t, "(이름 없음)"), PIC / "ERD.png") if draw else PIC / "ERD.png",
             "표 관계도 (화살표가 가리키는 쪽이 참조하는 표. 멀리 있는 '사원' 참조는 글자로 적음)")
    d.table("외래 키", ["참조하는 표", "컬럼", "참조되는 표.컬럼", "제약 이름"],
            [[t["name"], c["name"], c["fk"].split(" (")[0], c["fk"].split("(")[-1].rstrip(")")] for t in tabs for c in t["cols"] if c["fk"]], [2, 2, 3, 2.4])
    d.h1("표 상세")
    uses = {n: c for _, rows in spec.design_tables("이름", "컬럼") for n, _, c in [r[:3] for r in rows]}
    for t in tabs:
        n = t["name"]
        d.h2(f"{n} {tnames.get(n, '')}".strip())
        rows = []
        for c in t["cols"]:
            key = " ".join(k for k, on in (("PK", c["pk"]), ("FK", c["fk"])) if on)
            means = full.get((n, c["name"]), "")
            nm = cname(n, c["name"])
            extra = _extra(means, nm)
            limit = "\n".join(x for x in c["check"])
            rows.append([c["no"], c["name"], nm, c["type"], "필수" if c["notnull"] else "", c["default"], key,
                         "\n".join(x for x in (extra, f"참조: {c['fk'].split(' (')[0]}" if c["fk"] else "", f"제약: {limit}" if limit else "") if x)])
        d.table(f"{n} 컬럼", ["번호", "컬럼", "한글 이름", "타입", "필수", "기본값", "키", "설명 · 참조 · 제약"], rows,
                [0.6, 2.3, 1.9, 1.6, 0.7, 0.9, 0.75, 4.6], (0, 4, 5, 6))
        more = [f"표 전체 제약: {x}" for x in t["table_checks"]]
        if more:
            d.bullets(more)
        ix = [i for i in t["indexes"] if i[3] == "인덱스"]
        if ix:
            d.table(f"{n} 인덱스", ["인덱스", "컬럼", "유일", "쓰임"],
                    [[i[0], i[1], i[2], next((v for k, v in uses.items() if k.startswith(i[0])), "")
                      or d.missing(n, f"{i[0]} 의 쓰임", "docs/design.md 인덱스 표")] for i in ix], [2.2, 3, 0.7, 5], (2,))
    d.h1("공통코드")
    where = {"SIGN": "영업일지 결재 상태 (ST-10)", "EXPS": "영업비용 상태 (ST-20)", "DILG": "근태 상태 (ST-30)"}
    d.table("코드값", ["그룹", "쓰는 곳", "코드", "이름", "순서"],
            [[g, where.get(g) or d.missing("공통코드", f"{g} 그룹을 쓰는 곳", "docs/common/"), c[1], c[2], c[3]] for g, rows in codes.items() for c in rows],
            [1, 3, 1, 2, 1], (0, 2, 4))
    d.h1("설계 판단")
    d.p("테이블을 이렇게 설계한 이유입니다. 데이터 설계(design.md)에서 가져왔습니다.")
    for title, rows in spec.design_tables("판단", "이유"):
        d.table(title if title != "판단" else "새로 만든 표에 대한 판단", ["판단", "이유"], rows, [3, 6])
    d.h1("2018년 설계서의 타입을 옮긴 규칙")
    for _, rows in spec.design_tables("기존 설계서 (Oracle)", "이 과정 (SQLite)"):
        d.table("타입 변환", ["기존 설계서 (Oracle)", "이 과정 (SQLite)", "주의할 점"], rows, [2, 3, 5])
    return d


# ── 03 UI설계서 ────────────────────────────────────────
KIND = {("input", "date"): "날짜 입력", ("input", "number"): "숫자 입력", ("input", ""): "한 줄 입력", ("textarea", ""): "여러 줄 입력",
        ("select", ""): "선택 상자", ("button", ""): "버튼", ("a", ""): "링크", ("table", ""): "목록 표", ("fieldset", ""): "하나 고르기",
        ("span", ""): "상태 배지", ("div", ""): "글 보기", ("dl", ""): "값 보기", ("p", ""): "안내 글"}


def ui_doc(src: Source, draw: bool) -> Doc:
    d = src.doc("03", "UI설계서", "SSS-UI-01", "화면 목록, 화면 항목, 상태별 화면, 화면 문구",
                ["docs/mockup/화면-목록.md: 화면, 주소, 여는 사람", "docs/mockup/화면-항목-정의.md: 항목 이름과 규칙",
                 "docs/approved/: '화면 상태'와 '화면 문구'", "docs/design/디자인표준.md: 색과 글자",
                 "app/ui/: 실제 화면을 띄워 찍은 그림과 입력 칸의 종류·길이"], True)
    screens, items, real = spec.screens(), spec.screen_items(), spec.template_items()
    shots, fresh = capture.load()
    seen = {i["id"]: i for v in shots["화면"].values() for s in v for i in s["항목"]}
    _intro(d, "화면별 표시 항목, 입력 항목, 상황별 화면을 정리한 문서입니다. 그림은 실제 화면이며, 그림의 번호는 항목 표의 번호와 같습니다.")
    if not fresh:
        d.note("그림을 찍은 뒤에 화면 파일이 바뀌었거나 아직 찍지 않았습니다. python scripts/gen_docs.py --capture 로 다시 찍어 주십시오.")
    d.h1("화면 목록과 이동")
    d.h2("화면 목록")
    d.table("화면 목록", ["화면", "이름", "주소", "여는 사람", "요구", "항목 수"],
            [[s.id, s.name, s.url, s.who, ", ".join(s.reqs) or "교육용", sum(1 for i in real if i[:2] in s.prefixes)] for s in screens],
            [0.7, 1.9, 2.4, 3, 3, 0.8], (0, 5))
    d.h2("화면 이동")
    d.figure(diagram.screen_flow(screens, PIC / "화면이동.png") if draw else PIC / "화면이동.png", "로그인 뒤 화면 이동", 0.86)
    d.p("메뉴는 모든 화면의 위쪽에 있습니다. '결재 대기' 메뉴는 팀장에게만 보입니다. 메뉴를 숨기더라도 권한은 서비스에서 다시 검사합니다.")
    d.h1("공통 규칙")
    rows = [r for h, rs in spec.tables(spec.read("docs/design/디자인표준.md")) for r in rs if len(r) >= 2]
    head = [h for h, _ in spec.tables(spec.read("docs/design/디자인표준.md"))]
    if rows:
        d.table("디자인 표준", [clean(x) for x in head[0]], [[clean(c) for c in r] for r in rows if len(r) == len(head[0])])
    d.table("모든 화면에 똑같이 적용하는 것", ["상황", "화면이 하는 일"],
            [["없음과 실패", "0건이면 '없습니다' 안내를, 조회에 실패하면 오류 문구를 보입니다. 실패를 0건처럼 보이지 않습니다."],
             ["오류가 났을 때", "정해 둔 문구만 보입니다. 오류 원문은 화면에 내보내지 않습니다."],
             ["사용자가 쓴 글", "글자 그대로 보입니다. 링크나 굵은 글씨로 바꾸지 않습니다."],
             ["저장에 성공했을 때", "다른 주소로 옮겨 갑니다. 새로고침해도 두 번 저장되지 않습니다."]], [1.5, 6])
    status = [(r, t, spec.tables(b)) for r in src.reqs.values() for t, b in r.secs.items() if t.startswith("화면") and "문구" not in t]

    def owner(rid):
        return next(x for x in screens if rid in x.reqs)

    def place(rid, when):
        """문구 한 줄이 나오는 화면. 목록 문구는 목록 화면, 작성 문구는 작성 화면, 나머지는 상세 화면."""
        mine = [x for x in screens if rid in x.reqs]
        lists = [x for x in mine if x.id[1] in "LI"]
        details = [x for x in mine if x.id[1] == "D"]
        new = [x for x in mine if x.id[1] == "N"]
        if re.search(r"목록|데이터 없음", when) and lists:
            return lists[0]
        if "상세" in when and details:
            return details[0]
        return (new or details or lists)[0]
    for s in screens:
        d.h1(f"{s.name} ({s.id})")
        d.kv([["주소", s.url], ["여는 사람", s.who], ["요구", ", ".join(src.reqs[r].label for r in s.reqs if r in src.reqs) or "교육용 화면"],
              ["화면 파일", f"app/ui/templates/{s.template}"]], 2)
        mine = shots["화면"].get(s.id, [])
        if len(mine) == 1:
            d.figure(PIC / mine[0]["그림"], mine[0]["설명"], 0.6)
        elif mine:
            d.figures([(PIC / m["그림"], m["설명"]) for m in mine])
        no = {}
        for shot in shots["화면"].get(s.id, []):
            no.update({i["id"]: i["no"] for i in shot["항목"]})
        rows = []
        for i in sorted((i for i in real if i[:2] in s.prefixes), key=lambda i: (no.get(i, 99), i)):
            name, rule, rq = items.get(i, ("", "", ""))
            facts = seen.get(i, {})
            kind = KIND.get((facts.get("tag", ""), facts.get("type", "")), KIND.get((facts.get("tag", ""), ""), "안내 글" if not facts else facts.get("tag")))
            limit = f"{int(facts['max']):,}자" if facts.get("max") else f"{facts['min']}~{int(facts['top']):,}" if facts.get("top") else ""
            lack = f"{i} 의 " + "·".join(k for k, v in (("이름", name), ("출처와 규칙", rule)) if not v)
            rows.append([no.get(i, "-"), i, name or d.missing(s.name, lack, "docs/mockup/화면-항목-정의.md"), kind,
                         "필수" if facts.get("required") or rule.startswith("필수") else "", limit,
                         rule or d.missing(s.name, lack, "docs/mockup/화면-항목-정의.md"), rq.replace(", ", "\n")])
        d.table(f"{s.name} 화면 항목", ["그림\n번호", "항목", "이름", "종류", "필수", "길이·범위", "출처와 규칙", "요구"], rows,
                [0.75, 0.8, 1.8, 1.2, 0.65, 1.15, 5, 1.3], (0, 1, 3, 4, 5))
        stray = [i for i in items if i[:2] in s.prefixes and i not in real]
        if stray:
            d.note(f"항목 표에는 있으나 실제 화면에 없는 번호: {', '.join(stray)}")
        got = []
        for r, title, tbs in status:
            if r.id not in s.reqs:
                continue
            for h, rs in tbs:
                last = ""
                for row in rs:
                    row = [clean(x) for x in row]
                    if h[0] == "화면":
                        last = row[0] or last
                        if last.split("(")[0].replace(" ", "") in s.name.replace(" ", "") or s.name.split("·")[0] in last:
                            got.append([r.label, row[1], row[2]])
                    elif h[0] == "상태" and ((f"({s.name}" in title or ("결재 대기" in title and s.id == "SI") or ("상세" in title and s.name.endswith("상세")))
                                           if "(" in title else (s is owner(r.id) and not (s.name.endswith("상세") and r.id == "REQ-01")
                                                                 or (s.name.endswith("상세") and "상세" in row[0]))):
                        if "(" not in title and "상세" in row[0] and not s.name.endswith("상세"):
                            continue
                        got.append([r.label, row[0], row[1]])
        if got:
            d.table(f"{s.name} 상태별 화면", ["요구", "상태", "보여 줄 것"], got, [1.2, 3, 8], (0,))
        msg = []
        for rid in s.reqs:
            r = src.reqs.get(rid)
            for h, rs in spec.tables(spec.find_section(r.secs, "화면 문구")) if r else []:
                msg += [[r.label, clean(x[0]), clean(x[1])] for x in rs if "위 표의 문구" not in x[1] and s is place(rid, x[0])]
            if r and not spec.find_section(r.secs, "화면 문구"):                          # 수용 기준의 결과에 적은 화면 문구
                msg += [[r.label, f"{c.given}: {c.when}", q] for c in r.cases for q in re.findall(r'"([^"]+)"', c.then)
                        if s is place(rid, c.when)]
        if msg:
            d.table(f"{s.name} 문구", ["요구", "상황", "문구"], msg, [1.2, 3, 8], (0,))
    unknown = [i for i in real if not any(i[:2] in s.prefixes for s in screens)]
    if unknown:
        d.missing("화면 목록", f"화면에 있지만 목록에 없는 항목: {', '.join(unknown)}", "docs/mockup/화면-목록.md")
    return d


# ── 04 프로세스설계서 ──────────────────────────────────
def process_doc(src: Source, draw: bool) -> Doc:
    d = src.doc("04", "프로세스설계서", "SSS-PR-01", "업무 흐름, 상태 변화, 처리 규칙",
                ["docs/domain/업무개요.md: 업무 목록", "docs/common/: 상태마다 할 수 있는 일",
                 "docs/approved/: 업무 규칙과 범위 밖", "docs/CHK.md: 결정을 기다리는 것"], True)
    _intro(d, "업무마다 처리하는 사람, 처리 내용, 상태 변화를 정리한 문서입니다. 그림은 전이표를 읽어 자동으로 그렸습니다. 그림과 표가 다르면 표가 기준입니다.")
    d.h1("업무 목록")
    t = spec.tables(spec.read("docs/domain/업무개요.md"))
    flow_of = {"결재": "영업일지"}                                                    # 결재의 상태 표는 영업일지의 상태 표다

    def job(name):
        return re.sub(r"관리.*$", "", name).strip()
    menu: dict[str, list[str]] = {}                                                 # 업무 → 기능
    for r in src.reqs.values():
        menu.setdefault(job(r.spec), []).append(r.label)
    d.table("업무", [clean(x) for x in t[0][0][:2]] + ["요구", "상태 표"],
            [[clean(r[0]), clean(r[1]), ", ".join(menu.get(job(r[0]), [])) or "이번 범위 밖",
              src.flows[flow_of.get(b, b)].id if menu.get(b := job(r[0])) and flow_of.get(b, b) in src.flows else "없음"] for r in t[0][1]],
            [1.4, 4, 3.4, 1.2], (3,))
    d.h2("그림 보는 방법")
    d.bullets(["업무 흐름 그림: 가로줄은 처리하는 사람, 상자는 처리하는 일입니다. 상자 안의 화살표는 처리한 뒤의 상태를 나타냅니다. 점선은 다시 처리하는 경우입니다.",
               "상태 변화 그림: 상자는 상태, 화살표는 처리하는 일입니다. 진한 상자는 더 바뀌지 않는 마지막 상태입니다. 주황색 화살표는 이전 단계로 돌아가는 경우입니다."])
    for b, f in src.flows.items():
        d.h1(f"{b} 업무")
        d.h2("업무 흐름")
        p1, p2 = PIC / f"{f.id}-흐름.png", PIC / f"{f.id}-상태.png"
        if draw:
            diagram.swimlane(f, p1)
            diagram.state_diagram(f, p2)
        d.figure(p1, f"{b} 업무 흐름", 0.92)
        d.h2("상태 변화")
        d.figure(p2, f"{b} 상태 변화 ({f.id})", 0.84)
        used = {e.before for e in f.edges} | {e.after for e in f.edges} | {s[2] for s in f.starts}
        d.table(f"{b} 상태", ["코드", "이름", "의미", "이 상태에서 할 수 있는 일"],
                [[c, n, mean or src.dict_states.get((f.id, c)) or d.missing(f"{b} 상태", f"{c} {n} 의 의미", "docs/domain/이름사전.md '상태 의미'"),
                  ", ".join(f"{e.action}({e.actor})" for e in f.edges if e.before == c) or ("없음 (끝)" if c in used else "쓰지 않는 코드")]
                 for c, (n, mean) in f.states.items()], [0.8, 1.3, 5, 4], (0, 1))
        d.h2("처리 단계")
        msg = {m[0]: m for m in f.messages}
        rows = []
        for label, who, s in f.starts:
            rows.append([len(rows) + 1, label.split(" (")[0], who, "처음", f"{s} {f.states[s][0]}",
                         "이번 범위에서는 가상 데이터로 넣습니다" if "범위 밖" in label else "새로 만들 때 한 번", "",
                         "\n".join(src.reqs[q].label for q in re.findall(r"REQ-[A-Z]?\d+", label) if q in src.reqs) or "범위 밖"])
        by_req = {}
        for r in src.req(b):
            for a in {e.action for e in f.edges}:
                if a.split()[0] in r.title.replace("·", " ") or (a == "확정" and "결재" in r.title):
                    by_req.setdefault(a, r.label)
        done = {}
        for e in f.edges:
            done.setdefault((e.action, e.actor), []).append(e)
        for (a, who), es in done.items():
            fx = [x[1] for x in f.effects if re.match(rf"→ {es[0].after}\b", x[0]) or x[0] == a]
            m = msg.get(a, ["", "", "", ""])
            rows.append([len(rows) + 1, a, who, "\n".join(f"{e.before} {f.states[e.before][0]}" for e in es),
                         "\n".join(dict.fromkeys(f"{e.after} {f.states[e.after][0]}" for e in es)),
                         "\n".join(fx) or "상태 변경과 이력 1건", "\n".join(x for x in (m[2], m[3]) if x),
                         by_req.get(a) or d.missing(f"{b} 처리 단계", f"'{a}'를 정한 요구 번호", "docs/approved/ 의 제목")])
        d.table(f"{b} 처리 단계", ["번호", "하는 일", "하는 사람", "이 상태일 때", "다음 상태", "함께 일어나는 일", "할 수 없을 때의 문구", "요구"],
                rows, [0.6, 1, 1.15, 1.5, 1.5, 3.9, 3.3, 1.4], (0, 1, 2, 3, 4, 7))
        d.h2("할 수 있는 일과 할 수 없는 일")
        d.table(f"{b} 전이표 (×는 할 수 없음)", f.head, f.matrix, [1.7] + [1.5] * (len(f.head) - 1), tuple(range(len(f.head))))
        d.h2("처리 규칙")
        every = [x[1] for x in f.effects if x[0].startswith(("모든 전이", "상태가 바뀔 때마다"))]
        d.bullets(every + f.concurrency)
    d.h1("고객사 관리 업무")
    d.p("고객사 관리에는 상태 전이가 없습니다. 등록과 수정은 팀장만, 보기는 모든 사원이 합니다.")
    c = src.contracts["고객사"]
    d.table("고객사 관리 처리", ["요구", "하는 일", "규칙"],
            [[s.name, "모든 기능의 공통 규칙", "\n".join(f"{i}. {x}" for i, x in enumerate(s.common, 1))] for s in src.specs if s.business == "고객사" and s.common]
            + [[r.label, r.title, "\n".join(f"{i}. {x}" for i, x in enumerate(r.rules, 1))] for r in src.req("고객사")], [1.3, 2, 9], (0,))
    if c.order.get(""):
        d.h2("검사 순서")
        d.steps([re.sub(f"^[{CIRCLED}]\\s*", "", x.strip()) for x in c.order[""].split("→")])
    d.h1("결정을 기다리는 것")
    d.p("아직 결정되지 않아 이번 업무 흐름에 넣지 않은 내용입니다. 결정되면 명세의 새 버전을 만들고 이 문서를 다시 만듭니다.")
    rows = [r for h, rs in spec.tables(spec.read("docs/CHK.md")) if h[0] == "ID" for r in rs]
    d.table("미결", ["번호", "결정되지 않은 내용", "관련 요구사항", "결정할 사람", "상태"],
            [[r[0], clean(r[1]), clean(r[3]), clean(r[4]), clean(r[5])] for r in rows if clean(r[5]) in ("열림", "대기", "일부 결정")],
            [1, 6, 3, 1.6, 1], (0, 3, 4))
    return d


# 함수 이름 → 문서에 쓰는 낱말
VERBS = {"create": "작성", "edit": "수정", "delete": "삭제", "submit": "상신", "withdraw": "회수", "approve": "결재", "reject": "반려",
         "settle": "정산", "explain": "소명", "confirm": "확정"}


# ── 05 프로그램사양서 ──────────────────────────────────
def _steps(text: str, verb: str) -> list[str]:
    """'상신: ① … → ② …' 에서 이 함수의 차례만. '①', '②~⑤ 같음' 같은 줄임은 앞줄의 원문으로 펼친다."""
    lines = {}
    for line in text.splitlines():
        if "→" in line:
            m = re.match(r"^(\S{1,6}): (.*)$", line)
            lines.setdefault(m.group(1) if m else "", m.group(2) if m else line)
    if not lines:
        return []
    base = [re.sub(f"^[{CIRCLED}]\\s*", "", x.strip()) for x in next(iter(lines.values())).split("→")]
    mine = lines.get(verb, lines.get("", None))
    if mine is None:
        return []
    out = []
    for part in [x.strip() for x in mine.split("→")]:
        rng = re.search(f"([{CIRCLED}])~([{CIRCLED}])", part)
        if rng:
            out += base[CIRCLED.index(rng.group(1)):CIRCLED.index(rng.group(2)) + 1]
        elif part in CIRCLED and part:
            out.append(base[CIRCLED.index(part)])
        else:
            out.append(re.sub(f"^[{CIRCLED}]\\s*", "", part).rstrip("."))
    return out


def program_doc(src: Source) -> Doc:
    d = src.doc("05", "프로그램사양서", "SSS-PG-01", "서비스 함수의 입력, 처리 순서, 결과, 쓰는 표",
                ["docs/contracts/: 함수의 약속(입력, 결과, 실패 코드)", "docs/approved/: 업무 규칙과 검사 순서",
                 "docs/domain/이름사전.md: 함수 인자의 의미", "app/: 함수 위치와 인자, 부르는 화면, 쓰는 표 (코드 구조만 읽는다)"])
    repo, callers = spec.repo_tables(), spec.ui_callers()
    code = {m: spec.module_functions(m) for c in src.contracts.values() for m in dict.fromkeys(f.module for f in c.fns)}
    _intro(d, "화면에서 호출하는 서비스 함수의 입력, 검사 순서, 반환값을 정리한 문서입니다. 입력과 결과는 계약과 승인본에서, 함수의 위치와 사용하는 테이블은 실제 코드에서 읽었습니다.")
    short = {"영업일지": "JN", "영업비용": "EX", "근태": "DL", "고객사": "CU", "공지사항": "NT", "일정관리": "SC"}
    main = [(b, f, f"PG-{short.get(b, 'ET')}-{i:02d}") for b, c in src.contracts.items() for i, f in enumerate([f for f in c.fns if not f.display_only], 1)]

    def crud(f):
        got: dict[str, set] = {}
        fn = code[f.module].get(f.name)
        for call in fn.repo_calls if fn else []:
            for t, k in repo.get(call, []):
                got.setdefault(t, set()).add(k)
        return {t: "".join(k for k in "CRUD" if k in v) for t, v in sorted(got.items())}
    tn, _ = gen_table_doc.read_design(ROOT / "docs/design.md")
    tn.update(src.dict_tabs)

    def kname(t):
        return tn.get(t, t.replace("TB_", ""))
    d.h1("프로그램 구조와 목록")
    d.h2("구조")
    d.table("층과 하는 일", ["층", "폴더", "하는 일", "하지 않는 일"],
            [["화면", "app/ui", "입력을 받아 서비스를 부르고 결과를 보여 준다", "업무 규칙, SQL"],
             ["서비스", "app/services", "업무 규칙과 권한을 검사한다", "SQL, 화면 모양"],
             ["저장소", "app/repository", "DB 를 읽고 쓴다", "업무 판단"]], [1, 2, 4, 2.2], (0,))
    d.h2("프로그램 목록")
    d.table("서비스 함수", ["번호", "업무", "함수", "요구", "파일"],
            [[pid, b, f.name, ", ".join(src.reqs[r].label for r in f.reqs if r in src.reqs), Path(f.module).name] for b, f, pid in main],
            [1.4, 1.1, 2.2, 2, 2.6], (0, 1))
    d.h2("프로그램과 표 (C 넣기, R 읽기, U 수정하기)")
    allt = sorted({t for _, f, _ in main for t in crud(f)})
    for b in src.contracts:
        fs = [(f, pid) for bb, f, pid in main if bb == b]
        ts = [t for t in allt if any(t in crud(f) for f, _ in fs)]
        d.table(f"{b} 함수가 쓰는 표", ["함수"] + [kname(t) for t in ts], [[f.name] + [crud(f).get(t, "") for t in ts] for f, _ in fs],
                [2] + [1.25] * len(ts), tuple(range(1, len(ts) + 1)))
    d.p("코드에서 부르는 저장소 함수의 SQL 을 읽어 만들었습니다. 상신·회수·결재·반려는 안에서 같은 함수를 함께 쓰므로, "
        "그 행동에서는 지나가지 않는 표도 들어 있을 수 있습니다. 행동마다 실제로 바뀌는 것은 프로세스설계서의 '함께 일어나는 일'에 있습니다.")
    problems = []
    for b, c in src.contracts.items():
        d.h1(f"{b} 서비스")
        d.p(f"계약 문서: docs/contracts/{c.file}")
        for s in src.specs:
            if s.business == b and s.common:
                d.h2(f"공통 규칙 ({s.name})")
                d.p(f"{s.name} 명세의 모든 기능에 적용합니다. 기능마다 다른 규칙은 함수별 '업무 규칙'에 있습니다.")
                d.steps(s.common)
        told = set()
        for bb, f, pid in main:
            if bb != b:
                continue
            fn = code[f.module].get(f.name)
            d.h2(f"{pid} {f.name}")
            if fn is None:
                problems.append([f"{Path(f.module).name} {f.name}", "계약에는 있으나 코드에 함수가 없다"])
                d.note("계약에는 있으나 코드에서 찾지 못했습니다.")
                continue
            want = [a.strip() for a in f.args_spec.split(",") if a.strip()]
            have = [a if v is None else f"{a}={v}" for a, v in fn.args]
            if [w.replace('"', "'") for w in want] != have:
                problems.append([f"{Path(f.module).name} {f.name}", f"인자가 다르다. 계약: {', '.join(want)} / 코드: {', '.join(have)}"])
            reqs = [src.reqs[r] for r in f.reqs if r in src.reqs]
            ui = callers.get((Path(f.module).stem, f.name), [])
            d.kv([["하는 일", "\n".join(f"{r.title.split(': ')[0]} ({r.label})" for r in reqs) or d.missing(pid, "요구 번호", f"docs/contracts/{c.file}")],
                  ["위치", f"{f.module} 의 {f.name}()"],
                  ["부르는 화면", "\n".join(ui) or "화면에서 부르지 않음"],
                  ["쓰는 표", ", ".join(f"{t} ({k})" for t, k in crud(f).items()) or "없음"]])
            rows = []
            for a, v in fn.args:
                mean = src.dict_args.get(a) or d.missing(pid, f"인자 {a} 의 의미", "docs/domain/이름사전.md '함수 인자'", True)
                rows.append([a, "필수" if v is None else f"선택 (기본값 {v})", mean])
            d.table(f"{f.name} 입력", ["인자", "필수", "의미"], rows, [1.8, 2, 5.4], (1,))
            verb = VERBS.get(f.name, "")
            changes = any(k in "".join(crud(f).values()) for k in "CUD")
            steps = []
            if changes:
                for r in reqs:
                    steps = steps or (_steps(r.order, verb) if r.order else [])
                if not steps and b == "고객사":
                    steps = _steps(c.order.get("", ""), "")
                if not steps and verb and c.order.get(""):
                    line = c.order[""].split(". ")[0]
                    steps = [x for x in (y.strip().rstrip(".") for y in line.split("→")) if not re.match(r"\((\S+?)만?\)", x) or re.match(rf"\({verb}만?\)", x)]
                names = {a for a, _ in fn.args}                                   # 이 함수에 해당하는 검사만 남긴다
                if not names & {"title", "content", "reason", "name", "trans_amt", "result", "exp_date"}:
                    steps = [x for x in steps if not x.startswith("입력")]
                if f.name.startswith("create"):
                    steps = [x for x in steps if not re.search(r"있나|할 수 있는 사람|지금 상태", x)]
                d.h3("처리 순서")
                if steps:
                    d.steps(steps)
                else:
                    d.p(d.missing(pid, f"{f.name} 의 검사 순서", f"{reqs[0].id if reqs else ''} 다음 버전 또는 docs/contracts/{c.file}"))
            d.h3("결과")
            d.p(f.returns)
            codes = [e for e in c.errors if e[0] in fn.code_set]
            if codes:
                d.table(f"{f.name} 실패 코드", ["코드", "언제", "비고"], [[*e, "", ""][:3] for e in codes], [1.75, 4.4, 3.3], (0,))
            for r in reqs:
                if r.id in told:
                    continue
                told.add(r.id)
                d.h3(f"업무 규칙 ({r.label})")
                d.steps(r.rules)
        shown = [f for f in c.fns if f.display_only]
        if shown:
            d.h2("화면에 보일지만 정하는 함수")
            d.p("버튼이나 입력란을 표시할지 정할 때만 사용합니다. 실제 권한은 위의 함수가 다시 검사합니다.")
            d.table("표시용 함수", ["함수", "반환하는 것", "부르는 화면"],
                    [[f.name, f.returns, "\n".join(callers.get((Path(f.module).stem, f.name), [])) or "부르지 않음"] for f in shown], [1.8, 5, 3])
        if c.results:
            d.h2("결과의 모양")
            d.table(f"{b} 결과", ["이름", "칸"], [[r[0], r[1]] for r in c.results], [2, 6])
        for f_name in code[c.fns[0].module]:
            if not f_name.startswith("_") and f_name not in {f.name for f in c.fns}:
                problems.append([f"{Path(c.fns[0].module).name} {f_name}", "코드에는 있으나 계약에 없다"])
    d.h1("계약과 코드 대조")
    d.p("함수 이름, 인자의 순서와 기본값을 계약과 코드에서 각각 읽어 비교했습니다. 처리 내용이 같은지는 테스트와 사람이 확인합니다.")
    if problems:
        d.table("다른 곳", ["함수", "무엇이 다른가"], problems, [3, 6])
    else:
        d.p(f"함수 {len(main)}개의 이름과 인자가 모두 같습니다.")
    return d


def build_all(src: Source, draw: bool = True) -> list[Doc]:
    return [test_doc(src), table_doc(src, draw), ui_doc(src, draw), process_doc(src, draw), program_doc(src)]


def counts(docs: list[Doc]) -> Counter:
    return Counter({d.name: len(d.gaps) for d in docs})
