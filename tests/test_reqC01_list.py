"""REQ-C01 고객사 목록·검색: 수용 기준 AC-C01-1~6

기준: docs/approved/고객사관리-v1.md의 REQ-C01
계약: docs/contracts/customer.md (customers, customer_detail)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import cust_repo
from app.services import customer_service
from app.services.common import ReadError
from tests.helpers import 번호_있는_고객사를_만든다


def _세_고객사(conn):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    번호_있는_고객사를_만든다(conn, "C00002", "한빛상사", "2222222222", 사용="N")
    번호_있는_고객사를_만든다(conn, "C00003", "미래물산", "3333333333")


def test_AC_C01_1_이름_일부로_검색하면_맞는_고객사만_이름순으로_나온다(conn):
    _세_고객사(conn)

    rows = customer_service.customers(conn, "E0001", "한빛")        # 사원도 볼 수 있다

    assert [r["고객사ID"] for r in rows] == ["C00002", "C00001"]      # 한빛상사, 한빛전자
    assert set(rows[0]) == {"고객사ID", "고객사명", "사업자등록번호", "업종", "사용"}
    assert rows[0]["사용"] == "사용 중지" and rows[1]["사용"] == "사용 중"    # 코드가 아니라 이름


@pytest.mark.parametrize("사용, 기대", [
    ("Y", ["C00003", "C00001"]),
    ("N", ["C00002"]),
    (None, ["C00003", "C00002", "C00001"]),
], ids=["사용중", "사용중지", "전체"])
def test_AC_C01_2_사용_여부로_거른다(conn, 사용, 기대):
    _세_고객사(conn)

    rows = customer_service.customers(conn, "E0001", "", 사용)

    assert [r["고객사ID"] for r in rows] == 기대


@pytest.mark.parametrize("검색어, 건수", [
    ("  한빛  ", 2),
    ("", 3),
    ("%", 0),
    ("_", 0),
], ids=["앞뒤공백", "빈검색어", "퍼센트는_글자", "밑줄은_글자"])
def test_AC_C01_3_검색어는_앞뒤_공백을_빼고_특수_기호는_글자_그대로_찾는다(conn, 검색어, 건수):
    _세_고객사(conn)

    rows = customer_service.customers(conn, "E0001", 검색어)

    assert len(rows) == 건수                                         # 0건도 오류가 아니다


def test_보안_따옴표가_든_검색어도_글자_그대로_찾는다(conn):
    """검색어를 SQL 글자에 이어 붙이면 따옴표에서 SQL 이 깨진다. 값은 ? 로만 넘긴다."""
    번호_있는_고객사를_만든다(conn, "C00011", "O'Neil 상사", "1111111112")
    번호_있는_고객사를_만든다(conn, "C00012", "한빛전자", "1111111113")
    rows = customer_service.customers(conn, "E0001", "O'Neil")
    assert [r["고객사명"] for r in rows] == ["O'Neil 상사"]


def test_보안_SQL_조각을_검색어로_넣어도_조건이_바뀌지_않는다(conn):
    번호_있는_고객사를_만든다(conn, "C00011", "한빛전자", "1111111112")
    번호_있는_고객사를_만든다(conn, "C00012", "한양상사", "1111111113", 사용="N")
    rows = customer_service.customers(conn, "E0001", "%' OR 1=1 --", "Y")
    assert rows == []                                             # 그런 이름의 고객사는 없다: 사용 중지도 나오지 않는다


def test_AC_C01_4_상세에는_고객사_정보가_나온다(conn):
    _세_고객사(conn)

    d = customer_service.customer_detail(conn, "C00001", "E0001")

    assert d["S_CUST_NM"] == "한빛전자" and d["C_BIZ_REG_NO"] == "1111111111"
    assert d["사용"] == "사용 중"


def test_AC_C01_4_없는_고객사_상세는_None(conn):
    assert customer_service.customer_detail(conn, "C99999", "E0001") is None


def test_AC_C01_5_조회에_실패하면_빈_목록이_아니라_오류로_알린다(conn, monkeypatch):
    _세_고객사(conn)

    def 실패하는_조회(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked /home/secret/app.db (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(cust_repo, "search", 실패하는_조회)

    with pytest.raises(ReadError) as e:
        customer_service.customers(conn, "E0001", "한빛")
    assert e.value.code == "E-READ"
    assert e.value.message == "고객사 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."


@pytest.mark.parametrize("요청자", ["E9999", "E0099"], ids=["없는사원", "퇴사사원"])
def test_AC_C01_6_없거나_퇴사한_사원에게는_목록을_주지_않는다(conn, 요청자):
    _세_고객사(conn)
    conn.execute("INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN)"
                 " VALUES ('E0099', '퇴사자', 'D0001', 'N', 'N')")

    with pytest.raises(ReadError) as e:
        customer_service.customers(conn, 요청자)
    assert e.value.code == "E-AUTH"
    assert e.value.message == "로그인 정보를 확인할 수 없습니다."


def test_보조_상세_조회에_실패하면_오류로_알리고_원문을_전달하지_않는다(conn, monkeypatch):
    _세_고객사(conn)

    def 실패하는_조회(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked /home/secret/app.db (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(cust_repo, "find", 실패하는_조회)
    with pytest.raises(ReadError) as e:
        customer_service.customer_detail(conn, "C00001", "E0001")
    assert e.value.code == "E-READ"
    assert e.value.message == "고객사 정보를 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."


def test_보조_번호가_없는_고객사도_목록에_빈칸으로_나온다(conn):
    """사업자등록번호와 업종은 비어 있을 수 있다."""
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", None)

    rows = customer_service.customers(conn, "E0001")

    assert rows[0]["사업자등록번호"] == "" and rows[0]["업종"] == ""
