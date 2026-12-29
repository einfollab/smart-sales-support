"""일정관리 서비스 (REQ-S01, S02, S03). 계약: docs/contracts/schedule.md"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduleResult:
    ok: bool
    code: str | None
    message: str
    sched_id: str | None = None


def my_schedules(conn, actor_emp_no, now=None) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def schedule_detail(conn, sched_id, actor_emp_no) -> dict | None:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def create_schedule(conn, actor_emp_no, date, time, title, now=None) -> ScheduleResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def delete_schedule(conn, sched_id, actor_emp_no) -> ScheduleResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")
