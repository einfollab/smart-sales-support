"""테스트 데이터 도우미. 테스트에 필요한 데이터를 직접 만든다 (구현 코드를 사용하지 않는다)."""
import sqlite3
from itertools import count

from app.repository.db import connect

_seq = count(1)


def 고객사를_만든다(conn: sqlite3.Connection, 고객사ID: str = "C00001", 사용: str = "Y") -> str:
    conn.execute(
        "INSERT OR IGNORE INTO TB_CUST_INFO (C_CUST_ID, S_CUST_NM, C_ACTIVE_YN) VALUES (?, ?, ?)",
        (고객사ID, f"테스트상사{고객사ID[-2:]}", 사용),
    )
    return 고객사ID


def 일지를_만든다(conn: sqlite3.Connection, 작성자: str, 상태: str,
              작성일시: str = "2026-09-01 09:00:00", 고객사: str = "C00001",
              일지ID: str | None = None, 결재자: str | None = None,
              상태변경일시: str | None = None) -> str:
    """테스트용 일지. ID를 정하지 않으면 T로 시작하는 ID를 만든다 (실제 일지 ID는 R로 시작한다).
    결재자: 상신할 때 저장되는 C_SIGNER_EMP_NO 를 미리 넣어 둔 상태를 만든다."""
    고객사를_만든다(conn, 고객사)
    journal_id = 일지ID or f"T{next(_seq):09d}"
    dept = conn.execute("SELECT C_DEPT_NO FROM TB_EMP WHERE C_EMP_NO = ?", (작성자,)).fetchone()[0]
    conn.execute(
        "INSERT INTO TB_BUSI_REPT (C_BUSI_REPT_ID, C_INST_EMP_NO, C_DEPT_NO, C_CUST_ID, S_TITLE,"
        " S_BUSI_REPT, C_SIGN_STAT_CD, C_SIGNER_EMP_NO, D_INST_DT, D_UPD_DT)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (journal_id, 작성자, dept, 고객사, "비밀 제목", "비밀 내용", 상태, 결재자, 작성일시, 상태변경일시),
    )
    return journal_id


def _read(db_path, sql, args=()):
    """새 연결로 다시 조회해 실제로 저장(COMMIT)된 값을 확인한다."""
    c = connect(db_path)
    try:
        return c.execute(sql, args).fetchall()
    finally:
        c.close()


def 다시_읽은_상태(db_path, journal_id: str) -> str:
    return _read(db_path, "SELECT C_SIGN_STAT_CD FROM TB_BUSI_REPT WHERE C_BUSI_REPT_ID = ?",
                 (journal_id,))[0][0]


def 결재자(db_path, journal_id: str) -> str | None:
    return _read(db_path, "SELECT C_SIGNER_EMP_NO FROM TB_BUSI_REPT WHERE C_BUSI_REPT_ID = ?",
                 (journal_id,))[0][0]


def 이력_사유(db_path, journal_id: str) -> list[str | None]:
    return [r[0] for r in _read(
        db_path, "SELECT S_REASON FROM TB_SIGN_HIST WHERE C_BUSI_REPT_ID = ? ORDER BY D_ACT_DT, C_SIGN_HIST_ID",
        (journal_id,))]


def 사원을_바꾼다(conn: sqlite3.Connection, 사번: str, 부서: str | None = None, 팀장: str | None = None,
            재직: str | None = None) -> None:
    """인사 이동·팀장 교체·퇴사를 흉내 낸다 (결재자 테스트). 주지 않은 값은 그대로."""
    conn.execute(
        "UPDATE TB_EMP SET C_DEPT_NO = COALESCE(?, C_DEPT_NO), C_LEADER_YN = COALESCE(?, C_LEADER_YN),"
        " C_ACTIVE_YN = COALESCE(?, C_ACTIVE_YN) WHERE C_EMP_NO = ?",
        (부서, 팀장, 재직, 사번),
    )


def 다시_읽은_일지(db_path, journal_id: str) -> dict | None:
    rows = _read(db_path, "SELECT * FROM TB_BUSI_REPT WHERE C_BUSI_REPT_ID = ?", (journal_id,))
    return dict(rows[0]) if rows else None


def 일지_건수(db_path) -> int:
    return _read(db_path, "SELECT COUNT(*) FROM TB_BUSI_REPT")[0][0]


def 이력(db_path, journal_id: str) -> list[tuple]:
    return [tuple(r) for r in _read(
        db_path,
        "SELECT C_BEFORE_STAT_CD, C_AFTER_STAT_CD, C_ACT_EMP_NO FROM TB_SIGN_HIST"
        " WHERE C_BUSI_REPT_ID = ? ORDER BY D_ACT_DT, C_SIGN_HIST_ID", (journal_id,))]


# ── 고객사 관리 (REQ-C01~C04) ─────────────────────
def 번호_있는_고객사를_만든다(conn: sqlite3.Connection, 고객사ID: str, 이름: str,
                      사업자번호: str | None = None, 사용: str = "Y") -> str:
    conn.execute(
        "INSERT INTO TB_CUST_INFO (C_CUST_ID, S_CUST_NM, C_ACTIVE_YN, C_BIZ_REG_NO, D_INST_DT)"
        " VALUES (?, ?, ?, ?, '2026-09-01 09:00:00')",
        (고객사ID, 이름, 사용, 사업자번호),
    )
    return 고객사ID


def 다시_읽은_고객사(db_path, cust_id: str) -> dict | None:
    rows = _read(db_path, "SELECT * FROM TB_CUST_INFO WHERE C_CUST_ID = ?", (cust_id,))
    return dict(rows[0]) if rows else None


def 고객사_건수(db_path) -> int:
    return _read(db_path, "SELECT COUNT(*) FROM TB_CUST_INFO")[0][0]
