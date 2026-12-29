"""내 PC의 DB(data/local.db)에 어떤 데이터가 있는지 보여 준다. 조회만 하고 변경하지 않는다.

사용법: python db/show.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.repository.db import connect  # noqa: E402


def main() -> int:
    if not config.db_path().exists():
        print(f"DB 파일이 없습니다: {config.db_path()}  →  python db/migrate.py --with-demo")
        return 1
    c = connect()
    print(f"DB 파일: {config.db_path()}")
    print("\n[적용 기록 schema_history]  (V: 구조 파일, R: 데모 데이터 파일)")
    try:
        for r in c.execute("SELECT version, file, applied_at FROM schema_history"
                           " ORDER BY CASE WHEN version LIKE 'R:%' THEN 1 ELSE 0 END, version"):
            print(f"  {r[0]:<24} {r[1]:<32} {r[2]}")
    except Exception:
        print("  (없음: 아직 migrate.py를 실행하지 않았습니다)")
    print("\n[테이블별 행 수]")
    for (name,) in c.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'TB%' ORDER BY name"):
        count = c.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        print(f"  {name:<14} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
