"""[연습용] REQ-C02 고객사 등록 테스트 초안. 잘못된 부분을 일부러 다섯 군데 넣었다.

섹션 12에서 승인본(docs/approved/고객사관리-v1.md의 REQ-C02)과 비교해 찾는다.
검토를 연습하는 파일이므로 수정하지 않는다. pytest 를 실행해도 이 파일은 실행되지 않는다.
"""
import sqlite3

import pytest

from app.repository import cust_repo
from app.services import customer_service
from tests.helpers import 고객사_건수, 번호_있는_고객사를_만든다

NOW = "2026-09-28 10:00:00"
AUTH_MSG = "팀장만 고객사를 등록·수정할 수 있습니다."
LEN_MSG = "고객사명은 100자, 업종은 50자, 주소는 200자까지 입력할 수 있습니다."
BIZ_MSG = "사업자등록번호를 확인해 주세요."
DUP_MSG = "이미 등록된 사업자등록번호입니다."


def test_AC_C02_1_팀장이_등록하면_사용_중으로_저장된다(conn, db_path):
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)
    assert r.ok
    assert r.message == "고객사를 등록했습니다."


def test_AC_C02_2_사원은_등록할_수_없다(conn, db_path):
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0001", "새빛상사", "1234567890", now=NOW)
    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG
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


def test_AC_C02_5_이미_있는_사업자등록번호는_거부된다(conn, db_path):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1234567890", 사용="Y")
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)
    assert not r.ok and r.code == "E-INPUT" and r.message == DUP_MSG
    assert 고객사_건수(db_path) == before


@pytest.mark.parametrize("이름, 업종, 주소, 통과", [
    ("가" * 100, None, None, True),
    ("가" * 150, None, None, False),
    ("새빛상사", "나" * 50, None, True),
    ("새빛상사", "나" * 51, None, False),
    ("새빛상사", None, "다" * 200, True),
    ("새빛상사", None, "다" * 201, False),
], ids=["이름100자", "이름150자", "업종50자", "업종51자", "주소200자", "주소201자"])
def test_AC_C02_6_고객사명_100자_업종_50자_주소_200자_경계(conn, db_path, 이름, 업종, 주소, 통과):
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0010", 이름, "1234567890", 업종, 주소, now=NOW)
    if 통과:
        assert r.ok
        assert 고객사_건수(db_path) == before + 1
    else:
        assert not r.ok and r.code == "E-INPUT" and r.message == LEN_MSG
        assert 고객사_건수(db_path) == before


def test_AC_C02_7_저장_중_DB_오류면_저장되지_않는다(conn, db_path, monkeypatch):
    before = 고객사_건수(db_path)

    def 실패하는_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(cust_repo, "insert", 실패하는_저장)
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", now=NOW)
    assert not r.ok and r.code == "E-SAVE"
    assert r.message == "저장하지 못했습니다. 잠시 후 다시 시도해 주십시오."
    assert 고객사_건수(db_path) == before


def test_보조_주소가_비어_있으면_거부된다(conn, db_path):
    before = 고객사_건수(db_path)
    r = customer_service.create_customer(conn, "E0010", "새빛상사", "1234567890", "전자부품", "", now=NOW)
    assert not r.ok and r.code == "E-INPUT"
    assert 고객사_건수(db_path) == before
