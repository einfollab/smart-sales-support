"""영업일지 서비스. 계약: docs/contracts/journal-sign.md

업무 규칙과 권한 검사는 여기에 둔다. 화면(app/ui)은 이 함수들만 호출한다.
DB 오류는 여기에서 계약에 정한 결과(E-SAVE, E-READ)로 바꾼다. 오류 원문을 화면에 전달하지 않는다.
"""
import logging
import sqlite3
from dataclasses import dataclass

from app.repository import emp_repo
from app.repository import journal_repo  # 모듈 전체를 가져온다 (테스트에서 오류를 발생시킬 수 있게)
from app.repository.db import transaction
from app.services import common
from app.services import sign_rules
from app.services import permission
from app.services.common import SAVE_FAIL, ReadError

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class SaveResult:
    ok: bool
    code: str | None
    message: str
    journal_id: str | None = None


@dataclass(frozen=True)
class SignResult:
    ok: bool
    code: str | None
    message: str
    status: str | None = None


# ── REQ-03 작성 ────────────────────────────────────────
TITLE_MAX, CONTENT_MAX = 200, 4000
CREATE_MSG = {
    "OK": "영업일지를 저장했습니다.",
    "NO_CONTENT": "내용을 입력해 주십시오.",
    "TOO_LONG": "제목은 200자, 내용은 4000자까지 입력할 수 있습니다.",
    "NO_CUSTOMER": "고객사를 선택해 주십시오.",
    "E-AUTH": "로그인 정보를 확인할 수 없습니다.",
}


def create(conn, actor_emp_no, cust_id, title, content, now=None) -> SaveResult:
    title = (title or "").strip()
    content = (content or "").strip()
    if not content:
        return SaveResult(False, "E-INPUT", CREATE_MSG["NO_CONTENT"])
    if len(title) > TITLE_MAX or len(content) > CONTENT_MAX:
        return SaveResult(False, "E-INPUT", CREATE_MSG["TOO_LONG"])
    now = now or common.now()
    try:
        customer = journal_repo.find_customer(conn, cust_id)
        if customer is None or customer["C_ACTIVE_YN"] != "Y":
            return SaveResult(False, "E-INPUT", CREATE_MSG["NO_CUSTOMER"])
        writer = emp_repo.find(conn, actor_emp_no)
        if writer is None or writer["C_ACTIVE_YN"] != "Y":
            return SaveResult(False, "E-AUTH", CREATE_MSG["E-AUTH"])
        with transaction(conn):
            journal_id = journal_repo.next_journal_id(conn)
            journal_repo.insert_journal(conn, journal_id, actor_emp_no, writer["C_DEPT_NO"],  # 작성할 때의 부서를 저장한다
                                        cust_id, title or None, content, now)
    except sqlite3.Error:
        log.exception("영업일지 저장 실패 (작성자=%s)", actor_emp_no)   # 제목·내용은 로그에 남기지 않는다
        return SaveResult(False, "E-SAVE", SAVE_FAIL)
    return SaveResult(True, None, CREATE_MSG["OK"], journal_id)


def active_customers(conn) -> list[dict]:
    try:
        rows = journal_repo.list_active_customers(conn)
    except sqlite3.Error:
        log.exception("고객사 선택 목록 조회 실패")
        raise ReadError("E-READ", "고객사 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오.") from None
    return [{"고객사ID": r["C_CUST_ID"], "고객사명": r["S_CUST_NM"]} for r in rows]


# ── REQ-01 목록·상세 ───────────────────────────────────
READ_MSG = "목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."
DETAIL_READ_MSG = "일지를 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."


def my_journals(conn, actor_emp_no) -> list[dict]:
    """작성자 본인의 일지만 최근 작성한 순서로 반환한다. 조회 실패는 빈 목록이 아니라 ReadError."""
    try:
        rows = journal_repo.list_by_writer(conn, actor_emp_no)
        names = journal_repo.status_names(conn)
    except sqlite3.Error:
        log.exception("영업일지 목록 조회 실패 (사원=%s)", actor_emp_no)
        raise ReadError("E-READ", READ_MSG) from None
    return [
        {"일지ID": r["C_BUSI_REPT_ID"], "제목": r["S_TITLE"] or "(제목 없음)", "고객사": r["S_CUST_NM"],
         "상태": names.get(r["C_SIGN_STAT_CD"], r["C_SIGN_STAT_CD"]), "작성일시": r["D_INST_DT"]}
        for r in rows
    ]


