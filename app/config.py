"""설정값. DB 파일 위치는 환경 변수 SSS_DB_PATH로 바꿀 수 있다 (테스트에서 이 값을 변경한다)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def db_path() -> Path:
    return Path(os.environ.get("SSS_DB_PATH", ROOT / "data" / "local.db"))


def env() -> str:
    """실행 환경 이름. 환경 변수 SSS_ENV, 없으면 'local'. 가상 재무 경로는 local·test 에서만 쓴다 (REQ-E04)."""
    return os.environ.get("SSS_ENV", "local")
