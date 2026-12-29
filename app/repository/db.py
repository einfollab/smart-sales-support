"""DB 연결과 트랜잭션. 모든 DB 접근은 이 파일의 connect()로 시작한다."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app import config


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(path) if path else config.db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # isolation_level=None: 트랜잭션은 아래 transaction()으로만 시작한다.
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    # SQLite는 외래키 검사가 기본으로 꺼져 있으므로 연결할 때마다 켠다.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection):
    """블록 안의 작업이 모두 성공하면 COMMIT, 하나라도 실패하면 ROLLBACK 한다."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