WRITING = "010"                                          # 신규. 아직 쓰는 중인 일지


def _team_nos(conn, emp_no) -> list[str]:
    """본부장이면 소속 팀의 부서 번호. 팀장의 부서에는 하위 부서가 없어 빈 목록이다."""
    emp = emp_repo.find(conn, emp_no)
    return emp_repo.list_team_nos(conn, emp["C_DEPT_NO"]) if permission.is_leader(emp) else []


def team_journals(conn, actor_emp_no) -> list[dict] | None:
    """본부장이 보는 소속 팀의 일지. 신규 상태는 빼고 최근 작성한 순서로 반환한다 (REQ-01 v2). 본부장이 아니면 None."""
    try:
        if not _team_nos(conn, actor_emp_no):
            return None
        rows = journal_repo.list_by_up_dept(conn, emp_repo.find(conn, actor_emp_no)["C_DEPT_NO"])
        names = journal_repo.status_names(conn)
    except sqlite3.Error:
        log.exception("소속 팀 영업일지 목록 조회 실패 (사원=%s)", actor_emp_no)
        raise ReadError("E-READ", READ_MSG) from None
    return [
        {"일지ID": r["C_BUSI_REPT_ID"], "제목": r["S_TITLE"] or "(제목 없음)", "작성자": r["S_EMP_NM"],
         "고객사": r["S_CUST_NM"], "상태": names.get(r["C_SIGN_STAT_CD"], r["C_SIGN_STAT_CD"]),
         "작성일시": r["D_INST_DT"]}
        for r in rows
    ]


def _can_read(conn, row, emp_no) -> bool:
    """작성자, 그 일지의 결재자, 일지를 쓴 팀이 속한 본부의 본부장. 본부장에게 신규 상태는 보여 주지 않는다."""
    if emp_no in (row["C_INST_EMP_NO"], row["C_SIGNER_EMP_NO"]):
        return True
    return row["C_SIGN_STAT_CD"] != WRITING and row["C_DEPT_NO"] in _team_nos(conn, emp_no)


def journal_detail(conn, journal_id, actor_emp_no) -> dict | None:
    """볼 수 있는 사람에게만 반환한다 (REQ-01 v2, _can_read). 없거나 볼 수 없으면 None.
    조회 실패는 ReadError. 결재자가 아닌 팀장은 같은 부서라도 볼 수 없다.
    """
    try:
        row = journal_repo.find(conn, journal_id)
        if row is None or not _can_read(conn, row, actor_emp_no):
            return None
        names = journal_repo.status_names(conn)
        history = journal_repo.list_sign_hist(conn, journal_id)
    except sqlite3.Error:
        log.exception("영업일지 상세 조회 실패 (일지=%s)", journal_id)
        raise ReadError("E-READ", DETAIL_READ_MSG) from None
    detail = dict(row)
    detail["상태명"] = names.get(row["C_SIGN_STAT_CD"], row["C_SIGN_STAT_CD"])
    detail["이력"] = [
        {"처리": f"{names.get(h['C_BEFORE_STAT_CD'])} → {names.get(h['C_AFTER_STAT_CD'])}",
         "처리자": h["S_EMP_NM"], "사유": h["S_REASON"] or "", "시각": h["D_ACT_DT"]}
        for h in history
    ]
    # REQ-08 v2: 반려 상태이면 상세 맨 위에 가장 최근 반려 사유를 표시한다
    rejects = [h["S_REASON"] for h in history if h["C_AFTER_STAT_CD"] == REJECTED]
    detail["반려상태"] = row["C_SIGN_STAT_CD"] == REJECTED
    detail["최근반려사유"] = rejects[-1] if rejects else None
    return detail


# ── REQ-04 수정, REQ-12 삭제 ───────────────────────────
EDITABLE = {"010", "030", "040"}                         # 수정할 수 있는 상태: 신규, 회수, 반려
DELETABLE = "010"                                        # 삭제할 수 있는 상태: 신규
NOT_FOUND = "일지를 찾을 수 없습니다."
EDIT_MSG = {
    "OK": "영업일지를 수정했습니다.",
    "E-AUTH": "본인이 작성한 일지만 수정할 수 있습니다.",
    "E-STATE": "신규·회수·반려 상태의 일지만 수정할 수 있습니다.",
}
DELETE_MSG = {
    "OK": "영업일지를 삭제했습니다.",
    "E-AUTH": "본인이 작성한 일지만 삭제할 수 있습니다.",
    "E-STATE": "신규 상태의 일지만 삭제할 수 있습니다.",
}


