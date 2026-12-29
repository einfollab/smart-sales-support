"""ST-10 영업일지 결재 전이표 테스트: 표 한 칸 = 테스트 한 줄

기준: docs/common/결재상태.md ST-10.3 전이표, ST-10.4 붙는 일·동시 행동 규칙, ST-10.5 문구
      (REQ-05 상신, REQ-06 회수, REQ-07 결재, REQ-08 반려가 함께 쓰는 규칙)
테스트 데이터: tests/acceptance/st10_transitions.csv (상신·회수·결재·반려 4가지 × 상태 5가지 = 20줄).
            수정과 삭제는 test_req04_edit.py, test_req12_delete.py 에서 확인한다
이 파일과 CSV는 사람이 확정한다. 구현을 통과시키려고 수정하지 않는다. 바꿀 때는 [TEST] 커밋으로.
"""
import csv
import sqlite3
import threading
from pathlib import Path

import pytest

from app.repository import journal_repo
from app.repository.db import connect
from app.services import journal_service
from tests.helpers import 결재자, 다시_읽은_상태, 이력, 일지를_만든다

NOW = "2026-09-28 10:00:00"
CSV = Path(__file__).resolve().parent / "acceptance" / "st10_transitions.csv"
with CSV.open(encoding="utf-8", newline="") as f:
    칸들 = list(csv.DictReader(f))

작성자, 결재자_사번 = "E0001", "E0010"         # 김영업(영업1팀), 박팀장(영업1팀 팀장)
행위자 = {"작성자": 작성자, "결재자": 결재자_사번}
행동_영문 = {"상신": "submit", "회수": "withdraw", "결재": "approve", "반려": "reject"}
STATE_MSG = {                                    # ST-10.5
    "상신": "신규·회수·반려 상태의 일지만 상신할 수 있습니다.",
    "회수": "상신 상태의 일지만 회수할 수 있습니다.",
    "결재": "상신 상태의 일지만 결재할 수 있습니다.",
    "반려": "상신 상태의 일지만 반려할 수 있습니다.",
}
AUTH_MSG = {
    "상신": "본인이 작성한 일지만 상신할 수 있습니다.",
    "회수": "본인이 작성한 일지만 회수할 수 있습니다.",
    "결재": "이 일지의 결재자만 결재할 수 있습니다.",
    "반려": "이 일지의 결재자만 반려할 수 있습니다.",
}


def 행동을_한다(행동, conn, journal_id, emp_no):
    if 행동 == "반려":                              # REQ-08 v2: 반려 사유는 필수다
        return journal_service.reject(conn, journal_id, emp_no, "보완이 필요합니다", now=NOW)
    return getattr(journal_service, 행동_영문[행동])(conn, journal_id, emp_no, now=NOW)


def _id(칸):
    return f'{칸["지금상태"]}_{행동_영문[칸["행동"]]}_{"ok" if 칸["기대결과"] == "성공" else 칸["기대결과"]}_{칸["다음상태"]}'


def test_CSV는_네_행동_다섯_상태_20칸을_빠짐없이_한_번씩_갖는다():
    assert len(칸들) == 20
    assert {(c["지금상태"], c["행동"]) for c in 칸들} == {
        (s, a) for s in ["010", "020", "030", "040", "050"] for a in 행동_영문}


# ── 표의 모든 칸 ──────────────────────────────────────
@pytest.mark.parametrize("칸", 칸들, ids=[_id(c) for c in 칸들])
def test_ST_10_전이표의_모든_칸(conn, db_path, 칸):
    # ① 조건: 그 상태의 일지. 결재자 칸은 박팀장으로 채워 행위자 조건을 맞춘다 → 여기서는 '상태'만 본다
    jid = 일지를_만든다(conn, 작성자, 칸["지금상태"], 결재자=결재자_사번)

    # ② 입력
    r = 행동을_한다(칸["행동"], conn, jid, 행위자[칸["행위자"]])

    # ③ 결과와 ④ 새 연결로 다시 읽기
    if 칸["기대결과"] == "성공":
        assert r.ok and r.code is None and r.status == 칸["다음상태"]
        assert 다시_읽은_상태(db_path, jid) == 칸["다음상태"]
        assert 이력(db_path, jid) == [(칸["지금상태"], 칸["다음상태"], 행위자[칸["행위자"]])]   # 새 이력 1건
    else:
        assert not r.ok and r.code == 칸["기대결과"] and r.status is None
        assert r.message == STATE_MSG[칸["행동"]]
        assert 다시_읽은_상태(db_path, jid) == 칸["지금상태"]                                 # 그대로
        assert 이력(db_path, jid) == []                                                     # 이력 0건


