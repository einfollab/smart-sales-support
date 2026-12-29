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


def journal_detail(conn, journal_id, actor_emp_no) -> dict | None:
    """작성자 본인과 그 일지의 결재자에게만 반환한다 (REQ-01). 없거나 둘 다 아니면 None.
    조회 실패는 ReadError. 결재자가 아닌 팀장은 같은 부서라도 볼 수 없다.
    """
    try:
        row = journal_repo.find(conn, journal_id)
        if row is None or actor_emp_no not in (row["C_INST_EMP_NO"], row["C_SIGNER_EMP_NO"]):
            return None
        names = journal_repo.status_names(conn)
    except sqlite3.Error:
        log.exception("영업일지 상세 조회 실패 (일지=%s)", journal_id)
        raise ReadError("E-READ", DETAIL_READ_MSG) from None
    detail = dict(row)
    detail["상태명"] = names.get(row["C_SIGN_STAT_CD"], row["C_SIGN_STAT_CD"])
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


def submit(conn, journal_id, actor_emp_no, now=None) -> SignResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_submit(detail, actor_emp_no) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def withdraw(conn, journal_id, actor_emp_no, now=None) -> SignResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_withdraw(detail, actor_emp_no) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def approve(conn, journal_id, actor_emp_no, now=None) -> SignResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_approve(detail, actor_emp_no) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def reject(conn, journal_id, actor_emp_no, reason=None, now=None) -> SignResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_reject(detail, actor_emp_no) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def sign_inbox(conn, actor_emp_no) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")
