"""REQ-C05 고객사 삭제: 수용 기준 AC-C05-1~5

기준: docs/approved/고객사관리-v1.md의 REQ-C05
계약: docs/contracts/customer.md (delete_customer)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import cust_repo
from app.services import customer_service
from tests.helpers import 고객사_건수, 다시_읽은_고객사, 번호_있는_고객사를_만든다, 일지_건수, 일지를_만든다

HAS_JOURNAL = "영업일지가 있는 고객사는 삭제할 수 없습니다. 사용 중지로 바꿔 주십시오."


@pytest.fixture
def 한빛(conn):
    return 번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")


def test_AC_C05_1_팀장이_일지가_없는_고객사를_삭제한다(conn, db_path, 한빛):
    번호_있는_고객사를_만든다(conn, "C00002", "미래물산", "2222222222")

    r = customer_service.delete_customer(conn, 한빛, "E0010")

    assert r.ok and r.code is None and r.message == "고객사를 삭제했습니다."
    assert 다시_읽은_고객사(db_path, 한빛) is None
    assert 다시_읽은_고객사(db_path, "C00002") is not None            # 다른 고객사는 그대로


def test_AC_C05_2_사원은_삭제할_수_없다(conn, db_path, 한빛):
    r = customer_service.delete_customer(conn, 한빛, "E0001")

    assert not r.ok and r.code == "E-AUTH" and r.message == "팀장만 고객사를 삭제할 수 있습니다."
    assert 다시_읽은_고객사(db_path, 한빛) is not None


@pytest.mark.parametrize("상태", ["010", "020", "050"], ids=["신규", "상신", "완료"])
def test_AC_C05_3_일지가_있는_고객사는_삭제하지_않는다(conn, db_path, 한빛, 상태):
    일지를_만든다(conn, "E0001", 상태, 고객사=한빛)

    r = customer_service.delete_customer(conn, 한빛, "E0010")

    assert not r.ok and r.code == "E-STATE" and r.message == HAS_JOURNAL
    assert 다시_읽은_고객사(db_path, 한빛) is not None and 일지_건수(db_path) == 1


def test_AC_C05_4_없는_고객사는_E_NOTFOUND(conn):
    r = customer_service.delete_customer(conn, "C99999", "E0010")
    assert not r.ok and r.code == "E-NOTFOUND" and r.message == "고객사를 찾을 수 없습니다."


def test_AC_C05_5_삭제_중_DB_오류면_E_SAVE이고_고객사는_그대로다(conn, db_path, 한빛, monkeypatch):
    def 실패하는_삭제(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(cust_repo, "delete", 실패하는_삭제)
    r = customer_service.delete_customer(conn, 한빛, "E0010")

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction
    assert 다시_읽은_고객사(db_path, 한빛) is not None


def test_보조_확인한_뒤에_일지가_저장되어도_고객사를_삭제하지_않는다(conn, db_path, 한빛, monkeypatch):
    """일지 수를 확인한 직후에 다른 사원이 일지를 저장한 경우. DB의 외래키가 막는다."""
    일지를_만든다(conn, "E0001", "010", 고객사=한빛)
    monkeypatch.setattr(cust_repo, "count_journals", lambda *a: 0)

    r = customer_service.delete_customer(conn, 한빛, "E0010")

    assert not r.ok and r.code == "E-STATE" and r.message == HAS_JOURNAL
    assert 다시_읽은_고객사(db_path, 한빛) is not None


def test_AC_C05_2_본부장도_삭제할_수_없다(conn, db_path, 한빛):
    r = customer_service.delete_customer(conn, 한빛, "E0030")

    assert not r.ok and r.code == "E-AUTH" and r.message == "팀장만 고객사를 삭제할 수 있습니다."
    assert 다시_읽은_고객사(db_path, 한빛) is not None
