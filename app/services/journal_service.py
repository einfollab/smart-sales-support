"""영업일지 서비스. 계약: docs/contracts/journal-sign.md

업무 규칙과 권한 검사는 여기에 둔다. 화면(app/ui)은 이 함수들만 호출한다.
DB 오류는 여기에서 계약에 정한 결과(E-SAVE, E-READ)로 바꾼다. 오류 원문을 화면에 전달하지 않는다.
"""
from dataclasses import dataclass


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


def create(conn, actor_emp_no, cust_id, title, content, now=None) -> SaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def active_customers(conn) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def my_journals(conn, actor_emp_no) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def journal_detail(conn, journal_id, actor_emp_no) -> dict | None:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def edit(conn, journal_id, actor_emp_no, title, content, now=None) -> SaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def delete(conn, journal_id, actor_emp_no) -> SaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_edit(detail, actor_emp_no) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_delete(detail, actor_emp_no) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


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
