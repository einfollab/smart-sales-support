"""REQ-N01 목록과 상세, REQ-N02 등록, REQ-N03 삭제: 공지사항의 수용 기준

기준: docs/approved/공지사항-v1.md의 REQ-N01, REQ-N02, REQ-N03
계약: docs/contracts/notice.md
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import importlib
import sqlite3

import pytest

from app.repository.db import connect
from app.services import notice_service as service
from app.services.common import ReadError

NOW = "2027-01-15 09:00:00"


def 고장(*a, **k):
    raise sqlite3.OperationalError("테스트가 일부러 낸 오류")


def 공지를_만든다(conn, 번호, 작성자="E0010", 등록일시=NOW, 제목="제목", 내용="내용"):
    conn.execute("INSERT INTO TB_NOTICE (C_NOTICE_ID, S_TITLE, S_NOTICE, C_INST_EMP_NO, D_INST_DT) VALUES (?, ?, ?, ?, ?)",
                 (번호, 제목, 내용, 작성자, 등록일시))
    return 번호


def 저장된_공지(db_path):
    c = connect(db_path)
    try:
        return [dict(r) for r in c.execute("SELECT * FROM TB_NOTICE ORDER BY C_NOTICE_ID")]
    finally:
        c.close()


def test_AC_N01_1_최근에_등록한_공지부터_나온다(conn):
    a = 공지를_만든다(conn, "N000000001", 등록일시="2027-01-10 09:00:00")
    b = 공지를_만든다(conn, "N000000002", 등록일시="2027-01-12 09:00:00")
    rows = service.notices(conn, "E0001")
    assert [r["공지ID"] for r in rows] == [b, a]
    assert set(rows[0]) == {"공지ID", "제목", "작성자", "등록일시"} and rows[0]["작성자"] == "박팀장"


def test_AC_N01_2_공지가_없으면_빈_목록이다(conn):
    assert service.notices(conn, "E0001") == []


def test_AC_N01_3_조회에_실패하면_빈_목록이_아니라_오류로_알린다(conn, monkeypatch):
    monkeypatch.setattr(importlib.import_module("app.repository.notice_repo"), "list_all", 고장)
    with pytest.raises(ReadError) as e:
        service.notices(conn, "E0001")
    assert (e.value.code, e.value.message) == ("E-READ", "공지를 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오.")


def test_AC_N01_4_상세에는_내용이_나오고_없는_공지는_None이다(conn):
    공지를_만든다(conn, "N000000001", 내용="1월 20일에 점검합니다.")
    assert service.notice_detail(conn, "N000000001", "E0001")["S_NOTICE"] == "1월 20일에 점검합니다."
    assert service.notice_detail(conn, "N000000009", "E0001") is None


def test_AC_N02_1_팀장이_등록하면_사람과_시각이_저장된다(conn, db_path):
    r = service.create_notice(conn, "E0010", " 점검 안내 ", "1월 20일", now=NOW)
    assert r.ok and r.message == "공지를 등록했습니다." and r.notice_id == "N000000001"
    row, = 저장된_공지(db_path)
    assert (row["S_TITLE"], row["C_INST_EMP_NO"], row["D_INST_DT"]) == ("점검 안내", "E0010", NOW)


@pytest.mark.parametrize("요청자", ["E0001", "E0030"], ids=["사원", "본부장"])
def test_AC_N02_2_팀장이_아니면_등록할_수_없다(conn, db_path, 요청자):
    r = service.create_notice(conn, 요청자, "제목", "내용", now=NOW)
    assert (r.code, r.message) == ("E-AUTH", "팀장만 공지를 등록할 수 있습니다.")
    assert 저장된_공지(db_path) == []


@pytest.mark.parametrize("제목, 내용", [("", "내용"), ("  ", "내용"), ("제목", ""), ("제목", "  ")])
def test_AC_N02_3_제목이나_내용이_비어_있으면_거부된다(conn, db_path, 제목, 내용):
    r = service.create_notice(conn, "E0010", 제목, 내용, now=NOW)
    assert (r.code, r.message) == ("E-INPUT", "제목과 내용을 입력해 주십시오.")
    assert 저장된_공지(db_path) == []


@pytest.mark.parametrize("제목_수, 내용_수, 통과", [(100, 2000, True), (101, 10, False), (10, 2001, False)])
def test_AC_N02_4_제목_100자_내용_2000자_경계(conn, db_path, 제목_수, 내용_수, 통과):
    r = service.create_notice(conn, "E0010", "가" * 제목_수, "나" * 내용_수, now=NOW)
    assert r.ok is 통과 and len(저장된_공지(db_path)) == int(통과)
    assert 통과 or r.message == "제목은 100자, 내용은 2000자까지 입력할 수 있습니다."


def test_AC_N03_1_등록한_사람이_삭제한다(conn, db_path):
    공지를_만든다(conn, "N000000001")
    r = service.delete_notice(conn, "N000000001", "E0010")
    assert r.ok and r.message == "공지를 삭제했습니다." and 저장된_공지(db_path) == []


@pytest.mark.parametrize("요청자", ["E0001", "E0020"], ids=["사원", "다른_팀장"])
def test_AC_N03_2_다른_사람은_삭제할_수_없다(conn, db_path, 요청자):
    공지를_만든다(conn, "N000000001")
    r = service.delete_notice(conn, "N000000001", 요청자)
    assert (r.code, r.message) == ("E-AUTH", "등록한 사람만 공지를 삭제할 수 있습니다.")
    assert len(저장된_공지(db_path)) == 1


def test_AC_N03_3_없는_공지는_E_NOTFOUND(conn):
    r = service.delete_notice(conn, "N000000009", "E0010")
    assert (r.code, r.message) == ("E-NOTFOUND", "공지를 찾을 수 없습니다.")
