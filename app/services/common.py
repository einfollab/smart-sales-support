"""여러 서비스가 함께 사용하는 시각, 결과 문구, 조회 오류."""
from datetime import datetime

TS_FORMAT = "%Y-%m-%d %H:%M:%S"   # D_ 칸의 저장 형식 (docs/design.md)
SAVE_FAIL = "저장하지 못했습니다. 잠시 후 다시 시도해 주십시오."


def now() -> str:
    """이 PC의 현지 시각. 화면과 이력에 표시하는 시각과 같아야 한다 (UTC로 바꾸지 않는다)."""
    return datetime.now().strftime(TS_FORMAT)


class ReadError(Exception):
    """조회하지 못했을 때 발생시킨다. 0건으로 표시하지 않기 위해 빈 목록과 구분한다."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message
