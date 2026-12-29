"""REQ-08 영업일지 반려: 수용 기준 AC-08-1~7

기준: docs/approved/결재-v1.md의 REQ-08 (사유는 선택, 500자까지), 상태 변경표 docs/common/결재상태.md
계약: docs/contracts/journal-sign.md (reject)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import logging
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from tests.helpers import 결재자, 다시_읽은_상태, 이력, 이력_사유, 일지를_만든다

NOW = "2026-09-28 10:00:00"
LATER = "2026-09-28 11:00:00"
REASON = "인상 근거 자료를 첨부해 주십시오."


def test_AC_08_1_결재자가_사유와_함께_반려하면_반려로_저장되고_사유가_이력에_남는다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", REASON, now=NOW)

    assert r.ok and r.code is None and r.status == "040" and r.message == "반려했습니다."
    assert 다시_읽은_상태(db_path, jid) == "040"
    assert 이력(db_path, jid) == [("020", "040", "E0010")]
    assert 이력_사유(db_path, jid) == [REASON]


@pytest.mark.parametrize("사유", [None, "", "   "], ids=["없음", "빈칸", "공백만"])
def test_AC_08_2_사유가_없어도_반려된다(conn, db_path, 사유):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", 사유, now=NOW)

    assert r.ok
    assert 다시_읽은_상태(db_path, jid) == "040"
    assert 이력_사유(db_path, jid) == [None]


@pytest.mark.parametrize("사유, 통과", [("가" * 500, True), ("가" * 501, False), ("  " + "가" * 500 + "  ", True)],
                         ids=["500자", "501자", "앞뒤공백_빼면_500자"])
def test_AC_08_3_사유는_500자까지(conn, db_path, 사유, 통과):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", 사유, now=NOW)

    if 통과:
        assert r.ok
        assert 이력_사유(db_path, jid) == ["가" * 500]
    else:
        assert not r.ok and r.code == "E-INPUT" and r.message == "반려 사유는 500자까지 입력할 수 있습니다."
        assert 다시_읽은_상태(db_path, jid) == "020"
        assert 이력(db_path, jid) == []


@pytest.mark.parametrize("상태", ["010", "030", "040", "050"])
def test_AC_08_4_상신이_아닌_일지는_반려할_수_없다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태, 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", REASON, now=NOW)

    assert not r.ok and r.code == "E-STATE" and r.message == "상신 상태의 일지만 반려할 수 있습니다."
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 이력(db_path, jid) == []


@pytest.mark.parametrize("요청자", ["E0020", "E0002", "E0001"], ids=["다른팀_최팀장", "이영업", "작성자_김영업"])
def test_AC_08_5_그_일지의_결재자가_아니면_반려할_수_없다(conn, db_path, 요청자):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, 요청자, REASON, now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == "이 일지의 결재자만 반려할 수 있습니다."
    assert "비밀" not in r.message
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []


def test_AC_08_6_이력_저장이_실패하면_E_SAVE이고_원래_상태다_사유는_로그에_없다(conn, db_path, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    def 실패하는_이력_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_sign_hist", 실패하는_이력_저장)
    r = journal_service.reject(conn, jid, "E0010", REASON, now=NOW)

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []
    assert jid in caplog.text and REASON not in caplog.text        # 사유(사용자 글)는 로그에 남기지 않는다


def test_AC_08_7_반려된_일지는_작성자가_다시_상신할_수_있고_결재자가_다시_정해진다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert journal_service.reject(conn, jid, "E0010", REASON, now=NOW).ok

    r = journal_service.submit(conn, jid, "E0001", now=LATER)

    assert r.ok and r.status == "020"
    assert 결재자(db_path, jid) == "E0010"
    assert 이력(db_path, jid) == [("020", "040", "E0010"), ("040", "020", "E0001")]
