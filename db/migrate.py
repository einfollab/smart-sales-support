"""DB 마이그레이션 적용기 (Flyway의 핵심 규칙만 구현한 교육용 도구).

규칙
1. db/migrations/V001__이름.sql 처럼 번호가 붙은 파일을 번호 순서대로 한 번씩만 적용한다.
2. 적용한 파일의 체크섬(내용이 바뀌었는지 확인하는 값)을 schema_history 에 저장한다.
   이미 적용된 파일을 수정하면 멈춘다. 수정하지 말고 새 번호 파일을 만든다.
   (줄바꿈 방식 CRLF/LF의 차이는 무시한다. Windows에서도 체크섬이 같다)
3. 번호가 같은 파일이 둘 있거나, 이미 적용된 번호보다 낮은 번호의 새 파일이 생기면 멈춘다.
4. 파일 안에 BEGIN·COMMIT·ROLLBACK 같은 트랜잭션 명령을 쓰지 않는다. 이 도구가 파일마다 트랜잭션을 처리한다.
5. db/seed/R__이름.sql 은 데모 데이터다. --with-demo 를 줄 때만, 내용이 바뀌었을 때 다시 적용한다.
   테스트와 운영에는 데모 데이터를 넣지 않는다.

사용법
    python db/migrate.py              # 테이블 구조만
    python db/migrate.py --with-demo  # 테이블 구조 + 데모 데이터
"""
import argparse
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIGRATIONS = HERE / "migrations"
SEED = HERE / "seed"
V_NAME = re.compile(r"^V(\d{3})__\w+\.sql$")
R_NAME = re.compile(r"^R__\w+\.sql$")
TX_COMMAND = re.compile(
    r"\b(COMMIT|ROLLBACK|BEGIN\s*(DEFERRED|IMMEDIATE|EXCLUSIVE)?\s*(TRANSACTION)?\s*;|END\s*(TRANSACTION)?\s*;)",
    re.IGNORECASE,
)


def _has_tx_command(sql: str) -> bool:
    """주석·문자열·트리거 본문(BEGIN…END)은 빼고 트랜잭션 명령이 있는지 본다."""
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)                       # 문자열
    sql = re.sub(r"--[^\n]*", "", sql)                               # 줄 주석
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.S)                  # 블록 주석
    sql = re.sub(r"CREATE\s+TRIGGER.*?\bEND\s*;", "", sql, flags=re.S | re.I)
    return bool(TX_COMMAND.search(sql))


class MigrationError(Exception):
    pass


def _checksum(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()[:16]


def _history(conn: sqlite3.Connection) -> dict[str, str]:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_history ("
        " version TEXT PRIMARY KEY, file TEXT NOT NULL, checksum TEXT NOT NULL,"
        " applied_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')))"
    )
    return {r[0]: r[1] for r in conn.execute("SELECT version, checksum FROM schema_history")}


def _apply(conn: sqlite3.Connection, key: str, path: Path, checksum: str, repeatable: bool) -> None:
    sql = path.read_text(encoding="utf-8")
    if _has_tx_command(sql):
        raise MigrationError(f"{path.name}: 파일 안에 BEGIN/COMMIT/ROLLBACK 을 쓰지 않습니다. 이 도구가 트랜잭션을 처리합니다.")
    record = (
        f"INSERT INTO schema_history(version, file, checksum) VALUES ('{key}', '{path.name}', '{checksum}')"
    )
    if repeatable:
        record += (" ON CONFLICT(version) DO UPDATE SET checksum = excluded.checksum,"
                   " applied_at = datetime('now', 'localtime')")
    try:
        conn.executescript("BEGIN;\n" + sql + "\n;\n" + record + ";\nCOMMIT;")
    except sqlite3.Error as e:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise MigrationError(f"{path.name} 적용 실패: {e}") from e


def migrate(conn: sqlite3.Connection, with_demo: bool = False) -> list[str]:
    applied: list[str] = []
    done = _history(conn)
    files: dict[str, Path] = {}
    for path in sorted(MIGRATIONS.glob("*.sql")):
        m = V_NAME.match(path.name)
        if not m:
            raise MigrationError(f"파일 이름 규칙 위반: {path.name} (예: V004__add_table.sql)")
        key = f"V{m.group(1)}"
        if key in files:
            raise MigrationError(f"번호가 같은 파일이 둘 있습니다: {files[key].name}, {path.name}")
        files[key] = path
    top_done = max((k for k in done if k.startswith("V")), default="V000")
    for key, path in files.items():
        cs = _checksum(path)
        if key in done:
            if done[key] != cs:
                raise MigrationError(
                    f"이미 적용된 {path.name}의 내용이 바뀌었습니다. "
                    "적용된 파일은 수정하지 말고 새 번호 파일을 만드십시오."
                )
            continue
        if key < top_done:
            raise MigrationError(
                f"{path.name}의 번호가 이미 적용된 {top_done}보다 낮습니다. 새 파일은 가장 큰 번호 다음으로 만드십시오."
            )
        _apply(conn, key, path, cs, repeatable=False)
        applied.append(path.name)
    if with_demo:
        for path in sorted(SEED.glob("*.sql")):
            if not R_NAME.match(path.name):
                raise MigrationError(f"데모 데이터 파일 이름 규칙 위반: {path.name}")
            key, cs = f"R:{path.stem}", _checksum(path)
            if done.get(key) != cs:
                _apply(conn, key, path, cs, repeatable=True)
                applied.append(path.name)
    return applied


def main() -> int:
    sys.path.insert(0, str(HERE.parent))
    from app.repository.db import connect

    p = argparse.ArgumentParser(description="DB 마이그레이션 적용")
    p.add_argument("--db", help="DB 파일 경로 (기본: data/local.db 또는 SSS_DB_PATH)")
    p.add_argument("--with-demo", action="store_true", help="데모 데이터도 넣는다")
    args = p.parse_args()
    conn = connect(args.db)
    try:
        applied = migrate(conn, with_demo=args.with_demo)
    except MigrationError as e:
        print(f"[중단] {e}")
        return 1
    print("적용:", ", ".join(applied) if applied else "새로 적용할 파일 없음")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
