"""설정값. DB 파일 위치는 환경 변수 SSS_DB_PATH로 바꿀 수 있다 (테스트에서 이 값을 변경한다)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def db_path() -> Path:
    return Path(os.environ.get("SSS_DB_PATH", ROOT / "data" / "local.db"))
