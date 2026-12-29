"""REQ-C03 고객사 수정 (사용 중지 포함): 수용 기준 AC-C03-1, 4~7

기준: docs/approved/고객사관리-v1.md의 REQ-C03
계약: docs/contracts/customer.md (update_customer)
AC-C03-2, 3은 영업일지 화면이 있어야 확인할 수 있어 test_reqC03_journal.py에 있다.
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import cust_repo
from app.services import customer_service
from tests.helpers import 다시_읽은_고객사, 번호_있는_고객사를_만든다

NOW = "2026-09-28 10:00:00"
AUTH_MSG = "팀장만 고객사를 등록·수정할 수 있습니다."


@pytest.fixture
def 한빛(conn):
    return 번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")


def test_AC_C03_1_팀장이_수정하면_값이_바뀌고_사업자등록번호는_그대로다(conn, db_path, 한빛):
    r = customer_service.update_customer(conn, 한빛, "E0010", "한빛전자(주)", "전자부품", "서울 금천구", "Y",
                                         now=NOW)

    assert r.ok and r.code is None and r.message == "고객사 정보를 수정했습니다." and r.cust_id == 한빛
    row = 다시_읽은_고객사(db_path, 한빛)
    assert (row["S_CUST_NM"], row["S_CUST_BUSI_AREA"], row["S_CUST_ADDR"]) == ("한빛전자(주)", "전자부품", "서울 금천구")
    assert row["C_BIZ_REG_NO"] == "1111111111"
    assert row["D_UPD_DT"] == NOW


def test_AC_C03_4_사원은_수정할_수_없다(conn, db_path, 한빛):
    r = customer_service.update_customer(conn, 한빛, "E0001", "바꾼이름", None, None, "N", now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG
    row = 다시_읽은_고객사(db_path, 한빛)
    assert row["S_CUST_NM"] == "한빛전자" and row["C_ACTIVE_YN"] == "Y" and row["D_UPD_DT"] is None


def test_AC_C03_5_없는_고객사는_E_NOTFOUND(conn):
    r = customer_service.update_customer(conn, "C99999", "E0010", "아무개", None, None, "Y", now=NOW)
    assert not r.ok and r.code == "E-NOTFOUND" and r.message == "고객사를 찾을 수 없습니다."


@pytest.mark.parametrize("이름, 사용, 문구", [
    ("", "Y", "고객사명을 입력해 주십시오."),
    ("가" * 101, "Y", "고객사명은 100자, 업종은 50자, 주소는 200자까지 입력할 수 있습니다."),
    ("한빛전자", "X", "사용 여부를 선택해 주십시오."),
], ids=["이름빈칸", "이름101자", "사용여부X"])
def test_AC_C03_6_입력이_잘못되면_아무것도_바꾸지_않는다(conn, db_path, 한빛, 이름, 사용, 문구):
    r = customer_service.update_customer(conn, 한빛, "E0010", 이름, "바뀐업종", None, 사용, now=NOW)

    assert not r.ok and r.code == "E-INPUT" and r.message == 문구
    row = 다시_읽은_고객사(db_path, 한빛)
    assert row["S_CUST_NM"] == "한빛전자" and row["S_CUST_BUSI_AREA"] is None and row["C_ACTIVE_YN"] == "Y"


def test_AC_C03_7_저장_중_DB_오류면_E_SAVE이고_값은_그대로다(conn, db_path, 한빛, monkeypatch):
    def 실패하는_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(cust_repo, "update", 실패하는_저장)
    r = customer_service.update_customer(conn, 한빛, "E0010", "한빛전자(주)", None, None, "N", now=NOW)

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction
    row = 다시_읽은_고객사(db_path, 한빛)
    assert row["S_CUST_NM"] == "한빛전자" and row["C_ACTIVE_YN"] == "Y"


def test_AC_C03_4_본부장도_수정할_수_없다(conn, db_path, 한빛):
    r = customer_service.update_customer(conn, 한빛, "E0030", "바꾼이름", None, None, "N", now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG
    assert 다시_읽은_고객사(db_path, 한빛)["S_CUST_NM"] == "한빛전자"
