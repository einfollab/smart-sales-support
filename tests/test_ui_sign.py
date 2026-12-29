"""결재 화면 테스트: 결재 대기 목록, 상세의 결재·반려 버튼.

기준: docs/approved/결재-v1.md의 REQ-05, REQ-06, REQ-07, REQ-08, docs/approved/영업일지관리-v1.md의 REQ-04
업무 규칙은 test_st10_transitions.py와 test_req05~08에서 확인한다. 여기서는 상태에 맞는 버튼이 보이는지,
버튼이 맞는 기능을 실행하는지 확인한다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

from app.repository import journal_repo
from app.services import journal_service
from tests.helpers import 다시_읽은_상태, 다시_읽은_일지, 이력, 이력_사유, 일지를_만든다
from tests.web import 화면


def _고장(*a, **k):
    raise sqlite3.OperationalError("테스트가 일부러 낸 오류")


# ── 결재 대기 목록: 세 가지 상태 ───────────────────────
def test_결재_대기_내가_결재자인_상신_일지가_오래된_것부터_보인다(conn):
    새것 = 일지를_만든다(conn, "E0001", "020", 결재자="E0010", 상태변경일시="2026-09-03 10:00:00")
    이전것 = 일지를_만든다(conn, "E0002", "020", 결재자="E0010", 상태변경일시="2026-09-02 10:00:00")
    일지를_만든다(conn, "E0001", "050", 결재자="E0010")
    w = 화면("E0010").연다("/inbox")
    # 회귀 ③: 서비스가 준 순서(상신 오래된 것부터) 그대로여야 한다
    assert [r["일지ID"] for r in w.표("SI-01")] == [이전것, 새것]
    assert f"/journals/{이전것}" in [a.attrs["href"] for a in w.root.all("a")]


def test_결재_대기_없으면_안내한다(conn):
    일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0020").연다("/inbox")
    assert w.status == 200 and w.안내[0] == "결재할 일지가 없습니다."


def test_결재_대기_오류는_0건처럼_보이지_않는다(conn, monkeypatch):
    w = 화면("E0010")
    monkeypatch.setattr(journal_repo, "list_waiting_for_signer", _고장)
    w.연다("/inbox")
    assert w.오류 == ["결재 대기 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."]
    assert w.안내 == []


# ── 상세: 작성자의 상신과 회수 ─────────────────────────
def test_반려_일지에는_상신_버튼이_있고_누르면_상신된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "040")
    w = 화면("E0001").연다(f"/journals/{jid}").누른다("JD-05")
    assert w.오류 == [] and w.성공 == ["상신했습니다."]
    assert 다시_읽은_상태(db_path, jid) == "020"


def test_AC_04_6_반려된_일지를_수정해서_다시_상신한다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "040")
    w = 화면("E0001").연다(f"/journals/{jid}")
    w.누른다("JD-13", title="수정한 제목", content="수정한 내용")
    w.연다(f"/journals/{jid}").누른다("JD-05")
    row = 다시_읽은_일지(db_path, jid)
    assert (row["C_SIGN_STAT_CD"], row["S_TITLE"], row["S_BUSI_REPT"]) == ("020", "수정한 제목", "수정한 내용")


def test_상신_일지에는_회수_버튼이_있고_누르면_회수된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020")
    w = 화면("E0001").연다(f"/journals/{jid}")
    assert "JD-05" not in w.항목                                 # 상신 일지에는 상신 버튼이 없다

    w.누른다("JD-06")

    assert w.오류 == [] and w.성공 == ["회수했습니다."]
    assert 다시_읽은_상태(db_path, jid) == "030"
    assert 이력(db_path, jid) == [("020", "030", "E0001")]


def test_완료_일지에는_상신_버튼이_없다(conn):
    jid = 일지를_만든다(conn, "E0001", "050")
    w = 화면("E0001").연다(f"/journals/{jid}")
    assert w.status == 200 and "JD-05" not in w.항목


def test_상신을_두_번_눌러도_이력은_한_건이다(conn, db_path):
    """버튼을 빠르게 두 번 눌러 같은 요청이 두 번 들어온 상황을 확인한다."""
    jid = 일지를_만든다(conn, "E0001", "010")
    first = journal_service.submit(conn, jid, "E0001")
    second = journal_service.submit(conn, jid, "E0001")
    assert first.ok and not second.ok and second.code == "E-STATE"
    assert len(이력(db_path, jid)) == 1


# ── 상세: 지정 결재자에게만 결재·반려 ──────────────────
def test_상세_결재자에게는_결재_반려_버튼이_있고_결재를_누르면_완료된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0010").연다(f"/journals/{jid}")
    assert {"JD-07", "JD-09"} <= w.항목
    assert not {"JD-05", "JD-06"} & w.항목                        # 결재자에게 작성자 버튼은 없다

    w.누른다("JD-07")

    assert w.오류 == [] and w.성공 == ["결재했습니다."]
    assert 다시_읽은_상태(db_path, jid) == "050"
    assert 이력(db_path, jid) == [("020", "050", "E0010")]
    assert not {"JD-07", "JD-09"} & w.항목                        # 완료 뒤에는 버튼이 없다


def test_상세_반려_사유를_넣고_반려하면_반려되고_사유가_이력에_글자_그대로_남는다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    사유 = "<a href='http://evil.example'>자료 보기</a> 근거를 붙여 주십시오."
    w = 화면("E0010").연다(f"/journals/{jid}").누른다("JD-09", reason=사유)
    assert w.성공 == ["반려했습니다."]
    assert 다시_읽은_상태(db_path, jid) == "040"
    assert 이력_사유(db_path, jid) == [사유]
    assert w.표("JD-10")[0]["사유"] == 사유                         # 이력 표에 글자 그대로
    assert not [a for a in w.root.all("a") if "evil" in a.attrs["href"]]


def test_상세_작성자에게는_결재_반려_버튼이_없다(conn):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0001").연다(f"/journals/{jid}")
    assert "JD-06" in w.항목 and not {"JD-07", "JD-09"} & w.항목


def test_상세_결재자가_아닌_팀장은_일지를_볼_수_없다(conn):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0020").연다(f"/journals/{jid}")
    assert w.안내 == ["일지를 찾을 수 없습니다."]
    assert "비밀" not in w.html and not {"JD-07", "JD-09"} & w.항목


# ── 주소로 행위자·기능을 바꿀 수 없다 ────────
def test_보안_주소의_emp_값으로_남의_결재_대기를_볼_수_없다(conn):
    """행위자는 로그인한 사용자뿐이다. 주소의 ?emp= 는 무시한다."""
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010", 상태변경일시="2026-09-02 10:00:00")
    w = 화면("E0020").연다("/inbox?emp=E0010&emp_no=E0010")
    assert "결재할 일지가 없습니다." in w.안내 and jid not in w.html


def test_보안_주소의_emp_값으로_남의_일지를_결재할_수_없다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0001").연다(f"/journals/{jid}?emp=E0010&emp_no=E0010")
    assert not {"JD-07", "JD-09"} & w.항목                        # 작성자(김영업)에게는 결재·반려가 없다
    assert 다시_읽은_상태(db_path, jid) == "020"


def test_보안_F5_주소에_무엇을_붙여도_상세에는_전이표의_버튼만_있다(conn):
    """명세(ST-10)에 없는 '강제 완료' 같은 숨은 버튼이 없어야 한다."""
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0010").연다(f"/journals/{jid}?admin=1&debug=1")
    main, = w.root.all("main")
    assert {b.attrs.get("data-item") for b in main.all("button")} <= {"JD-05", "JD-06", "JD-07", "JD-09", "JD-13", "JD-14"}


def test_상세_반려_사유를_비우고_반려하면_문구가_나오고_상신_상태_그대로다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    w = 화면("E0010").연다(f"/journals/{jid}")
    assert w.이름표("reason") == "반려 사유 (필수, 500자까지)"
    w.누른다("JD-09", reason="   ")
    assert w.오류 == ["반려 사유를 입력해 주십시오."]
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []
