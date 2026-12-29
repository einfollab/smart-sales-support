"""영업일지의 상태 변경 규칙. docs/common/결재상태.md의 표를 코드로 옮긴 것이다.

어느 상태에서 누가 무엇을 할 수 있는지는 이 파일에만 적는다. 상신, 회수, 결재, 반려 함수와 화면 버튼이 모두 여기를 확인한다.
표를 바꾸면 이 파일, 결재상태.md, tests/acceptance/st10_transitions.csv를 함께 바꾼다.
"""
WRITER, SIGNER = "작성자", "결재자"

# 하는 일 → (할 수 있는 사람, {지금 상태: 바뀐 뒤의 상태}). 여기에 없는 상태에서는 할 수 없다 (E-STATE)
TRANSITIONS = {
    "submit":   (WRITER, {"010": "020", "030": "020", "040": "020"}),
    "withdraw": (WRITER, {"020": "030"}),
    "approve":  (SIGNER, {"020": "050"}),
    "reject":   (SIGNER, {"020": "040"}),
}

MESSAGES = {
    "submit": {"OK": "상신했습니다.",
               "E-AUTH": "본인이 작성한 일지만 상신할 수 있습니다.",
               "E-STATE": "신규·회수·반려 상태의 일지만 상신할 수 있습니다."},
    "withdraw": {"OK": "회수했습니다.",
                 "E-AUTH": "본인이 작성한 일지만 회수할 수 있습니다.",
                 "E-STATE": "상신 상태의 일지만 회수할 수 있습니다."},
    "approve": {"OK": "결재했습니다.",
                "E-AUTH": "이 일지의 결재자만 결재할 수 있습니다.",
                "E-STATE": "상신 상태의 일지만 결재할 수 있습니다."},
    "reject": {"OK": "반려했습니다.",
               "E-AUTH": "이 일지의 결재자만 반려할 수 있습니다.",
               "E-STATE": "상신 상태의 일지만 반려할 수 있습니다."},
}

# 상신할 때 결재자를 정할 수 없는 경우 (REQ-05)
NO_LEADER = "부서에 결재할 팀장이 없어 상신할 수 없습니다. 영업지원팀에 문의해 주십시오."
MANY_LEADERS = "부서에 팀장이 두 명 이상이라 결재자를 정할 수 없습니다. 영업지원팀에 문의해 주십시오."
WRITER_IS_LEADER = "팀장이 작성한 일지는 아직 상신할 수 없습니다. (상위 결재 체계 결정 대기)"


def next_status(status: str, action: str) -> str | None:
    """바뀐 뒤의 상태. 지금 상태에서 할 수 없으면 None."""
    return TRANSITIONS[action][1].get(status)


def is_actor(journal, action: str, emp_no: str) -> bool:
    """이 사원이 그 일을 할 수 있는 사람인가."""
    column = "C_INST_EMP_NO" if TRANSITIONS[action][0] == WRITER else "C_SIGNER_EMP_NO"
    return journal[column] is not None and journal[column] == emp_no


def can(journal, action: str, emp_no: str) -> bool:
    """화면에 버튼을 표시할지. 할 수 있는 사람이고 지금 상태에서 할 수 있으면 True."""
    return is_actor(journal, action, emp_no) and next_status(journal["C_SIGN_STAT_CD"], action) is not None


def pick_signer(journal, leaders: list[str]) -> tuple[str | None, str | None]:
    """leaders는 작성할 때의 부서에서 재직 중인 팀장들의 사번이다. (결재자, None) 또는 (None, 거부 문구)를 반환한다."""
    if not leaders:
        return None, NO_LEADER
    if len(leaders) > 1:
        return None, MANY_LEADERS
    if leaders[0] == journal["C_INST_EMP_NO"]:
        return None, WRITER_IS_LEADER
    return leaders[0], None
