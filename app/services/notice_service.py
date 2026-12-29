"""공지사항 서비스 (REQ-N01, N02, N03). 계약: docs/contracts/notice.md"""
from dataclasses import dataclass


@dataclass(frozen=True)
class NoticeResult:
    ok: bool
    code: str | None
    message: str
    notice_id: str | None = None


def notices(conn, actor_emp_no) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def notice_detail(conn, notice_id, actor_emp_no) -> dict | None:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def create_notice(conn, actor_emp_no, title, content, now=None) -> NoticeResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def delete_notice(conn, notice_id, actor_emp_no) -> NoticeResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_create(user) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")