# ── 행위자 ────────────────────────────────────────────
@pytest.mark.parametrize("행동, 상태, 요청자", [
    ("상신", "010", "E0002"), ("상신", "010", "E0010"),
    ("회수", "020", "E0002"), ("회수", "020", "E0010"),
    ("결재", "020", "E0002"), ("결재", "020", "E0020"), ("결재", "020", "E0011"), ("결재", "020", "E0001"),
    ("반려", "020", "E0002"), ("반려", "020", "E0020"), ("반려", "020", "E0011"), ("반려", "020", "E0001"),
], ids=["submit_other_emp", "submit_signer", "withdraw_other_emp", "withdraw_signer",
        "approve_other_emp", "approve_other_team_leader", "approve_same_team_other_leader", "approve_writer",
        "reject_other_emp", "reject_other_team_leader", "reject_same_team_other_leader", "reject_writer"])
def test_ST_10_행위자가_아니면_E_AUTH이고_일지_내용을_반환하지_않는다(conn, db_path, 행동, 상태, 요청자):
    """E0011 = 같은 영업1팀의 팀장이지만 이 일지의 결재자가 아닌 사람 ('같은 부서 팀장이면 누구나'가 아니다)."""
    conn.execute("INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN)"
                 " VALUES ('E0011', '정팀장', 'D0001', 'Y', 'Y')")
    jid = 일지를_만든다(conn, 작성자, 상태, 결재자=결재자_사번)

    r = 행동을_한다(행동, conn, jid, 요청자)

    assert not r.ok and r.code == "E-AUTH" and r.message == AUTH_MSG[행동]
    assert "비밀" not in r.message and r.status is None
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 이력(db_path, jid) == []


@pytest.mark.parametrize("행동", list(행동_영문), ids=list(행동_영문.values()))
def test_ST_10_없는_일지는_E_NOTFOUND(conn, 행동):
    r = 행동을_한다(행동, conn, "X000000000", 결재자_사번)
    assert not r.ok and r.code == "E-NOTFOUND" and r.message == "일지를 찾을 수 없습니다."


def test_ST_10_권한과_상태가_모두_틀리면_E_AUTH를_먼저_알린다(conn, db_path):
    """판정 순서: 행위자 → 상태. 결재자가 아닌 사람에게 남의 일지 상태를 알려 주지 않는다."""
    jid = 일지를_만든다(conn, 작성자, "050", 결재자=결재자_사번)
    r = journal_service.approve(conn, jid, "E0020", now=NOW)
    assert r.code == "E-AUTH"


# ── 모든 전이에 붙는 일: 한 트랜잭션 ─────────────────
@pytest.mark.parametrize("행동, 상태", [("상신", "010"), ("회수", "020"), ("결재", "020"), ("반려", "020")],
                         ids=["submit", "withdraw", "approve", "reject"])
