"""테이블 정의서 시안 생성기 scripts/gen_table_doc.py 테스트 (섹션 18)

기준: docs/design.md (한글 이름의 출처), AGENTS.md 3번(이름 규칙)의 'DB'
생성기는 DB 가 알려 주는 것만 적고, 한글 이름을 못 찾으면 지어내지 않고 '(이름 없음: design.md 확인)' 으로 적는다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import hashlib
import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "gen_table_doc.py"


def _load():
    spec = importlib.util.spec_from_file_location("sss_gen_table_doc", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sss_gen_table_doc"] = mod
    spec.loader.exec_module(mod)
    return mod


gen = _load()

DDL = """
CREATE TABLE TB_PARENT (
    C_PARENT_ID CHAR(3) NOT NULL CHECK (length(C_PARENT_ID) = 3),  -- 부모 키, 쉼표, (괄호) 가 든 주석
    CONSTRAINT PK_TB_PARENT PRIMARY KEY (C_PARENT_ID)
);
CREATE TABLE TB_CHILD (
    C_CHILD_ID  CHAR(4)      NOT NULL CHECK (length(C_CHILD_ID) = 4),
    C_PARENT_ID CHAR(3),
    S_MEMO      VARCHAR(20)  DEFAULT 'it''s, ok' CHECK (S_MEMO IS NULL OR length(S_MEMO) <= 20),
    N_QTY       INTEGER      NOT NULL DEFAULT 0 CHECK (N_QTY >= 0),
    CONSTRAINT PK_TB_CHILD PRIMARY KEY (C_CHILD_ID),
    CONSTRAINT FK_TB_CHILD_1 FOREIGN KEY (C_PARENT_ID) REFERENCES TB_PARENT (C_PARENT_ID),
    CHECK (N_QTY < 1000)
);
CREATE UNIQUE INDEX IX_TB_CHILD_1 ON TB_CHILD (S_MEMO);
CREATE TABLE TB_ONE (
    C_PARENT_ID CHAR(3) NOT NULL,
    CONSTRAINT PK_TB_ONE PRIMARY KEY (C_PARENT_ID),
    CONSTRAINT FK_TB_ONE_1 FOREIGN KEY (C_PARENT_ID) REFERENCES TB_PARENT (C_PARENT_ID)
);
CREATE TABLE TB_LOOSE (C_KEY TEXT PRIMARY KEY, S_VAL TEXT);
"""

DESIGN = """# 가상 설계
## 1. 표
| 테이블 | 의미 | 만드는 파일 |
|---|---|---|
| TB_PARENT | 부모 (테스트용) | V001 |
| TB_ONE, TB_LOOSE | 둘을 한 줄에: 어느 쪽 이름인지 모른다 | V001 |

## 2. TB_CHILD 자식
| 컬럼 | 타입 | 필수 | 의미 |
|---|---|---|---|
| C_CHILD_ID | CHAR(4) | ○ | 자식 ID, PK |
| C_PARENT_ID | CHAR(3) | | **부모** → TB_PARENT |

