"""고객사 관리 서비스 (REQ-C01, C02, C03, C05). 계약: docs/contracts/customer.md

- 업무 규칙과 권한은 여기에서 검사한다. 요청한 사원을 DB에서 다시 읽어 재직 중인 팀장인지 확인한다.
- 저장 결과는 CustSaveResult로 반환하고, 조회하지 못하면 ReadError를 발생시킨다.
- 로그에는 고객사 ID와 사원 번호만 남긴다. 고객사명은 남기지 않는다.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CustSaveResult:
    ok: bool
    code: str | None
    message: str
    cust_id: str | None = None


def customers(conn, actor_emp_no, keyword="", active_yn=None) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def customer_detail(conn, cust_id, actor_emp_no) -> dict | None:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def create_customer(conn, actor_emp_no, name, biz_reg_no, busi_area=None, addr=None, now=None) -> CustSaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def update_customer(conn, cust_id, actor_emp_no, name, busi_area, addr, active_yn, now=None) -> CustSaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def delete_customer(conn, cust_id, actor_emp_no) -> CustSaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_manage(user) -> bool:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")