class _StateChanged(Exception):
    """읽은 뒤에 다른 처리로 상태가 바뀌었다."""


def edit(conn, journal_id, actor_emp_no, title, content, now=None) -> SaveResult:
    title, content = (title or "").strip(), (content or "").strip()      # 입력 규칙은 작성과 같다
    if not content:
        return SaveResult(False, "E-INPUT", CREATE_MSG["NO_CONTENT"])
    if len(title) > TITLE_MAX or len(content) > CONTENT_MAX:
        return SaveResult(False, "E-INPUT", CREATE_MSG["TOO_LONG"])
    try:
        journal = journal_repo.find(conn, journal_id)
        if journal is None:
            return SaveResult(False, "E-NOTFOUND", NOT_FOUND)
        if journal["C_INST_EMP_NO"] != actor_emp_no:
            return SaveResult(False, "E-AUTH", EDIT_MSG["E-AUTH"])
        before = journal["C_SIGN_STAT_CD"]
        if before not in EDITABLE:
            return SaveResult(False, "E-STATE", EDIT_MSG["E-STATE"])
        with transaction(conn):
            if journal_repo.update_text(conn, journal_id, before, title or None, content, now or common.now()) != 1:
                raise _StateChanged
    except _StateChanged:
        return SaveResult(False, "E-STATE", EDIT_MSG["E-STATE"])
    except sqlite3.Error:
        log.exception("영업일지 수정 실패 (일지=%s, 사원=%s)", journal_id, actor_emp_no)   # 제목·내용은 남기지 않는다
        return SaveResult(False, "E-SAVE", SAVE_FAIL)
    return SaveResult(True, None, EDIT_MSG["OK"], journal_id)


def delete(conn, journal_id, actor_emp_no) -> SaveResult:
    try:
        journal = journal_repo.find(conn, journal_id)
        if journal is None:
            return SaveResult(False, "E-NOTFOUND", NOT_FOUND)
        if journal["C_INST_EMP_NO"] != actor_emp_no:
            return SaveResult(False, "E-AUTH", DELETE_MSG["E-AUTH"])
        if journal["C_SIGN_STAT_CD"] != DELETABLE:
            return SaveResult(False, "E-STATE", DELETE_MSG["E-STATE"])
        with transaction(conn):
            if journal_repo.delete(conn, journal_id, DELETABLE) != 1:
                raise _StateChanged
    except _StateChanged:
        return SaveResult(False, "E-STATE", DELETE_MSG["E-STATE"])
    except sqlite3.Error:
        log.exception("영업일지 삭제 실패 (일지=%s, 사원=%s)", journal_id, actor_emp_no)
        return SaveResult(False, "E-SAVE", SAVE_FAIL)
    return SaveResult(True, None, DELETE_MSG["OK"], journal_id)


def can_edit(detail, actor_emp_no) -> bool:
    """화면에 버튼을 표시할지 정할 때만 사용한다. 실제 검사는 edit()이 다시 한다."""
    return detail["C_INST_EMP_NO"] == actor_emp_no and detail["C_SIGN_STAT_CD"] in EDITABLE


def can_delete(detail, actor_emp_no) -> bool:
    return detail["C_INST_EMP_NO"] == actor_emp_no and detail["C_SIGN_STAT_CD"] == DELETABLE