def test_ST_10_이력_저장이_실패하면_상태_결재자_이력_모두_원래대로_E_SAVE(conn, db_path, monkeypatch, 행동, 상태):
    처음_결재자 = None if 행동 == "상신" else 결재자_사번
    jid = 일지를_만든다(conn, 작성자, 상태, 결재자=처음_결재자)

    def 실패하는_이력_저장(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error (테스트가 일부러 낸 오류)")

    monkeypatch.setattr(journal_repo, "insert_sign_hist", 실패하는_이력_저장)
    r = 행동을_한다(행동, conn, jid, 작성자 if 행동 in ("상신", "회수") else 결재자_사번)

    assert not r.ok and r.code == "E-SAVE"
    assert r.message == "저장하지 못했습니다. 잠시 후 다시 시도해 주십시오."
    assert not conn.in_transaction
    assert 다시_읽은_상태(db_path, jid) == 상태
    assert 결재자(db_path, jid) == 처음_결재자          # 상신이 저장하려던 결재자도 취소됐다
    assert 이력(db_path, jid) == []


# ── 동시 행동 규칙 (ST-10.4) ──────────────────────────
@pytest.mark.parametrize("먼저, 나중", [("회수", "결재"), ("결재", "회수"), ("결재", "반려")],
                         ids=["withdraw_then_approve", "approve_then_withdraw", "approve_then_reject"])
def test_ST_10_순서대로_읽은_뒤_다른_처리가_먼저_끝나면_나중_것은_E_STATE(conn, db_path, monkeypatch, 먼저, 나중):
    """'나중' 처리가 일지를 읽은 직후, 다른 연결에서 '먼저' 처리가 끝난다. 그다음 '나중'이 저장하러 간다."""
    jid = 일지를_만든다(conn, 작성자, "020", 결재자=결재자_사번)
    원래_find = journal_repo.find
    먼저_결과 = {}

    def 읽은_직후_다른_처리가_끝난다(c, journal_id):
        row = 원래_find(c, journal_id)                     # '나중' 처리가 020 을 읽었다
        monkeypatch.setattr(journal_repo, "find", 원래_find)
        other = connect(db_path)                           # 다른 사람의 요청 = 다른 연결
        try:
            먼저_결과["r"] = 행동을_한다(먼저, other, journal_id, 행위자["작성자" if 먼저 == "회수" else "결재자"])
        finally:
            other.close()
        return row

    monkeypatch.setattr(journal_repo, "find", 읽은_직후_다른_처리가_끝난다)
    r = 행동을_한다(나중, conn, jid, 행위자["작성자" if 나중 == "회수" else "결재자"])

    assert 먼저_결과["r"].ok
    assert not r.ok and r.code == "E-STATE"
    assert 다시_읽은_상태(db_path, jid) == 먼저_결과["r"].status
    assert len(이력(db_path, jid)) == 1                     # 먼저 끝난 처리의 이력만


@pytest.mark.parametrize("가, 나", [("회수", "결재"), ("결재", "반려"), ("결재", "결재")],
                         ids=["withdraw_vs_approve", "approve_vs_reject", "approve_twice"])
def test_ST_10_정말_동시에_보내도_하나만_반영된다(db_path, conn, monkeypatch, 가, 나):
    """스레드 둘, 연결 둘. 두 요청이 모두 020 을 읽은 뒤에야 저장하러 가도록 읽기 뒤에서 서로 기다리게 한다
    → 같은 이전 상태(020)를 근거로 두 처리가 부딪히는 상황을 반드시 만든다."""
    jid = 일지를_만든다(conn, 작성자, "020", 결재자=결재자_사번)
    원래_find = journal_repo.find
    둘_다_읽었다 = threading.Barrier(2, timeout=5)

    def 읽고_기다린다(c, journal_id):
        row = 원래_find(c, journal_id)
        둘_다_읽었다.wait()
        return row

    monkeypatch.setattr(journal_repo, "find", 읽고_기다린다)
    결과 = {}

    def 요청(이름, 행동):
        c = connect(db_path)
        try:
            결과[이름] = 행동을_한다(행동, c, jid, 행위자["작성자" if 행동 == "회수" else "결재자"])
        finally:
            c.close()

    스레드 = [threading.Thread(target=요청, args=("가", 가)), threading.Thread(target=요청, args=("나", 나))]
    for t in 스레드:
        t.start()
    for t in 스레드:
        t.join(timeout=15)

    성공 = [r for r in 결과.values() if r.ok]
    실패 = [r for r in 결과.values() if not r.ok]
    assert len(성공) == 1 and len(실패) == 1
    assert 실패[0].code == "E-STATE"
    assert 다시_읽은_상태(db_path, jid) == 성공[0].status
    assert len(이력(db_path, jid)) == 1
