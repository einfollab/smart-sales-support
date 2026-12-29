"""REQ-01 영업일지 목록·상세 조회: 수용 기준 AC-01-1~6

기준: docs/approved/영업일지관리-v1.md의 REQ-01
계약: docs/contracts/journal-sign.md (my_journals, journal_detail)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from app.services.common import ReadError
from tests.helpers import 일지를_만든다


def test_AC_01_1_내_일지만_최근_순서로_나온다(conn):
    a = 일지를_만든다(conn, "E0001", "010", 작성일시="2026-09-01 09:00:00")
    b = 일지를_만든다(conn, "E0001", "020", 작성일시="2026-09-03 09:00:00")
    c = 일지를_만든다(conn, "E0001", "050", 작성일시="2026-09-02 09:00:00")
    일지를_만든다(conn, "E0002", "010", 작성일시="2026-09-04 09:00:00")   # 다른 사원의 일지

    rows = journal_service.my_journals(conn, "E0001")

    assert [r["일지ID"] for r in rows] == [b, c, a]
    assert set(rows[0]) == {"일지ID", "제목", "고객사", "상태", "작성일시"}
    assert rows[0]["상태"] == "상신"          # 코드가 아니라 이름


@pytest.mark.parametrize("상태", ["010", "020", "030", "040", "050"])
def test_AC_01_1_다섯_상태_모두_내_목록에_나온다(conn, 상태):
    """목록은 상태로 거르지 않는다."""
    jid = 일지를_만든다(conn, "E0001", 상태)

    rows = journal_service.my_journals(conn, "E0001")

    assert [r["일지ID"] for r in rows] == [jid]


def test_AC_01_2_일지가_없으면_빈_목록이다(conn):
    assert journal_service.my_journals(conn, "E0010") == []


def test_AC_01_3_조회에_실패하면_빈_목록이_아니라_오류로_알린다(conn, monkeypatch):
    일지를_만든다(conn, "E0001", "010")

    def 실패하는_조회(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "list_by_writer", 실패하는_조회)

    with pytest.raises(ReadError) as e:
        journal_service.my_journals(conn, "E0001")
    assert e.value.code == "E-READ"
    assert e.value.message == "목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."


def test_AC_01_4_다른_사원의_일지_상세는_반환하지_않는다(conn):
    jid = 일지를_만든다(conn, "E0001", "010")
    assert journal_service.journal_detail(conn, jid, "E0002") is None
    assert journal_service.journal_detail(conn, "X000000000", "E0001") is None
    mine = journal_service.journal_detail(conn, jid, "E0001")
    assert mine is not None and mine["S_BUSI_REPT"] == "비밀 내용"


@pytest.mark.parametrize("요청자", ["E0010", "E0020"], ids=["같은팀_박팀장", "다른팀_최팀장"])
def test_AC_01_4_팀장이라도_다른_사원의_일지_상세는_반환하지_않는다(conn, 요청자):
    """신규 상태에는 결재자가 아직 없다. 같은 팀의 팀장도 볼 수 없다."""
    jid = 일지를_만든다(conn, "E0001", "010")

    assert journal_service.journal_detail(conn, jid, 요청자) is None


def test_보조_상세_조회에_실패하면_오류로_알리고_원문을_전달하지_않는다(conn, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "010")

    def 실패하는_조회(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked /home/secret/app.db (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "find", 실패하는_조회)
    with pytest.raises(ReadError) as e:
        journal_service.journal_detail(conn, jid, "E0001")
    assert e.value.code == "E-READ"
    assert "secret" not in e.value.message and "locked" not in e.value.message


# ── 결재자도 상세를 본다 ────────────────────
@pytest.mark.parametrize("상태", ["020", "030", "040", "050"])
def test_AC_01_5_그_일지의_결재자는_상세를_본다_다른_팀장은_못_본다(conn, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태, 결재자="E0010")

    mine = journal_service.journal_detail(conn, jid, "E0010")

    assert mine is not None and mine["S_BUSI_REPT"] == "비밀 내용"
    assert mine["S_EMP_NM"] == "김영업"                       # 결재자에게 작성자 이름을 보인다
    assert journal_service.journal_detail(conn, jid, "E0020") is None


def test_AC_01_6_결재자여도_목록에는_내가_쓴_일지만_나온다(conn):
    일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert journal_service.my_journals(conn, "E0010") == []
