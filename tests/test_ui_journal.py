"""영업일지 화면 상태 테스트 (브라우저 없이. 도구는 tests/web.py).

기준: docs/approved/영업일지관리-v1.md의 REQ-01, REQ-03. 상신과 결재 화면은 test_ui_sign.py에서 확인한다
업무 규칙은 test_req*.py 에서 확인한다. 여기서는 화면이 상태별로 맞게 표시되는지만 확인한다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

from app.repository import journal_repo
from tests.helpers import 고객사를_만든다, 일지_건수, 일지를_만든다
from tests.web import 화면


def _고장(*a, **k):
    raise sqlite3.OperationalError("테스트가 일부러 낸 오류")


# ── 목록: 네 가지 상태 ─────────────────────────────────
def test_목록_정상_내_일지만_보인다(conn):
    mine = 일지를_만든다(conn, "E0001", "010")
    일지를_만든다(conn, "E0002", "010")
    w = 화면("E0001").연다("/")
    assert w.status == 200
    assert [r["일지ID"] for r in w.표("JL-02")] == [mine]
    assert w.배지[0] == ("신규 1", "badge-gray")


def test_목록_데이터_없음_안내와_작성_버튼(conn):
    w = 화면("E0010").연다("/")
    assert w.안내 == ["작성한 영업일지가 없습니다."]
    assert "JL-01" in w.항목


def test_목록_오류_0건처럼_보이지_않는다(conn, monkeypatch):
    일지를_만든다(conn, "E0001", "010")
    w = 화면("E0001")
    monkeypatch.setattr(journal_repo, "list_by_writer", _고장)
    w.연다("/")
    assert w.status == 503
    assert w.오류 == ["목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."]
    assert w.안내 == []            # '작성한 영업일지가 없습니다'가 나오면 안 된다


# ── 작성 ───────────────────────────────────────────────
def test_작성_성공하면_저장되고_상세로_넘길_일지가_정해진다(conn, db_path):
    고객사를_만든다(conn, "C00001")
    w = 화면("E0001").연다("/journals/new").누른다("JN-04", cust_id="C00001", content="면담 내용")
    assert 일지_건수(db_path) == 1
    assert w.path.startswith("/journals/R") and w.성공 == ["영업일지를 저장했습니다."]


def test_작성_내용이_비어_있으면_문구를_보이고_저장하지_않는다(conn, db_path):
    고객사를_만든다(conn, "C00001")
    w = 화면("E0001").연다("/journals/new").누른다("JN-04", cust_id="C00001", title="첫 방문")
    assert w.오류 == ["내용을 입력해 주십시오."]
    assert 일지_건수(db_path) == 0
    assert w.root.all("input", name="title")[0].attrs["value"] == "첫 방문"      # 입력한 내용이 남아 있다


# ── 상세 ───────────────────────────────────────────────
def test_다른_사원의_일지_번호를_넣어도_상세가_보이지_않는다(conn):
    jid = 일지를_만든다(conn, "E0002", "010")
    w = 화면("E0001").연다(f"/journals/{jid}")
    assert w.status == 404 and w.안내 == ["일지를 찾을 수 없습니다."]
    assert "비밀" not in w.html


def test_제목과_내용은_서식으로_해석하지_않고_글자_그대로_보인다(conn):
    jid = 일지를_만든다(conn, "E0001", "010")
    제목, 내용 = "<a href='http://evil.example'>긴급 재로그인</a>", "<script>alert(1)</script> 방문 내용"
    conn.execute("UPDATE TB_BUSI_REPT SET S_TITLE = ?, S_BUSI_REPT = ? WHERE C_BUSI_REPT_ID = ?", (제목, 내용, jid))
    w = 화면("E0001").연다(f"/journals/{jid}")
    assert w.글 == [("제목", 제목), ("내용", 내용)]
    assert "<script" not in w.html and not [a for a in w.root.all("a") if "evil" in a.attrs["href"]]
    assert "<a href='http://evil" not in w.연다("/").html           # 목록 표에서도


def test_보안_작성_화면에서_고객사_목록을_못_읽으면_오류만_보이고_폼이_없다(conn, monkeypatch):
    고객사를_만든다(conn, "C00001")
    w = 화면("E0001")
    monkeypatch.setattr(journal_repo, "list_active_customers", _고장)
    w.연다("/journals/new")
    assert w.오류 == ["고객사 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."]
    assert w.root.all("select") == []                       # 빈 선택 상자로 '고객사가 없다'처럼 보이지 않는다


# ── v2: 본부장의 화면 (docs/approved/영업일지관리-v2.md의 REQ-01) ──
def test_본부장_소속_팀의_목록이_보이고_상세에는_버튼이_없다(conn):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0030").연다("/")
    assert [r["작성자"] for r in w.표("JL-04")] == ["김영업"]
    w.연다(f"/journals/{jid}")
    assert ("내용", "비밀 내용") in w.글
    assert not {"JD-05", "JD-06", "JD-07", "JD-09", "JD-13", "JD-14"} & w.항목


def test_본부장_소속_팀의_일지가_없으면_안내한다(conn):
    assert "소속 팀의 영업일지가 없습니다." in 화면("E0030").연다("/").안내


def test_팀장에게는_소속_팀의_목록이_보이지_않는다(conn):
    assert "소속 팀의 영업일지" not in 화면("E0010").연다("/").html
