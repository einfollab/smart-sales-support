"""고객사 관리 서비스 (REQ-C01, C02, C03, C05). 계약: docs/contracts/customer.md

- 업무 규칙과 권한은 여기에서 검사한다. 요청한 사원을 DB에서 다시 읽어 재직 중인 팀장인지 확인한다.
- 저장 결과는 CustSaveResult로 반환하고, 조회하지 못하면 ReadError를 발생시킨다.
- 로그에는 고객사 ID와 사원 번호만 남긴다. 고객사명은 남기지 않는다.
"""
import logging
import re
import sqlite3
from dataclasses import dataclass

from app.repository import cust_repo  # 모듈 전체를 가져온다 (테스트에서 오류를 발생시킬 수 있게)
from app.repository import emp_repo
from app.repository.db import transaction
from app.services import common

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class CustSaveResult:
    ok: bool
    code: str | None
    message: str
    cust_id: str | None = None


def _clean(value: str | None) -> str | None:
    """앞뒤 공백을 뺀다. 비어 있으면 None (저장하지 않는다)."""
    value = (value or "").strip()
    return value or None


def _is_leader(conn, emp_no) -> bool:
    emp = emp_repo.find(conn, emp_no)
    return emp is not None and emp["C_ACTIVE_YN"] == "Y" and emp["C_LEADER_YN"] == "Y"


def customers(conn, actor_emp_no, keyword="", active_yn=None) -> list[dict]:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def customer_detail(conn, cust_id, actor_emp_no) -> dict | None:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


# ── REQ-C02 등록, REQ-C03 수정 ───────────────────────────
NAME_MAX, AREA_MAX, ADDR_MAX = 100, 50, 200
CUST_MSG = {
    "CREATED": "고객사를 등록했습니다.",
    "UPDATED": "고객사 정보를 수정했습니다.",
    "E-AUTH": "팀장만 고객사를 등록·수정할 수 있습니다.",
    "NO_NAME": "고객사명을 입력해 주십시오.",
    "TOO_LONG": "고객사명은 100자, 업종은 50자, 주소는 200자까지 입력할 수 있습니다.",
    "BAD_BIZ_NO": "사업자등록번호는 숫자 10자리로 입력해 주십시오.",
    "DUP_BIZ_NO": "이미 등록된 사업자등록번호입니다.",
    "BAD_ACTIVE": "사용 여부를 선택해 주십시오.",
    "E-NOTFOUND": "고객사를 찾을 수 없습니다.",
}
_BIZ_NO = re.compile(r"[0-9]{10}")


def _check_customer_input(name, busi_area, addr) -> str | None:
    """등록과 수정에서 함께 쓰는 입력 검사. 문제가 있으면 문구의 이름을 반환한다."""
    if not name:
        return "NO_NAME"
    if len(name) > NAME_MAX or len(busi_area or "") > AREA_MAX or len(addr or "") > ADDR_MAX:
        return "TOO_LONG"
    return None


def _fail(key, code="E-INPUT") -> CustSaveResult:
    return CustSaveResult(False, code, CUST_MSG[key])


def create_customer(conn, actor_emp_no, name, biz_reg_no, busi_area=None, addr=None, now=None) -> CustSaveResult:
    name, busi_area, addr = _clean(name), _clean(busi_area), _clean(addr)
    biz_reg_no = (biz_reg_no or "").strip()
    now = now or common.now()
    try:
        if not _is_leader(conn, actor_emp_no):
            return _fail("E-AUTH", "E-AUTH")
        problem = _check_customer_input(name, busi_area, addr)
        if problem:
            return _fail(problem)
        if not _BIZ_NO.fullmatch(biz_reg_no):
            return _fail("BAD_BIZ_NO")
        if cust_repo.find_by_biz_reg_no(conn, biz_reg_no) is not None:
            return _fail("DUP_BIZ_NO")
        with transaction(conn):
            cust_id = cust_repo.next_cust_id(conn)
            cust_repo.insert(conn, cust_id, name, biz_reg_no, busi_area, addr, now)
    except sqlite3.IntegrityError:
        # 읽을 때는 없었는데 그사이 같은 번호가 저장됨 → 유일 인덱스가 막았다 (계약 '검사 순서')
        log.warning("사업자등록번호 중복으로 등록 거부 (사원=%s)", actor_emp_no)
        return _fail("DUP_BIZ_NO")
    except sqlite3.Error:
        log.exception("고객사 등록 실패 (사원=%s)", actor_emp_no)            # 고객사명은 남기지 않는다
        return CustSaveResult(False, "E-SAVE", common.SAVE_FAIL)
    return CustSaveResult(True, None, CUST_MSG["CREATED"], cust_id=cust_id)


def update_customer(conn, cust_id, actor_emp_no, name, busi_area, addr, active_yn, now=None) -> CustSaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def delete_customer(conn, cust_id, actor_emp_no) -> CustSaveResult:
    raise NotImplementedError("아직 만들지 않은 기능입니다.")


def can_manage(user) -> bool:
    """화면에서 등록·수정 폼을 보여 줄지 정할 때만 쓴다. 실제 검사는 위 함수들이 다시 한다."""
    return user is not None and user.is_leader
