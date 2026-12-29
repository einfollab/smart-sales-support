"""REQ-03 영업일지 작성: 수용 기준 AC-03-1~4

기준: docs/approved/영업일지관리-v1.md의 REQ-03
계약: docs/contracts/journal-sign.md (create)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import re
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from app.services.common import ReadError
from tests.helpers import 고객사를_만든다, 다시_읽은_일지, 일지_건수, 일지를_만든다

NOW = "2026-09-27 10:00:00"
INPUT_LEN_MSG = "제목은 200자, 내용은 4000자까지 입력할 수 있습니다."


@pytest.mark.parametrize("작성자, 부서", [("E0001", "D0001"), ("E0020", "D0002")], ids=["김영업", "최팀장"])
def test_AC_03_1_작성하면_신규로_저장되고_작성자와_작성_당시_부서가_남는다(conn, db_path, 작성자, 부서):
    # ① 조건: 사원과 그 사원의 부서, 사용 중인 고객사
    고객사를_만든다(conn, "C00001")
    # ② 입력
    r = journal_service.create(conn, 작성자, "C00001", "첫 방문", "면담", now=NOW)
    # ③ 결과
    assert r.ok and r.code is None and r.message == "영업일지를 저장했습니다."
    assert re.fullmatch(r"R\d{9}", r.journal_id)
    # ④ 보존: 새 연결로 다시 읽기
    row = 다시_읽은_일지(db_path, r.journal_id)
    assert row["C_SIGN_STAT_CD"] == "010"
    assert row["C_INST_EMP_NO"] == 작성자 and row["C_DEPT_NO"] == 부서
    assert row["C_CUST_ID"] == "C00001" and row["S_BUSI_REPT"] == "면담"
    assert row["D_INST_DT"] == NOW


def test_AC_03_1_제목은_없어도_된다(conn, db_path):
    고객사를_만든다(conn, "C00001")
    r = journal_service.create(conn, "E0001", "C00001", "", "면담", now=NOW)
    assert r.ok
    assert 다시_읽은_일지(db_path, r.journal_id) is not None


@pytest.mark.parametrize("내용", ["", "   ", "\n\t"], ids=["빈값", "공백만", "줄바꿈탭"])
def test_AC_03_2_내용이_비어_있으면_거부되고_저장되지_않는다(conn, db_path, 내용):
    고객사를_만든다(conn, "C00001")
    before = 일지_건수(db_path)
    r = journal_service.create(conn, "E0001", "C00001", "제목", 내용, now=NOW)
    assert not r.ok and r.code == "E-INPUT" and r.message == "내용을 입력해 주십시오."
    assert r.journal_id is None
    assert 일지_건수(db_path) == before


@pytest.mark.parametrize("고객사", ["C99999", "C00009"], ids=["없는고객사", "사용중지"])
def test_AC_03_3_없거나_사용_중지된_고객사는_거부된다(conn, db_path, 고객사):
    고객사를_만든다(conn, "C00009", 사용="N")
    before = 일지_건수(db_path)
    r = journal_service.create(conn, "E0001", 고객사, "제목", "면담", now=NOW)
    assert not r.ok and r.code == "E-INPUT" and r.message == "고객사를 선택해 주십시오."
    assert 일지_건수(db_path) == before


@pytest.mark.parametrize("제목, 내용, 통과", [
    ("가" * 200, "면담", True),    # 경계 안쪽
    ("가" * 201, "면담", False),   # 경계 바깥
    ("제목", "나" * 4000, True),
    ("제목", "나" * 4001, False),
], ids=["제목200자", "제목201자", "내용4000자", "내용4001자"])
def test_AC_03_4_제목_200자_내용_4000자_경계(conn, db_path, 제목, 내용, 통과):
    고객사를_만든다(conn, "C00001")
    before = 일지_건수(db_path)
    r = journal_service.create(conn, "E0001", "C00001", 제목, 내용, now=NOW)
    if 통과:
        assert r.ok
        assert 일지_건수(db_path) == before + 1
    else:
        assert not r.ok and r.code == "E-INPUT" and r.message == INPUT_LEN_MSG
        assert 일지_건수(db_path) == before


def test_보조_새_일지_ID는_R_형식_중_가장_큰_번호_다음이다(conn):
    일지를_만든다(conn, "E0001", "010", 일지ID="R000000007")
    일지를_만든다(conn, "E0001", "010", 일지ID="T000000050")   # 형식이 다른 ID는 세지 않는다
    r = journal_service.create(conn, "E0001", "C00001", "", "면담", now=NOW)
    assert r.journal_id == "R000000008"


def test_보조_저장_중_DB_오류면_E_SAVE이고_저장되지_않는다(conn, db_path, monkeypatch):
    고객사를_만든다(conn, "C00001")
    before = 일지_건수(db_path)

    def 실패하는_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_journal", 실패하는_저장)
    r = journal_service.create(conn, "E0001", "C00001", "", "면담", now=NOW)
    assert not r.ok and r.code == "E-SAVE" and r.journal_id is None
    assert not conn.in_transaction
    assert 일지_건수(db_path) == before


def test_보조_규칙4_고객사_선택_목록에는_사용_중인_고객사만_나온다(conn):
    """사용 중인 고객사만 선택할 수 있다. AC-03-3은 저장을 거부하는지 보고, 여기에서는 선택 목록을 본다."""
    고객사를_만든다(conn, "C00001")
    고객사를_만든다(conn, "C00009", 사용="N")

    ids = [c["고객사ID"] for c in journal_service.active_customers(conn)]

    assert ids == ["C00001"]


def test_보조_고객사_선택_목록을_못_읽으면_빈_목록이_아니라_오류로_알린다(conn, monkeypatch):
    """계약(journal-sign.md): active_customers 는 조회 실패면 ReadError. '없음(0건)'으로 보지 않는다."""
    고객사를_만든다(conn, "C00001")

    def 실패하는_조회(*a, **k):
        raise sqlite3.OperationalError("테스트가 일부러 낸 오류")

    monkeypatch.setattr(journal_repo, "list_active_customers", 실패하는_조회)
    with pytest.raises(ReadError) as e:
        journal_service.active_customers(conn)
    assert e.value.code == "E-READ"
