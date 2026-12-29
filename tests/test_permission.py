"""여러 업무가 함께 쓰는 권한 확인 함수 (app/services/permission.py)

누가 무엇을 할 수 있는지는 업무마다 test_req*.py에서 확인한다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import pytest

from app.repository import emp_repo
from app.services import permission
from tests.helpers import 사원을_바꾼다


@pytest.mark.parametrize("사번, 기대", [("E0010", True), ("E0001", False), ("E9999", False)],
                         ids=["박팀장", "사원_김영업", "없는_사번"])
def test_팀장인지_확인한다(conn, 사번, 기대):
    assert permission.is_leader(emp_repo.find(conn, 사번)) is 기대


def test_퇴사한_팀장은_팀장이_아니다(conn):
    사원을_바꾼다(conn, "E0010", 재직="N")
    assert permission.is_leader(emp_repo.find(conn, "E0010")) is False
