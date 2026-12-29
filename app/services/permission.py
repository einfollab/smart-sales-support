"""여러 업무가 함께 쓰는 권한 확인 함수. 사원 한 명(TB_EMP의 한 줄)을 받아 예, 아니요로 답한다.

쓰는 곳: 고객사관리(등록, 수정, 삭제), 영업일지 상신(결재자 정하기), 로그인한 사람에게 보여 줄 메뉴와 버튼.
"""


def is_active(emp) -> bool:
    """재직 중인 사원인가."""
    return emp is not None and emp["C_ACTIVE_YN"] == "Y"


def is_leader(emp) -> bool:
    """재직 중인 팀장이나 본부장인가. 본부장도 소속 팀의 일지를 볼 수 있게 한다 (REQ-01, 영업일지관리 v2)."""
    return is_active(emp) and (emp["C_LEADER_YN"] == "Y" or emp["C_HEAD_YN"] == "Y")