## 3. 묶음
| 표 | 컬럼 | 의미 |
|---|---|---|
| TB_ONE | C_PARENT_ID | 이 칸 의미는 한글 이름이 아니다 |
"""


@pytest.fixture
def small_db(tmp_path):
    p = tmp_path / "작은.db"
    c = sqlite3.connect(p)
    c.executescript(DDL)
    c.close()
    design = tmp_path / "설계.md"
    design.write_text(DESIGN, encoding="utf-8")
    return p, design


def _row(text: str, table: str, col: str) -> str:
    section = text.split(f"## {table}", 1)[1].split("\n## ", 1)[0]
    return next(ln for ln in section.splitlines() if ln.startswith("| ") and f"| {col} |" in ln)


def test_보조_DB_구조와_CHECK_원문과_design_의_한글_이름을_적는다(small_db):
    db, design = small_db
    text, _erd, tables = gen.build(db, design)
    assert [t["name"] for t in tables] == ["TB_CHILD", "TB_LOOSE", "TB_ONE", "TB_PARENT"]
    assert _row(text, "TB_CHILD", "C_CHILD_ID") == \
        "| 1 | C_CHILD_ID | 자식 ID | CHAR(4) | NOT NULL |  | 1 |  | `length(C_CHILD_ID) = 4` |"
    assert _row(text, "TB_CHILD", "C_PARENT_ID") == \
        "| 2 | C_PARENT_ID | 부모 | CHAR(3) | 허용 |  |  | TB_PARENT.C_PARENT_ID (FK_TB_CHILD_1) |  |"
    assert "| 3 | S_MEMO | (이름 없음: design.md 확인) | VARCHAR(20) | 허용 | 'it''s, ok' |" in text
    assert "`S_MEMO IS NULL OR length(S_MEMO) <= 20`" in text
    assert "- 표 CHECK: `N_QTY < 1000`" in text
    assert "| IX_TB_CHILD_1 | S_MEMO | 유일 | 인덱스 |" in text
    assert "PK 이름: PK_TB_CHILD" in text
    assert "## TB_PARENT 부모" in text                                 # '부모 (테스트용)' → 괄호 앞까지


def test_보조_한글_이름을_못_찾으면_지어내지_않는다(small_db):
    db, design = small_db
    text, _erd, _ = gen.build(db, design)
    # 한 줄에 표가 둘인 1절 줄, '표 | 컬럼 | 의미' 묶음 표의 설명은 이름으로 쓰지 않는다
    assert "## TB_ONE (이름 없음: design.md 확인)" in text
    assert "## TB_LOOSE (이름 없음: design.md 확인)" in text
    assert "이 칸 의미는" not in text and "둘을 한 줄에" not in text
    assert "  - TB_CHILD: S_MEMO, N_QTY" in text


def test_보조_db_로_준_파일은_바꾸지_않고_설계_문서가_없으면_한글_칸을_비운다(small_db, tmp_path, capsys):
    db, _ = small_db
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    out = tmp_path / "out" / "옛-table-def.md"
    assert gen.main(["--db", str(db), "--out", str(out)]) == 0
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before
    text = out.read_text(encoding="utf-8")
    assert "- 한글 이름: 읽지 않음" in text
    assert "(이름 없음" not in text
    assert "| 1 | C_KEY |  | TEXT | 허용 (PK 인데 NOT NULL 없음) |" in text
    assert "PK 인데 NOT NULL 이 없는 컬럼 1개: TB_LOOSE.C_KEY" in text
    assert f"파일 지문 {before[:16]}" in text


def test_보조_같은_입력이면_같은_결과이고_생성_시각이_없다(small_db, tmp_path):
    db, design = small_db
    a = gen.build(db, design)[0]
    b = gen.build(db, design)[0]
    assert a == b
    assert "생성 시각" not in a and "2026-" not in a


def test_보조_ERD_는_선언된_FK_로_그리고_FK_가_PK_면_1대1(small_db):
    db, design = small_db
    erd = gen.build(db, design)[1]
    assert 'TB_PARENT |o--o{ TB_CHILD : "C_PARENT_ID"' in erd           # NULL 허용 FK
    assert 'TB_PARENT ||--o| TB_ONE : "C_PARENT_ID"' in erd             # FK 칸이 곧 PK
    assert "TB_LOOSE {" in erd


def test_보조_마이그레이션을_빈_DB_에_적용해서_읽는다_실제_저장소(tmp_path):
    text, _erd, tables = gen.build(None, gen.ROOT / "docs" / "design.md")
    names = {t["name"] for t in tables}
    assert {"TB_BUSI_REPT", "TB_SIGN_HIST", "TB_CUST_INFO"} <= names
    assert "schema_history" not in names
    assert _row(text, "TB_BUSI_REPT", "C_BUSI_REPT_ID").startswith("| 1 | C_BUSI_REPT_ID | 일지 ID | CHAR(10) | NOT NULL |")
    assert "적용 기록: V001 V001__org_and_codes.sql" in text
    # CHECK 제약도 원문에서 읽는다
    assert "`C_BIZ_REG_NO IS NULL OR (length(C_BIZ_REG_NO) = 10 AND C_BIZ_REG_NO NOT GLOB '*[^0-9]*')`" in text