# ── 결재 상태 바꾸기 (REQ-05 상신 · REQ-06 회수 · REQ-07 결재 · REQ-08 반려) ──
# 규칙(어느 상태에서 누가 무엇을 → 다음 상태)은 sign_rules 한 곳에 있다 (docs/common/결재상태.md ST-10.3).
def _change_status(conn, journal_id, actor_emp_no, action: str, now=None, reason=None,
                   with_signer: bool = False) -> SignResult:
    """① 있나 ② 행위자인가 ③ 전이표에 칸이 있나 ④ (상신) 결재자 정하기
    ⑤ 상태 변경(+결재자) + 이력 1건을 한 트랜잭션으로. 읽은 상태일 때만 바꾼다(조건부 UPDATE)."""
    msg = sign_rules.MESSAGES[action]
    now = now or common.now()
    try:
        journal = journal_repo.find(conn, journal_id)
        if journal is None:
            return SignResult(False, "E-NOTFOUND", NOT_FOUND)
        if not sign_rules.is_actor(journal, action, actor_emp_no):
            return SignResult(False, "E-AUTH", msg["E-AUTH"])
        before = journal["C_SIGN_STAT_CD"]
        after = sign_rules.next_status(before, action)
        if after is None:                                # 전이표의 × 칸
            return SignResult(False, "E-STATE", msg["E-STATE"])
        signer = None
        if with_signer:                                  # 상신: 결재자를 정해 함께 저장 (CHK-03)
            leaders = [e["C_EMP_NO"] for e in emp_repo.list_dept(conn, journal["C_DEPT_NO"])
                       if permission.is_leader(e)]
            signer, problem = sign_rules.pick_signer(journal, leaders)
            if problem:
                return SignResult(False, "E-STATE", problem)
        with transaction(conn):                          # 함께 성공, 함께 실패
            if journal_repo.update_status(conn, journal_id, before, after, now, signer) != 1:
                raise _StateChanged                      # 읽은 뒤에 다른 처리로 상태가 바뀜
            journal_repo.insert_sign_hist(conn, journal_id, before, after, actor_emp_no, reason, now)
    except _StateChanged:
        return SignResult(False, "E-STATE", msg["E-STATE"])
    except sqlite3.Error:
        # 사유(사용자 글)는 로그에 남기지 않는다
        log.exception("결재 상태 변경 실패 (일지=%s, 행동=%s, 사원=%s)", journal_id, action, actor_emp_no)
        return SignResult(False, "E-SAVE", SAVE_FAIL)
    return SignResult(True, None, msg["OK"], after)


# ── REQ-05 상신 (결재자도 함께 저장) ──────────────────────
def submit(conn, journal_id, actor_emp_no, now=None) -> SignResult:
    return _change_status(conn, journal_id, actor_emp_no, "submit", now, with_signer=True)


def can_submit(detail, actor_emp_no) -> bool:
    """화면에 버튼을 표시할지 정할 때만 사용한다. 실제 검사는 submit()이 다시 한다."""
    return sign_rules.can(detail, "submit", actor_emp_no)


# ── REQ-06 회수 ────────────────────────────────────────
def withdraw(conn, journal_id, actor_emp_no, now=None) -> SignResult:
    return _change_status(conn, journal_id, actor_emp_no, "withdraw", now)


def can_withdraw(detail, actor_emp_no) -> bool:
    return sign_rules.can(detail, "withdraw", actor_emp_no)


# ── REQ-07 결재 ────────────────────────────────────────
def approve(conn, journal_id, actor_emp_no, now=None) -> SignResult:
    return _change_status(conn, journal_id, actor_emp_no, "approve", now)


def can_approve(detail, actor_emp_no) -> bool:
    return sign_rules.can(detail, "approve", actor_emp_no)


# ── REQ-08 반려 ────────────────────────────────────────
REJECTED = "040"
REASON_MAX = 500                                         # 앞뒤 공백을 빼고 1~500자 (REQ-08 v2)
REASON_EMPTY = "반려 사유를 입력해 주십시오."
REASON_TOO_LONG = "반려 사유는 500자까지 입력할 수 있습니다."


def reject(conn, journal_id, actor_emp_no, reason=None, now=None) -> SignResult:
    reason = (reason or "").strip()                      # 앞뒤 공백을 빼고 센다
    if not reason:                                       # REQ-08 v2
        return SignResult(False, "E-INPUT", REASON_EMPTY)
    if len(reason) > REASON_MAX:
        return SignResult(False, "E-INPUT", REASON_TOO_LONG)
    return _change_status(conn, journal_id, actor_emp_no, "reject", now, reason=reason or None)


def can_reject(detail, actor_emp_no) -> bool:
    return sign_rules.can(detail, "reject", actor_emp_no)


# ── REQ-07 결재 대기 목록 ──────────────────────────────
INBOX_READ_MSG = "결재 대기 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오."


def sign_inbox(conn, actor_emp_no) -> list[dict]:
    """내가 결재자인 상신(020) 일지, 상신한 때가 오래된 것부터 (REQ-07). 조회 실패는 ReadError."""
    try:
        rows = journal_repo.list_waiting_for_signer(conn, actor_emp_no)
    except sqlite3.Error:
        log.exception("결재 대기 목록 조회 실패 (사원=%s)", actor_emp_no)
        raise ReadError("E-READ", INBOX_READ_MSG) from None
    return [
        {"일지ID": r["C_BUSI_REPT_ID"], "제목": r["S_TITLE"] or "(제목 없음)", "작성자": r["S_EMP_NM"],
         "고객사": r["S_CUST_NM"], "상신일시": r["D_SUBMIT_DT"]}
        for r in rows
    ]
