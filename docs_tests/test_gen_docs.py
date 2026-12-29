"""문서 생성기 테스트 .  python -m pytest docs_tests   — requirements-docs.txt 필요. 그냥 pytest 로는 돌지 않는다.
만든 문서가 '명세 원문'과 같은지를, 생성기와 다른 길로 읽어 비교한다."""
import copy
import re
import sqlite3
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("docx")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services import sign_rules  # noqa: E402
from db.migrate import migrate  # noqa: E402
from scripts.docgen import builders, docx_out, md_out, spec, xlsx_out  # noqa: E402
from scripts.docgen.blocks import MISSING, Doc  # noqa: E402


@pytest.fixture(scope="module")
def docs():
    return {d.name: d for d in builders.build_all(builders.Source(), draw=False)}


def rows(doc, word):
    return [r for b in doc.blocks if b.kind == "table" and word in b.text for r in b.rows]


def plain(cell):
    """명세 원문에서 굵게·코드 표시만 뺀 글. 코드 표시 안쪽의 별표는 내용이므로 남긴다."""
    out, code = "", False
    for piece in re.split(r"(`|\*\*)", cell):
        if piece == "`":
            code = not code
        elif piece != "**" or code:
            out += piece
    return re.sub(r"\s|<br>", "", out)


def ending(text):
    """행동 칸에서는 "저장하면,"을 "저장한다."로 바꿔 적는다. 이 끝말을 같게 맞춘다.
    상황이 없는 기준에는 "사원이 로그인했다."를 앞에 붙이므로 그 문장은 빼고 비교한다."""
    for a, b in (("하면,", "한다."), ("되면,", "된다."), ("열면,", "연다."), ("바꾸면,", "바꾼다.")):
        text = text.replace(a, b)
    return text


def test_최신_승인본의_수용_기준이_빠짐없이_원문_그대로_들어간다(docs):
    latest = {}
    for p in (ROOT / "docs/approved").glob("*-v*.md"):
        name, ver = re.fullmatch(r"(.+)-v(\d+)", p.stem).groups()
        latest[name] = max(latest.get(name, (0, None)), (int(ver), p))
    source = {}
    for _, p in latest.values():
        for m in re.finditer(r"^(?:\| |- )(AC-[A-Z]?\d+-\d+)(.*)$", p.read_text(encoding="utf-8"), re.M):
            if m.group(0).startswith("-"):                                  # 문장으로 쓴 수용 기준
                source[m.group(1).replace("AC", "TC")] = plain(m.group(2))
            elif m.group(2).count("|") >= 4:                                # 두 칸짜리 표는 수용 기준이 아니다
                source.setdefault(m.group(1).replace("AC", "TC"), "".join(plain(c) for c in re.split(r"(?<!\\)\|", m.group(2))[1:4]))
    made = {r[0]: "".join(re.sub(r"\s", "", c.split("\n확인: ")[0]) for c in r[2:5]) for r in rows(docs["테스트시나리오"], "테스트 항목 (TC")}
    assert set(made) == set(source)
    assert [(k, made[k], source[k]) for k in made if re.sub(r"^\w+이로그인했다\.", "", ending(made[k]), count=1) != re.sub(r"^\w+이로그인했다\.", "", ending(source[k]), count=1)] == []


def test_실제_DB의_표와_컬럼이_모두_들어간다(docs):
    conn = sqlite3.connect(":memory:")
    migrate(conn)
    real = {(t, c[1]) for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'TB_%'").fetchall()
            for c in conn.execute(f"PRAGMA table_info({t})")}
    made = {(b.text.split(" ")[-2], r[1]) for b in docs["테이블설계서"].blocks if b.kind == "table" and b.text.endswith(" 컬럼") for r in b.rows}
    assert made == real


def test_화면에_있는_항목_번호가_모두_들어간다(docs):
    html = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "app/ui/templates").glob("*.html"))
    made = {r[1] for r in rows(docs["UI설계서"], "화면 항목")}
    assert set(re.findall(r'"([A-Z]{2}-\d{2})"', html)) <= made


@pytest.mark.parametrize("file, table", [
    ("결재상태.md", sign_rules.TRANSITIONS),
])
def test_그림을_그리는_전이가_코드의_전이표와_같다(file, table):
    drawn = {(e.before, e.after) for e in spec.flow(file).edges}
    assert drawn == {(a, b) for _, cells in table.values() for a, b in cells.items()}


def test_검사_순서의_줄임을_원문으로_펼친다():
    text = "확정: ① 값 (E-INPUT) → ② 있나 (E-NOTFOUND) → ③ 저장 (E-SAVE)\n반려: ① 사유 길이 (E-INPUT) → ②~③ 같음"
    assert builders._steps(text, "반려") == ["사유 길이 (E-INPUT)", "있나 (E-NOTFOUND)", "저장 (E-SAVE)"]


def test_명세에_없으면_지어내지_않고_빈칸으로_남긴다():
    src = builders.Source()
    src.dict_cols, src.dict_tabs = {}, {}
    d = builders.table_doc(src, draw=False)
    assert any(r[1] == "C_LEADER_YN" and r[2] == MISSING for r in rows(d, "TB_EMP 컬럼"))
    assert any("C_LEADER_YN" in g.what and "이름사전" in g.fix for g in d.gaps)


def test_테스트를_실행한_뒤_코드가_바뀌면_통과로_적지_않는다():
    src = builders.Source()
    src.fresh = False
    d = builders.test_doc(src)
    assert {r[5] for r in rows(d, "테스트 항목 (TC")} <= {"미실행", "테스트 없음"}


def test_같은_명세로_두_번_만들면_파일이_똑같다(tmp_path, docs):
    d = copy.copy(docs["테이블설계서"])
    d.blocks = [b for b in d.blocks if b.kind not in ("figure", "figures")]     # 그림은 만들기 전일 수 있다
    for name in ("a.docx", "b.docx"):
        docx_out.Writer(d).write(tmp_path / name, docx_out.digest(md_out.render(d)), {})
    assert (tmp_path / "a.docx").read_bytes() == (tmp_path / "b.docx").read_bytes()
    for name in ("a.xlsx", "b.xlsx"):
        xlsx_out.write(docs["테스트시나리오"], tmp_path / name)
        time.sleep(1.1)
    assert (tmp_path / "a.xlsx").read_bytes() == (tmp_path / "b.xlsx").read_bytes()
    assert docx_out.written_digest(tmp_path / "a.docx") == docx_out.digest(md_out.render(d))


def test_본문_글자는_10pt_이상이다(tmp_path):
    from docx import Document
    d = Doc("00", "테스트", "X", "", [])
    d.date, d.history = "2026-01-01", [("2026-01-01", "v1", "처음")]
    d.h1("제목")
    d.table("표", ["가"], [["나"]])
    docx_out.Writer(d).write(tmp_path / "x.docx", "0", {})
    doc = Document(tmp_path / "x.docx")
    sizes = [r.font.size.pt for p in doc.paragraphs for r in p.runs if r.font.size]
    sizes += [r.font.size.pt for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs for r in p.runs if r.font.size]
    assert min(sizes) >= 10
