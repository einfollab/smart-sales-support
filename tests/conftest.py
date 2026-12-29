"""테스트마다 빈 DB 파일을 새로 만들어, 테스트끼리 데이터가 섞이지 않게 한다."""
from pathlib import Path

import pytest

from app.repository.db import connect
from db.migrate import migrate

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setenv("SSS_DB_PATH", str(path))  # 화면과 서비스도 이 DB를 사용한다
    conn = connect(path)
    migrate(conn)  # 테이블 구조만. 데모 데이터는 넣지 않는다
    conn.executescript((FIXTURES / "org.sql").read_text(encoding="utf-8"))
    conn.close()
    return path


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()
