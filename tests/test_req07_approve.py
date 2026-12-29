"""REQ-07 영업일지 결재: 수용 기준 AC-07-1~7

기준: docs/approved/결재-v1.md의 REQ-07, 전이표 docs/common/결재상태.md (ST-10)
계약: docs/contracts/journal-sign.md (approve, sign_inbox)
전이표의 모든 칸은 tests/test_st10_transitions.py 가 본다. 여기서는 AC를 그대로 옮긴다.
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import journal_repo
from app.repository.db import connect
from app.services import journal_service
from app.services.common import ReadError
from tests.helpers import _read, 다시_읽은_상태, 이력, 일지를_만든다

NOW = "2026-09-28 10:00:00"
STATE_MSG = "상신 상태의 일지만 결재할 수 있습니다."
AUTH_MSG = "이 일지의 결재자만 결재할 수 있습니다."


def test_AC_07_1_결재자가_결재하면_완료로_저장되고_이력이_남는다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.approve(conn, jid, "E0010", now=NOW)

    assert r.ok and r.code is None and r.status == "050" and r.message == "결재했습니다."
    assert 다시_읽은_상태(db_path, jid) == "050"
    assert 이력(db_path, jid) == [("020", "050", "E0010")]
    assert _read(db_path, "SELECT D_ACT_DT FROM TB_SIGN_HIST WHERE C_BUSI_REPT_ID = ?", (jid,))[0][0] == NOW


@pytest.mark.parametrize("상태", ["010", "030", "040", "050"])
def test_AC_07_2_상신이_아닌_일지는_결재할_수_없다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태, 결재자="E0010")

    r = journal_service.approve(conn, jid, "E0010", now=NOW)

    assert not r.ok and r.code == "E-STATE" and r.message == STATE_MSG
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 이력(db_path, jid) == []


@pytest.mark.parametrize("요청자", ["E0020", "E0002", "E0001"], ids=["다른팀_최팀장", "이영업", "작성자_김영업"])
def test_AC_07_3_그_일지의_결재자가_아니면_결재할_수_없다(conn, db_path, 요청자):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.approve(conn, jid, 요청자, now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG
    assert "비밀" not in r.message and r.status is None
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []


def test_AC_07_4_이력_저장이_실패하면_성공으로_표시하지_않고_원래_상태다(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    def 실패하는_이력_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_sign_hist", 실패하는_이력_저장)
    r = journal_service.approve(conn, jid, "E0010", now=NOW)

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []


def test_AC_07_5_결재_대기_목록은_내가_결재자인_상신_일지만_오래된_것부터(conn):
    a = 일지를_만든다(conn, "E0001", "020", 결재자="E0010", 상태변경일시="2026-09-03 10:00:00")
    b = 일지를_만든다(conn, "E0002", "020", 결재자="E0010", 상태변경일시="2026-09-02 10:00:00")
    일지를_만든다(conn, "E0001", "050", 결재자="E0010", 상태변경일시="2026-09-01 10:00:00")   # 완료
    일지를_만든다(conn, "E0001", "020", 결재자="E0020", 상태변경일시="2026-09-01 10:00:00")   # 남의 결재

    rows = journal_service.sign_inbox(conn, "E0010")

    assert [r["일지ID"] for r in rows] == [b, a]
    assert set(rows[0]) == {"일지ID", "제목", "작성자", "고객사", "상신일시"}
    assert rows[0]["작성자"] == "이영업" and rows[0]["상신일시"] == "2026-09-02 10:00:00"


def test_AC_07_6_결재할_일지가_없으면_빈_목록이다(conn):
    일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert journal_service.sign_inbox(conn, "E0020") == []
    assert journal_service.sign_inbox(conn, "E0001") == []          # 팀장이 아니어도 오류가 아니라 빈 목록


def test_AC_07_6_결재_대기_목록을_못_읽으면_오류로_알리고_원문을_전달하지_않는다(conn, monkeypatch):
    def 실패하는_조회(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked /home/secret/app.db (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "list_waiting_for_signer", 실패하는_조회)
    with pytest.raises(ReadError) as e:
        journal_service.sign_inbox(conn, "E0010")
    assert e.value.code == "E-READ"
    assert e.value.message == "결재 대기 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."


def test_AC_07_7_결재자가_읽은_뒤_작성자가_먼저_회수하면_결재는_E_STATE(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    원래_find = journal_repo.find

    def 읽은_직후_작성자가_회수(c, journal_id):
        row = 원래_find(c, journal_id)
        monkeypatch.setattr(journal_repo, "find", 원래_find)
        other = connect(db_path)
        try:
            assert journal_service.withdraw(other, journal_id, "E0001", now=NOW).ok
        finally:
            other.close()
        return row

    monkeypatch.setattr(journal_repo, "find", 읽은_직후_작성자가_회수)
    r = journal_service.approve(conn, jid, "E0010", now=NOW)

    assert not r.ok and r.code == "E-STATE"
    assert 다시_읽은_상태(db_path, jid) == "030"
    assert 이력(db_path, jid) == [("020", "030", "E0001")]


def test_보조_결재하면_결재_대기_목록에서_빠진다(conn):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert [r["일지ID"] for r in journal_service.sign_inbox(conn, "E0010")] == [jid]
    journal_service.approve(conn, jid, "E0010", now=NOW)
    assert journal_service.sign_inbox(conn, "E0010") == []
