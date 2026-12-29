"""REQ-05 영업일지 상신: 수용 기준 AC-05-1~10

기준: docs/approved/결재-v1.md의 REQ-05
계약: docs/contracts/journal-sign.md (submit)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from tests.helpers import 결재자, 다시_읽은_상태, 사원을_바꾼다, 이력, 일지를_만든다

NOW = "2026-09-27 10:00:00"
STATE_MSG = "신규·회수·반려 상태의 일지만 상신할 수 있습니다."


def test_AC_05_1_반려_일지를_작성자가_상신하면_상신으로_저장된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "040")

    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert r.ok and r.status == "020"
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == [("040", "020", "E0001")]


@pytest.mark.parametrize("상태", ["010", "030"])
def test_AC_05_1_신규_회수_일지도_상신할_수_있다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)
    assert journal_service.submit(conn, jid, "E0001", now=NOW).ok
    assert 다시_읽은_상태(db_path, jid) == "020"


@pytest.mark.parametrize("상태", ["050", "020"])
def test_AC_05_2_완료_상신_일지는_거부되고_상태가_유지된다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)

    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert not r.ok and r.code == "E-STATE" and r.message == STATE_MSG
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 이력(db_path, jid) == []


@pytest.mark.parametrize("요청자", ["E0002", "E0010"])  # 다른 사원, 같은 부서 팀장
def test_AC_05_3_작성자가_아니면_거부되고_일지_내용을_반환하지_않는다(conn, db_path, 요청자):
    jid = 일지를_만든다(conn, "E0001", "010")

    r = journal_service.submit(conn, jid, 요청자, now=NOW)

    assert not r.ok and r.code == "E-AUTH"
    assert "비밀" not in r.message and r.status is None
    assert 다시_읽은_상태(db_path, jid) == "010"
    assert 이력(db_path, jid) == []


def test_AC_05_4_이력_저장이_실패하면_성공으로_표시하지_않고_원래_상태다(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "010")

    def 실패하는_이력_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_sign_hist", 실패하는_이력_저장)

    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction               # 트랜잭션이 열린 채 남지 않았다 (ROLLBACK 했다)
    assert 다시_읽은_상태(db_path, jid) == "010"  # 상태 변경도 함께 취소됐다
    assert 이력(db_path, jid) == []


def test_보조_없는_일지는_E_NOTFOUND(conn):
    r = journal_service.submit(conn, "X000000000", "E0001", now=NOW)
    assert not r.ok and r.code == "E-NOTFOUND"


def test_보조_읽은_뒤에_상태가_바뀌었으면_E_STATE(conn, db_path, monkeypatch):
    """다른 탭에서 이미 상신한 경우: 서비스가 읽은 상태(010)와 실제 상태(020)가 다르다."""
    jid = 일지를_만든다(conn, "E0001", "020")
    원래_find = journal_repo.find

    def 이전_상태를_읽는_find(c, journal_id):
        row = dict(원래_find(c, journal_id))
        row["C_SIGN_STAT_CD"] = "010"
        return row

    monkeypatch.setattr(journal_repo, "find", 이전_상태를_읽는_find)
    r = journal_service.submit(conn, jid, "E0001", now=NOW)
    assert not r.ok and r.code == "E-STATE"
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []


# ── 결재자 저장 (CHK-03) ─────────────────────
LATER = "2026-09-28 11:00:00"


def test_AC_05_4_이력_저장이_실패하면_결재자도_저장되지_않는다(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "010")

    def 실패하는_이력_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_sign_hist", 실패하는_이력_저장)
    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert not r.ok and r.code == "E-SAVE"
    assert 결재자(db_path, jid) is None


def test_AC_05_5_상신하면_작성_당시_부서의_팀장이_결재자로_저장된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "010")

    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert r.ok
    assert 결재자(db_path, jid) == "E0010"


def test_AC_05_6_팀장이_바뀌어도_저장된_결재자는_그대로이고_다시_상신하면_새로_정한다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "010")
    assert journal_service.submit(conn, jid, "E0001", now=NOW).ok

    사원을_바꾼다(conn, "E0010", 팀장="N")          # 박팀장 팀장 해제
    사원을_바꾼다(conn, "E0002", 팀장="Y")          # 이영업이 새 팀장

    assert 결재자(db_path, jid) == "E0010"           # 이미 상신된 일지는 그대로
    conn.execute("UPDATE TB_BUSI_REPT SET C_SIGN_STAT_CD = '040' WHERE C_BUSI_REPT_ID = ?", (jid,))  # 반려됨
    assert journal_service.submit(conn, jid, "E0001", now=LATER).ok
    assert 결재자(db_path, jid) == "E0002"           # 다시 상신한 순간의 팀장


def test_AC_05_7_작성자가_부서를_옮겨도_작성_당시_부서의_팀장이_결재자다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "010")        # 영업1팀일 때 씀
    사원을_바꾼다(conn, "E0001", 부서="D0002")       # 지금은 영업2팀 (팀장 최팀장 E0020)

    assert journal_service.submit(conn, jid, "E0001", now=NOW).ok
    assert 결재자(db_path, jid) == "E0010"


@pytest.mark.parametrize("바꾸기", [{"팀장": "N"}, {"재직": "N"}], ids=["팀장_해제", "팀장_퇴사"])
def test_AC_05_8_부서에_재직_중_팀장이_없으면_상신하지_않는다(conn, db_path, 바꾸기):
    jid = 일지를_만든다(conn, "E0001", "010")
    사원을_바꾼다(conn, "E0010", **바꾸기)

    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert not r.ok and r.code == "E-STATE"
    assert r.message == "부서에 결재할 팀장이 없어 상신할 수 없습니다. 영업지원팀에 문의해 주십시오."
    assert 다시_읽은_상태(db_path, jid) == "010" and 결재자(db_path, jid) is None
    assert 이력(db_path, jid) == []


def test_AC_05_9_부서에_팀장이_둘_이상이면_상신하지_않는다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "010")
    사원을_바꾼다(conn, "E0002", 팀장="Y")

    r = journal_service.submit(conn, jid, "E0001", now=NOW)

    assert not r.ok and r.code == "E-STATE"
    assert r.message == "부서에 팀장이 두 명 이상이라 결재자를 정할 수 없습니다. 영업지원팀에 문의해 주십시오."
    assert 다시_읽은_상태(db_path, jid) == "010" and 결재자(db_path, jid) is None
    assert 이력(db_path, jid) == []


def test_AC_05_10_팀장이_쓴_일지는_이번_범위에서_상신하지_않는다(conn, db_path):
    jid = 일지를_만든다(conn, "E0010", "010")        # 박팀장(영업1팀 팀장)이 씀: CHK-16

    r = journal_service.submit(conn, jid, "E0010", now=NOW)

    assert not r.ok and r.code == "E-STATE"
    assert r.message == "팀장이 작성한 일지는 아직 상신할 수 없습니다. (상위 결재 체계 결정 대기)"
    assert 다시_읽은_상태(db_path, jid) == "010" and 결재자(db_path, jid) is None
    assert 이력(db_path, jid) == []


def test_보조_상태가_틀리면_결재자보다_상태를_먼저_알린다(conn):
    """검사 순서 ③ 상태 → ④ 결재자. 팀장이 없어도 완료 일지는 상태 문구."""
    jid = 일지를_만든다(conn, "E0001", "050")
    사원을_바꾼다(conn, "E0010", 팀장="N")
    r = journal_service.submit(conn, jid, "E0001", now=NOW)
    assert r.code == "E-STATE" and r.message == STATE_MSG
