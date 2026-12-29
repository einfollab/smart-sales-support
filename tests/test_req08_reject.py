"""REQ-08 영업일지 반려: 수용 기준 AC-08-1~10

기준: docs/approved/결재-v2.md의 REQ-08 (사유는 필수, 1~500자. 반려 상태의 상세 맨 위에 가장 최근 사유 표시)
계약: docs/contracts/journal-sign.md (reject, journal_detail)
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import logging
import sqlite3

import pytest

from app.repository import journal_repo
from app.services import journal_service
from tests.helpers import 결재자, 다시_읽은_상태, 이력, 이력_사유, 일지를_만든다
from tests.web import 화면

NOW = "2026-09-28 10:00:00"
LATER = "2026-09-28 11:00:00"
REASON = "인상 근거 자료를 첨부해 주십시오."


def test_AC_08_1_결재자가_사유와_함께_반려하면_반려로_저장되고_사유가_이력에_남는다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", REASON, now=NOW)

    assert r.ok and r.code is None and r.status == "040" and r.message == "반려했습니다."
    assert 다시_읽은_상태(db_path, jid) == "040"
    assert 이력(db_path, jid) == [("020", "040", "E0010")]
    assert 이력_사유(db_path, jid) == [REASON]


@pytest.mark.parametrize("사유", [None, "", "   "], ids=["없음", "빈칸", "공백만"])
def test_AC_08_2_사유가_없으면_반려하지_않고_상태와_이력이_그대로다(conn, db_path, 사유):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", 사유, now=NOW)

    assert not r.ok and r.code == "E-INPUT" and r.message == "반려 사유를 입력해 주십시오."
    assert r.status is None
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []


def test_보조_사유가_비어_있으면_DB를_읽기_전에_알린다_없는_일지여도(conn):
    """검사 순서 ① 사유 → ② 있나. 없는 일지에 빈 사유면 E-NOTFOUND 가 아니라 E-INPUT."""
    r = journal_service.reject(conn, "X000000000", "E0010", "  ", now=NOW)
    assert r.code == "E-INPUT" and r.message == "반려 사유를 입력해 주십시오."


@pytest.mark.parametrize("사유, 통과, 저장", [
    ("가", True, "가"), ("가" * 500, True, "가" * 500), ("가" * 501, False, None),
    ("  " + "가" * 500 + "  ", True, "가" * 500),
], ids=["1자", "500자", "501자", "앞뒤공백_빼면_500자"])
def test_AC_08_3_사유는_1자부터_500자까지(conn, db_path, 사유, 통과, 저장):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", 사유, now=NOW)

    if 통과:
        assert r.ok
        assert 이력_사유(db_path, jid) == [저장]
    else:
        assert not r.ok and r.code == "E-INPUT" and r.message == "반려 사유는 500자까지 입력할 수 있습니다."
        assert 다시_읽은_상태(db_path, jid) == "020"
        assert 이력(db_path, jid) == []


@pytest.mark.parametrize("상태", ["010", "030", "040", "050"])
def test_AC_08_4_상신이_아닌_일지는_반려할_수_없다(conn, db_path, 상태):
    jid = 일지를_만든다(conn, "E0001", 상태, 결재자="E0010")

    r = journal_service.reject(conn, jid, "E0010", REASON, now=NOW)

    assert not r.ok and r.code == "E-STATE" and r.message == "상신 상태의 일지만 반려할 수 있습니다."
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 이력(db_path, jid) == []


@pytest.mark.parametrize("요청자", ["E0020", "E0002", "E0001"], ids=["다른팀_최팀장", "이영업", "작성자_김영업"])
def test_AC_08_5_그_일지의_결재자가_아니면_반려할_수_없다(conn, db_path, 요청자):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    r = journal_service.reject(conn, jid, 요청자, REASON, now=NOW)

    assert not r.ok and r.code == "E-AUTH" and r.message == "이 일지의 결재자만 반려할 수 있습니다."
    assert "비밀" not in r.message
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []


def test_AC_08_6_이력_저장이_실패하면_E_SAVE이고_원래_상태다_사유는_로그에_없다(conn, db_path, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")

    def 실패하는_이력_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_sign_hist", 실패하는_이력_저장)
    r = journal_service.reject(conn, jid, "E0010", REASON, now=NOW)

    assert not r.ok and r.code == "E-SAVE"
    assert not conn.in_transaction
    assert 다시_읽은_상태(db_path, jid) == "020"
    assert 이력(db_path, jid) == []
    assert jid in caplog.text and REASON not in caplog.text        # 사유(사용자 글)는 로그에 남기지 않는다


def test_AC_08_7_반려된_일지는_작성자가_다시_상신할_수_있고_결재자가_다시_정해진다(conn, db_path):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert journal_service.reject(conn, jid, "E0010", REASON, now=NOW).ok

    r = journal_service.submit(conn, jid, "E0001", now=LATER)

    assert r.ok and r.status == "020"
    assert 결재자(db_path, jid) == "E0010"
    assert 이력(db_path, jid) == [("020", "040", "E0010"), ("040", "020", "E0001")]


# ── 화면: 반려 상태 상세 맨 위의 반려 사유 (v2) ─────────────
NO_REASON = "기록된 반려 사유가 없습니다."


def _detail(사번, journal_id):
    return 화면(사번).연다(f"/journals/{journal_id}")


@pytest.mark.parametrize("보는_사람", ["E0001", "E0010"], ids=["작성자", "결재자"])
def test_AC_08_8_반려_상세_맨_위에_가장_최근_반려_사유가_글자_그대로_보인다(conn, 보는_사람):
    사유 = "**다시** [자료](http://example.com) <b>첨부</b>"
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert journal_service.reject(conn, jid, "E0010", 사유, now=NOW).ok

    w = _detail(보는_사람, jid)

    assert w.글[0] == ("반려 사유", 사유)                              # 첫 글 칸 = 반려 사유, 글자 그대로
    assert w.html.index("반려 사유") < w.html.index('class="info"')  # 요약보다 위
    assert "<b>첨부" not in w.html


def test_AC_08_9_여러_번_반려되면_맨_위에는_마지막_사유만_다시_상신하면_맨_위에_없다(conn):
    jid = 일지를_만든다(conn, "E0001", "020", 결재자="E0010")
    assert journal_service.reject(conn, jid, "E0010", "첫 번째", now="2026-09-28 10:00:00").ok
    assert journal_service.submit(conn, jid, "E0001", now="2026-09-28 11:00:00").ok
    assert journal_service.reject(conn, jid, "E0010", "두 번째", now="2026-09-28 12:00:00").ok

    w = _detail("E0001", jid)
    assert w.글[0] == ("반려 사유", "두 번째")
    assert "첫 번째" not in [글 for _, 글 in w.글]                    # 지난 사유는 맨 위에 없고
    assert {"첫 번째", "두 번째"} <= {r["사유"] for r in w.표("JD-10")}   # 처리 이력 표에는 둘 다

    assert journal_service.submit(conn, jid, "E0001", now="2026-09-28 13:00:00").ok
    assert "반려 사유" not in [이름 for 이름, _ in _detail("E0001", jid).글]     # 상신(020)이면 맨 위 표시 없음


def test_AC_08_10_사유_없이_반려된_옛_일지도_상세가_열리고_안내가_보이며_이력은_그대로다(conn, db_path):
    """v1 때 사유 없이 반려된 이력 (v2에서도 이전 이력은 바꾸지 않는다). 테스트 안에서 기존 이력을 직접 만든다."""
    jid = 일지를_만든다(conn, "E0001", "040", 결재자=None)
    conn.execute("INSERT INTO TB_SIGN_HIST (C_SIGN_HIST_ID, C_BUSI_REPT_ID, C_BEFORE_STAT_CD, C_AFTER_STAT_CD,"
                 " C_ACT_EMP_NO, S_REASON, D_ACT_DT) VALUES ('HT00000001', ?, '020', '040', 'E0010', NULL,"
                 " '2026-09-20 10:00:00')", (jid,))
    conn.commit()

    w = _detail("E0001", jid)

    assert w.status == 200 and w.오류 == []
    assert w.글[0] == ("반려 사유", NO_REASON) and w.글[1][0] == "제목"
    assert 이력_사유(db_path, jid) == [None]                          # 이력을 채우지 않았다
