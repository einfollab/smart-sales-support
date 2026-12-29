"""마이그레이션 규칙과 이름 규칙을 자동으로 검사한다."""
import shutil

import pytest

import db.migrate as m
from app.repository.db import connect
from db.check_naming import violations


@pytest.fixture
def mig_copy(tmp_path, monkeypatch):
    """마이그레이션 폴더를 임시로 복사해 그 복사본으로 테스트한다 (원본은 바꾸지 않는다)."""
    copy = tmp_path / "migrations"
    shutil.copytree(m.MIGRATIONS, copy)
    monkeypatch.setattr(m, "MIGRATIONS", copy)
    return copy


def test_빈_DB에_처음부터_적용된다(tmp_path):
    conn = connect(tmp_path / "a.db")
    applied = m.migrate(conn)
    assert applied == sorted(p.name for p in m.MIGRATIONS.glob("V*.sql"))
    assert m.migrate(conn) == []  # 두 번째는 적용할 것이 없다


def test_이미_적용된_파일을_수정하면_멈춘다(tmp_path, mig_copy):
    conn = connect(tmp_path / "b.db")
    m.migrate(conn)
    first = sorted(mig_copy.glob("V*.sql"))[0]
    first.write_text(first.read_text(encoding="utf-8") + "\n-- 내용 변경\n", encoding="utf-8")
    with pytest.raises(m.MigrationError, match="새 번호 파일"):
        m.migrate(conn)


def test_줄바꿈만_CRLF로_바뀐_것은_같은_파일로_본다(tmp_path, mig_copy):
    conn = connect(tmp_path / "c.db")
    m.migrate(conn)
    first = sorted(mig_copy.glob("V*.sql"))[0]
    first.write_bytes(first.read_bytes().replace(b"\n", b"\r\n"))   # Windows 줄바꿈으로
    assert m.migrate(conn) == []


def test_번호가_같은_파일이_둘이면_멈춘다(tmp_path, mig_copy):
    (mig_copy / "V001__dup.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(m.MigrationError, match="번호가 같은"):
        m.migrate(connect(tmp_path / "d.db"))


def test_이미_적용된_번호보다_낮은_새_파일은_멈춘다(tmp_path, mig_copy):
    conn = connect(tmp_path / "e.db")
    (mig_copy / "V099__later.sql").write_text("SELECT 1;", encoding="utf-8")
    m.migrate(conn)
    (mig_copy / "V050__forgotten.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(m.MigrationError, match="번호가 이미 적용된"):
        m.migrate(conn)


def test_파일_안의_트랜잭션_명령은_거부한다(tmp_path, mig_copy):
    f = mig_copy / "V099__tx.sql"
    for i, body in enumerate(["SELECT 1;\nCOMMIT;\n", "BEGIN;\nSELECT 1;\n", "SELECT 1; COMMIT;\n", "SELECT 1;\nEND;\n"]):
        f.write_text(body, encoding="utf-8")
        with pytest.raises(m.MigrationError, match="BEGIN/COMMIT"):
            m.migrate(connect(tmp_path / f"f{i}.db"))
    # 주석과 문자열에 있는 COMMIT, 트리거의 BEGIN…END 는 허용한다
    f.write_text("-- COMMIT 은 쓰지 않는다\nCREATE TABLE TB_T (S_NOTE VARCHAR(10));\n"
                 "INSERT INTO TB_T VALUES ('COMMIT');\n"
                 "CREATE TRIGGER TR_T AFTER INSERT ON TB_T BEGIN SELECT 1; END;\n", encoding="utf-8")
    assert "V099__tx.sql" in m.migrate(connect(tmp_path / "ok.db"))


def test_실패한_파일은_흔적을_남기지_않는다(tmp_path, mig_copy):
    conn = connect(tmp_path / "g.db")
    m.migrate(conn)
    (mig_copy / "V099__broken.sql").write_text(
        "CREATE TABLE TB_TMP (C_ID CHAR(1));\nINSERT INTO 없는_테이블 VALUES (1);\n", encoding="utf-8")
    with pytest.raises(m.MigrationError, match="적용 실패"):
        m.migrate(conn)
    assert not conn.in_transaction                     # 트랜잭션이 열린 채 남지 않는다
    assert conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'TB_TMP'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM schema_history WHERE version = 'V099'").fetchone()[0] == 0


def test_데모_데이터는_요청할_때만_들어간다(tmp_path):
    conn = connect(tmp_path / "h.db")
    m.migrate(conn)
    assert conn.execute("SELECT COUNT(*) FROM TB_EMP").fetchone()[0] == 0
    m.migrate(conn, with_demo=True)
    assert conn.execute("SELECT COUNT(*) FROM TB_EMP").fetchone()[0] > 0


def test_외래키_검사가_켜져_있다(conn):
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_이름_규칙_위반이_0건이다(conn):
    assert violations(conn) == []


def test_이름_규칙_검사는_TB_로_시작하지_않는_테이블도_찾는다(conn):
    conn.execute("CREATE TABLE BUSI_MEMO (memo TEXT)")
    assert ("BUSI_MEMO", "(테이블 이름)", "TB_ 로 시작해야 한다") in violations(conn)
