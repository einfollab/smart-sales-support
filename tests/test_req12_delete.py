"""REQ-12 영업일지 삭제: 수용 기준 AC-12-1~5

기준: docs/approved/영업일지관리-v1.md의 REQ-12
계약: docs/contracts/journal-sign.md (delete)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from tests.helpers import 다시_읽은_일지, 일지_건수, 일지를_만든다
from tests.web import 화면


def test_AC_12_1_작성자가_신규_일지를_삭제한다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "010")
    다른_일지 = 일지를_만든다(conn, "E0001", "010")

    r = journal_service.delete(conn, jid, "E0001")

    assert r.ok and r.code is None and r.message == "영업일지를 삭제했습니다."
    assert 다시_읽은_일지(db_path, jid) is None
    assert 다시_읽은_일지(db_path, 다른_일지) is not None


@pytest.mark.parametrize("상태", ["020", "030", "040", "050"], ids=["상신", "회수", "반려", "완료"])
def test_AC_12_2_신규가_아닌_일지는_삭제할_수_없다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)

    r = journal_service.delete(conn, jid, "E0001")

    assert (r.ok, r.code, r.message) == (False, "E-STATE", "신규 상태의 일지만 삭제할 수 있습니다.")
    assert 다시_읽은_일지(db_path, jid) is not None


@pytest.mark.parametrize("사번", ["E0002", "E0010"], ids=["다른_사원", "같은_부서_팀장"])
def test_AC_12_3_작성자가_아니면_삭제할_수_없다(conn, db_path, 사번):
    jid = 일지를_만든다(conn, "E0001", "010")

    r = journal_service.delete(conn, jid, 사번)

    assert (r.ok, r.code, r.message) == (False, "E-AUTH", "본인이 작성한 일지만 삭제할 수 있습니다.")
    assert 다시_읽은_일지(db_path, jid) is not None


def test_AC_12_4_없는_일지는_E_NOTFOUND(conn):
    r = journal_service.delete(conn, "X000000000", "E0001")
    assert not r.ok and r.code == "E-NOTFOUND" and r.message == "일지를 찾을 수 없습니다."


def test_AC_12_5_삭제_중_DB_오류면_E_SAVE이고_일지는_그대로다(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "010")

    def 실패하는_삭제(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "delete", 실패하는_삭제)
    r = journal_service.delete(conn, jid, "E0001")

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction
    assert 다시_읽은_일지(db_path, jid) is not None


def test_화면_신규_일지를_삭제하면_목록으로_이동한다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "010")
    w = 화면("E0001").연다(f"/journals/{jid}").누른다("JD-14")
    assert w.성공 == ["영업일지를 삭제했습니다."] and w.path == "/"
    assert 일지_건수(db_path) == 0


def test_화면_신규가_아니면_삭제_버튼이_없다(conn):
    jid = 일지를_만든다(conn, "E0001", "040")
    assert "JD-14" not in 화면("E0001").연다(f"/journals/{jid}").항목
