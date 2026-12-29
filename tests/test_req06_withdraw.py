"""REQ-06 영업일지 회수: 수용 기준 AC-06-1~3 (선택 과제)

기준: docs/approved/결재-v1.md의 REQ-06
계약: docs/contracts/journal-sign.md (withdraw)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import pytest

from app.services import journal_service
from tests.helpers import 다시_읽은_상태, 이력, 일지를_만든다

NOW = "2026-09-27 10:00:00"


def test_AC_06_1_상신_일지를_작성자가_회수하면_회수로_저장된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020")
    r = journal_service.withdraw(conn, jid, "E0001", now=NOW)
    assert r.ok and r.status == "030"
    assert 다시_읽은_상태(db_path, jid) == "030"
    assert 이력(db_path, jid) == [("020", "030", "E0001")]


@pytest.mark.parametrize("상태", ["010", "040", "050", "030"])
def test_AC_06_2_상신이_아닌_일지는_회수가_거부된다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)
    r = journal_service.withdraw(conn, jid, "E0001", now=NOW)
    assert not r.ok and r.code == "E-STATE"
    assert r.message == "상신 상태의 일지만 회수할 수 있습니다."
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 이력(db_path, jid) == []


def test_AC_06_3_작성자가_아니면_회수가_거부된다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020")
    r = journal_service.withdraw(conn, jid, "E0002", now=NOW)
    assert not r.ok and r.code == "E-AUTH"
    assert r.message == "본인이 작성한 일지만 회수할 수 있습니다."
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []
