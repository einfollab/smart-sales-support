"""이름 규칙 자동 검사 (AGENTS.md 3번의 DB 부분).

내 DB(data/local.db)에 **이미 적용된** 테이블을 검사한다. 새 마이그레이션 파일은 적용한 뒤에 검사할 수 있다.
  테이블: TB_ 로 시작한다
  컬럼: 앞 글자가 선언한 타입과 맞아야 한다
        C_ 고정 문자 CHAR(n) / S_ 가변 문자 VARCHAR(n) / N_ 숫자 / D_ 일시
위반이 0건이면 통과다.

주의: SQLite는 선언한 타입을 검사하지 않는다. 그래서 길이와 형식은 각 테이블의
CHECK 제약으로 따로 검사한다. 이 프로그램은 선언한 이름과 타입만 확인한다. 의미가 겹치는 이름,
빠진 테이블, 잘못된 설계는 찾지 못하므로 사람이 확인한다.
"""
import sqlite3
import sys
from pathlib import Path

RULES = {
    "C_": ("CHAR(",),
    "S_": ("VARCHAR(",),
    "N_": ("NUMERIC", "INTEGER", "DECIMAL"),
    "D_": ("TIMESTAMP", "DATE"),
}
SKIP_TABLES = {"schema_history"}


def violations(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    found = []
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite\\_%' ESCAPE '\\'"
        " ORDER BY name")]
    for t in tables:
        if t in SKIP_TABLES:
            continue
        if not t.startswith("TB_"):
            found.append((t, "(테이블 이름)", "TB_ 로 시작해야 한다"))
            continue
        for col in conn.execute(f"PRAGMA table_info({t})"):
            name, decl = col[1], (col[2] or "").upper()
            rule = RULES.get(name[:2])
            if rule is None or not decl.startswith(rule):
                found.append((t, name, decl))
    return found


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app.repository.db import connect

    bad = violations(connect())
    for t, c, d in bad:
        print(f"[위반] {t}.{c} {d}")
    print("통과 (0건)" if not bad else f"위반 {len(bad)}건")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
