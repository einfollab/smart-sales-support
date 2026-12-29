"""REQ-C02 고객사 등록: 수용 기준 AC-C02-1~7

기준: docs/approved/고객사관리-v1.md의 REQ-C02
계약: docs/contracts/customer.md (create_customer)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import re
import sqlite3

import pytest

from app.repository import cust_repo
from app.services import customer_service
from tests.helpers import 고객사_건수, 다시_읽은_고객사, 번호_있는_고객사를_만든다

NOW = "2026-09-28 10:00:00"
AUTH_MSG = "팀장만 고객사를 등록·수정할 수 있습니다."
LEN_MSG = "고객사명은 100자, 업종은 50자, 주소는 200자까지 입력할 수 있습니다."
BIZ_MSG = "사업자등록번호는 숫자 10자리로 입력해 주십시오."
DUP_MSG = "이미 등록된 사업자등록번호입니다."


def test_AC_C02_1_팀장이_등록하면_사용_중으로_저장된다(conn, db_path):
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)

    assert r.ok and r.code is None and r.message == "고객사를 등록했습니다."
    assert re.fullmatch(r"C\d{5}", r.cust_id)
    row = 다시_읽은_고객사(db_path, r.cust_id)                          # 새 연결로 다시 읽기
    assert row["S_CUST_NM"] == "새빛상사" and row["C_BIZ_REG_NO"] == "1234567890"
    assert row["C_ACTIVE_YN"] == "Y" and row["D_INST_DT"] == NOW
    assert row["S_CUST_BUSI_AREA"] is None and row["S_CUST_ADDR"] is None


@pytest.mark.parametrize("요청자", ["E0001", "E0002"], ids=["김영업", "이영업"])
def test_AC_C02_2_사원은_등록할_수_없다(conn, db_path, 요청자):
    before = 고객사_건수(db_path)

    r = customer_service.create_customer(conn, 요청자, "새빛상사", "1234567890", now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG
    assert r.cust_id is None
    assert 고객사_건수(db_path) == before


@pytest.mark.parametrize("이름", ["", "   "], ids=["빈칸", "공백만"])
def test_AC_C02_3_고객사명이_비어_있으면_거부된다(conn, db_path, 이름):
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0010", 이름, "1234567890", now=NOW)
    assert not r.ok and r.code == "E-INPUT" and r.message == "고객사명을 입력해 주십시오."
    assert 고객사_건수(db_path) == before


@pytest.mark.parametrize("번호", ["123456789", "12345678901", "123-45-67890", "12345abcde", ""],
                         ids=["9자리", "11자리", "하이픈", "글자", "빈칸"])
def test_AC_C02_4_사업자등록번호는_숫자_10자리만_받는다(conn, db_path, 번호):
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0010", "새빛상사", 번호, now=NOW)
    assert not r.ok and r.code == "E-INPUT" and r.message == BIZ_MSG
    assert 고객사_건수(db_path) == before


@pytest.mark.parametrize("사용", ["Y", "N"], ids=["사용중_고객사와_같은_번호", "사용중지_고객사와_같은_번호"])
def test_AC_C02_5_이미_있는_사업자등록번호는_거부된다(conn, db_path, 사용):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1234567890", 사용=사용)
    before = 고객사_건수(db_path)

    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)

    assert not r.ok and r.code == "E-INPUT" and r.message == DUP_MSG
    assert 고객사_건수(db_path) == before


@pytest.mark.parametrize("이름, 업종, 주소, 통과", [
    ("가" * 100, None, None, True),
    ("가" * 101, None, None, False),
    ("새빛상사", "나" * 50, None, True),
    ("새빛상사", "나" * 51, None, False),
    ("새빛상사", None, "다" * 200, True),
    ("새빛상사", None, "다" * 201, False),
], ids=["이름100자", "이름101자", "업종50자", "업종51자", "주소200자", "주소201자"])
def test_AC_C02_6_고객사명_100자_업종_50자_주소_200자_경계(conn, db_path, 이름, 업종, 주소, 통과):
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0010", 이름, "1234567890", 업종, 주소, now=NOW)
    if 통과:
        assert r.ok
        assert 고객사_건수(db_path) == before + 1
    else:
        assert not r.ok and r.code == "E-INPUT" and r.message == LEN_MSG
        assert 고객사_건수(db_path) == before


def test_AC_C02_7_저장_중_DB_오류면_E_SAVE이고_저장되지_않는다(conn, db_path, monkeypatch):
    before = 고객사_건수(db_path)

    def 실패하는_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(cust_repo, "insert", 실패하는_저장)
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)

    assert not r.ok and r.code == "E-SAVE" and r.cust_id is None
    assert r.message == "저장하지 못했습니다. 잠시 후 다시 시도해 주십시오."
    assert not conn.in_transaction
    assert 고객사_건수(db_path) == before


def test_보조_앞뒤_공백은_빼고_저장하고_빈_선택값은_비워_둔다(conn, db_path):
    r = customer_service.create_customer(conn, "E0010", "  새빛상사 ", " 1234567890 ", "  ", " 서울 ", now=NOW)
    assert r.ok
    row = 다시_읽은_고객사(db_path, r.cust_id)
    assert row["S_CUST_NM"] == "새빛상사" and row["C_BIZ_REG_NO"] == "1234567890"
    assert row["S_CUST_BUSI_AREA"] is None and row["S_CUST_ADDR"] == "서울"


def test_보조_새_고객사_ID는_C_형식_중_가장_큰_번호_다음이다(conn):
    번호_있는_고객사를_만든다(conn, "C00009", "한양상사", None, 사용="N")
    번호_있는_고객사를_만든다(conn, "X00050", "형식다름", None)        # 형식이 다른 ID는 세지 않는다
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)
    assert r.cust_id == "C00010"


def test_보조_동시에_같은_번호로_등록되면_유일_인덱스가_하나를_막는다(conn, db_path, monkeypatch):
    """두 팀장이 거의 같은 때 등록: 둘 다 '중복 없음'을 읽은 뒤 저장하는 경우."""
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1234567890")   # 먼저 저장된 쪽
    monkeypatch.setattr(cust_repo, "find_by_biz_reg_no", lambda *a, **k: None)   # 읽을 때는 없었다
    before = 고객사_건수(db_path)

    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)

    assert not r.ok and r.code == "E-INPUT" and r.message == DUP_MSG
    assert not conn.in_transaction
    assert 고객사_건수(db_path) == before


def test_AC_C02_2_본부장도_등록할_수_없다(conn, db_path):
    r = customer_service.create_customer(conn, "E0030", "새빛상사", "1234567890", now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG
    assert 고객사_건수(db_path) == 0
