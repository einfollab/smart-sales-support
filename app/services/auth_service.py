"""교육용 로그인. 사번과 비밀번호를 확인한다.

실제 인증 기능이 아니다. 모든 사원의 비밀번호가 같다. 이 과정에서는 누가 요청했는지를
서비스가 전달받아 권한을 검사하는 구조를 익힌다 (화면에서 버튼만 숨기면 직접 호출을 막을 수 없다).
"""
import sqlite3
from dataclasses import dataclass

from app.repository import emp_repo
from app.services import permission

PRACTICE_PASSWORD = "1234"      # 실습용. 실제 시스템에서는 비밀번호를 코드에 적지 않는다


@dataclass(frozen=True)
class User:
    emp_no: str
    name: str
    dept_no: str
    is_leader: bool


def find_user(conn: sqlite3.Connection, emp_no: str) -> User | None:
    """재직 중인 사원을 찾는다. 로그인한 뒤 화면을 열 때마다 다시 확인한다."""
    row = emp_repo.find(conn, emp_no)
    if row is None or row["C_ACTIVE_YN"] != "Y":
        return None
    return User(row["C_EMP_NO"], row["S_EMP_NM"], row["C_DEPT_NO"], permission.is_leader(row))


def login(conn: sqlite3.Connection, emp_no: str, password: str) -> User | None:
    """사번이나 비밀번호가 맞지 않으면 None. 어느 쪽이 틀렸는지는 알려 주지 않는다."""
    if password != PRACTICE_PASSWORD:
        return None
    return find_user(conn, emp_no.strip().upper())
