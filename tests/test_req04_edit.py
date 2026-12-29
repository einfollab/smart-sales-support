"""REQ-04 영업일지 수정: 수용 기준 AC-04-1~6

기준: docs/approved/영업일지관리-v1.md의 REQ-04
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from tests.helpers import 다시_읽은_상태, 다시_읽은_일지, 이력, 일지를_만든다
from tests.web import 화면

NOW = "2026-12-28 10:00:00"


def 글(db_path, jid):
    d = 다시_읽은_일지(db_path, jid)
    return d["S_TITLE"], d["S_BUSI_REPT"]


@pytest.mark.parametrize("상태", ["010", "030", "040"])
def test_AC_04_1_작성자가_수정하면_제목과_내용만_바뀐다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)
    전 = 다시_읽은_일지(db_path, jid)
    r = journal_service.edit(conn, jid, "E0001", " 수정한 제목 ", " 수정한 내용 ", now=NOW)
    후 = 다시_읽은_일지(db_path, jid)
    assert r.ok and r.message == "영업일지를 수정했습니다."
    assert (후["S_TITLE"], 후["S_BUSI_REPT"], 후["D_UPD_DT"]) == ("수정한 제목", "수정한 내용", NOW)
    for 칸 in ("C_SIGN_STAT_CD", "C_DEPT_NO", "C_CUST_ID", "D_INST_DT", "C_SIGNER_EMP_NO"):
        assert 전[칸] == 후[칸]
    assert 이력(db_path, jid) == []


@pytest.mark.parametrize("상태", ["020", "050"])
def test_AC_04_2_상신과_완료는_수정할_수_없다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)
    전 = 글(db_path, jid)
    r = journal_service.edit(conn, jid, "E0001", "새 제목", "새 내용")
    assert (r.ok, r.code, r.message) == (False, "E-STATE", "신규·회수·반려 상태의 일지만 수정할 수 있습니다.")
    assert 글(db_path, jid) == 전


@pytest.mark.parametrize("사번", ["E0002", "E0010"])
def test_AC_04_3_작성자가_아니면_수정할_수_없다(conn, db_path, 사번):
    jid = 일지를_만든다(conn, "E0001", "010")
    전 = 글(db_path, jid)
    r = journal_service.edit(conn, jid, 사번, "새 제목", "새 내용")
    assert (r.ok, r.code, r.message) == (False, "E-AUTH", "본인이 작성한 일지만 수정할 수 있습니다.")
    assert 글(db_path, jid) == 전


@pytest.mark.parametrize("제목, 내용, 문구", [
    ("제목", "   ", "내용을 입력해 주십시오."),
    ("가" * 201, "내용", "제목은 200자, 내용은 4000자까지 입력할 수 있습니다."),
    ("제목", "가" * 4001, "제목은 200자, 내용은 4000자까지 입력할 수 있습니다."),
])
def test_AC_04_4_입력_규칙은_작성과_같다(conn, db_path, 제목, 내용, 문구):
    jid = 일지를_만든다(conn, "E0001", "040")
    전 = 글(db_path, jid)
    r = journal_service.edit(conn, jid, "E0001", 제목, 내용)
    assert (r.ok, r.code, r.message) == (False, "E-INPUT", 문구)
    assert 글(db_path, jid) == 전


def test_AC_04_5_저장_중_오류면_그대로다(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "010")
    전 = 글(db_path, jid)
    def 오류(*a, **k):
        raise sqlite3.OperationalError("주입한 오류")
    monkeypatch.setattr(journal_repo, "update_text", 오류)
    r = journal_service.edit(conn, jid, "E0001", "새 제목", "새 내용")
    assert (r.ok, r.code) == (False, "E-SAVE")
    assert 글(db_path, jid) == 전


def test_AC_04_5_수정하는_사이_상신되면_저장하지_않는다(conn, db_path, monkeypatch):
    jid = 일지를_만든다(conn, "E0001", "010")
    전 = 글(db_path, jid)
    읽은_것 = journal_repo.find(conn, jid)
    conn.execute("UPDATE TB_BUSI_REPT SET C_SIGN_STAT_CD = '020' WHERE C_BUSI_REPT_ID = ?", (jid,))
    monkeypatch.setattr(journal_repo, "find", lambda *a: 읽은_것)      # 상신되기 전에 읽었다고 본다
    r = journal_service.edit(conn, jid, "E0001", "새 제목", "새 내용")
    assert (r.ok, r.code) == (False, "E-STATE")
    assert 글(db_path, jid) == 전


@pytest.mark.parametrize("상태", ["020", "050"])
def test_AC_04_6_상신과_완료_일지에는_수정란이_없다(conn, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태)
    assert not {"JD-11", "JD-12", "JD-13"} & 화면("E0001").연다(f"/journals/{jid}").항목
