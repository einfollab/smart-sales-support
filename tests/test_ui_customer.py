"""고객사 목록과 상세 화면 테스트 (브라우저 없이. 도구는 tests/web.py).

기준: docs/approved/고객사관리-v1.md의 REQ-C01
업무 규칙 자체는 test_reqC0*.py 가 본다. 여기서는 화면이 상태별로 맞게 보이는지,
사원에게 수정하는 폼이 보이지 않는지 본다. 수정과 삭제는 test_ui_customer_edit.py 가 본다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

from app.repository import cust_repo
from tests.helpers import 다시_읽은_고객사, 번호_있는_고객사를_만든다
from tests.web import 화면


def _고장(*a, **k):
    raise sqlite3.OperationalError("테스트가 일부러 낸 오류")


# ── 목록: 네 가지 상태 + 팀장 버튼 ─────────────────────
def test_목록_사원도_보고_이름_일부로_찾는다(conn):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    번호_있는_고객사를_만든다(conn, "C00003", "미래물산", "3333333333")
    w = 화면("E0001").연다("/customers/")
    assert len(w.표("CL-05")) == 2
    w.누른다("CL-04", q="한빛")
    assert [r["고객사ID"] for r in w.표("CL-05")] == ["C00001"]
    assert "CL-01" not in w.항목                                  # 사원에게는 등록 버튼이 없다


def test_목록_사용_여부로_거른다(conn):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    conn.execute("UPDATE TB_CUST_INFO SET C_ACTIVE_YN = 'N'")
    w = 화면("E0001").연다("/customers/")
    assert len(w.표("CL-05")) == 1                                # 처음 값은 전체
    assert w.누른다("CL-04", active="Y").안내 == ["조건에 맞는 고객사가 없습니다."]


def test_목록_데이터_없음_안내(conn):
    w = 화면("E0001").연다("/customers/")
    assert w.status == 200 and w.안내 == ["조건에 맞는 고객사가 없습니다."]


def test_목록_오류_0건처럼_보이지_않는다(conn, monkeypatch):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    w = 화면("E0001")
    monkeypatch.setattr(cust_repo, "search", _고장)
    w.연다("/customers/")
    assert w.오류 == ["고객사 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."]
    assert w.안내 == []


def test_목록_팀장에게는_등록_버튼이_있다(conn):
    assert "CL-01" in 화면("E0010").연다("/customers/").항목


# ── 등록한 뒤 이동 ─────────────────────────────────────
def test_등록하면_상세_화면으로_이동한다(conn, db_path):
    w = 화면("E0010").연다("/customers/new").누른다("CN-05", name="새빛상사", biz_no="1234567890")
    assert w.성공 == ["고객사를 등록했습니다."]
    assert 다시_읽은_고객사(db_path, w.path.rsplit("/", 1)[1])["S_CUST_NM"] == "새빛상사"


# ── 정보 ───────────────────────────────────────
def test_정보_사원은_보기만_하고_수정하는_폼이_없다(conn):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    w = 화면("E0001").연다("/customers/C00001")
    assert ("고객사명", "한빛전자") in w.글
    assert not {"CE-05", "CD-05"} & w.항목


def test_정보_고객사명은_서식으로_해석하지_않고_글자_그대로_보인다(conn):
    이름 = "<a href='http://evil.example'>긴급 재로그인</a>"
    번호_있는_고객사를_만든다(conn, "C00001", 이름, "1111111111")
    w = 화면("E0001").연다("/customers/C00001")
    assert ("고객사명", 이름) in w.글
    assert w.html.count("<a href='http://evil") == 0


def test_보안_따옴표_검색어에도_목록이_오류_없이_보인다(conn):
    번호_있는_고객사를_만든다(conn, "C00011", "O'Neil 상사", "1111111112")
    번호_있는_고객사를_만든다(conn, "C00012", "한빛전자", "1111111113")
    w = 화면("E0001").연다("/customers/").누른다("CL-04", q="O'Neil")
    assert w.오류 == []
    assert [r["고객사명"] for r in w.표("CL-05")] == ["O'Neil 상사"]


def test_정보_본부장은_보기만_하고_등록과_수정하는_폼이_없다(conn):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    w = 화면("E0030")
    assert "CL-01" not in w.연다("/customers/").항목
    assert not {"CE-05", "CD-05"} & w.연다("/customers/C00001").항목
