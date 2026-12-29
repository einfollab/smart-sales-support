"""REQ-C03 고객사 사용 중지가 영업일지에 주는 영향: 수용 기준 AC-C03-2, 3

기준: docs/approved/고객사관리-v1.md의 REQ-C03. 영업일지관리를 만드는 섹션 14에서 통과한다.
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import pytest

from app.services import customer_service, journal_service
from tests.helpers import 다시_읽은_고객사, 번호_있는_고객사를_만든다, 일지를_만든다

NOW = "2026-09-28 10:00:00"


@pytest.fixture
def 한빛(conn):
    return 번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")


def test_AC_C03_2_사용_중지하면_선택_목록에서_빠지고_쓴_일지는_그대로_보인다(conn, db_path, 한빛):
    jid = 일지를_만든다(conn, "E0001", "010", 고객사=한빛)

    r = customer_service.update_customer(conn, 한빛, "E0010", "한빛전자", None, None, "N", now=NOW)

    assert r.ok
    assert 다시_읽은_고객사(db_path, 한빛)["C_ACTIVE_YN"] == "N"
    assert 한빛 not in [c["고객사ID"] for c in journal_service.active_customers(conn)]
    assert journal_service.my_journals(conn, "E0001")[0]["고객사"] == "한빛전자"
    assert journal_service.journal_detail(conn, jid, "E0001")["S_CUST_NM"] == "한빛전자"


def test_AC_C03_3_사용_중지를_되살리면_선택_목록에_다시_나온다(conn):
    번호_있는_고객사를_만든다(conn, "C00009", "한양상사", None, 사용="N")

    r = customer_service.update_customer(conn, "C00009", "E0010", "한양상사", None, None, "Y", now=NOW)

    assert r.ok
    assert "C00009" in [c["고객사ID"] for c in journal_service.active_customers(conn)]
