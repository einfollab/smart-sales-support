"""영업일지(TB_BUSI_REPT), 결재 이력(TB_SIGN_HIST) 읽기와 쓰기. 업무 판단은 하지 않는다."""
import sqlite3

_NINE_DIGITS = "[0-9]" * 9


# ── 고객사 ─────────────────────────────────────────────
def find_customer(conn: sqlite3.Connection, cust_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT C_CUST_ID, S_CUST_NM, C_ACTIVE_YN FROM TB_CUST_INFO WHERE C_CUST_ID = ?", (cust_id,)
    ).fetchone()


def list_active_customers(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT C_CUST_ID, S_CUST_NM"
        "  FROM TB_CUST_INFO"
        " WHERE C_ACTIVE_YN = ?"
        " ORDER BY S_CUST_NM",
        ("Y",),
    ).fetchall()


# ── 영업일지 ───────────────────────────────────────────
def next_journal_id(conn: sqlite3.Connection) -> str:
    """'R' + 9자리 숫자 형식의 ID 중 가장 큰 번호 다음. 형식이 다른 ID(테스트용 등)는 세지 않는다."""
    last = conn.execute(
        "SELECT MAX(CAST(substr(C_BUSI_REPT_ID, 2) AS INTEGER)) FROM TB_BUSI_REPT"
        f" WHERE C_BUSI_REPT_ID GLOB 'R{_NINE_DIGITS}'"
    ).fetchone()[0]
    return f"R{(last or 0) + 1:09d}"


def insert_journal(conn: sqlite3.Connection, journal_id: str, emp_no: str, dept_no: str,
                   cust_id: str, title: str | None, content: str, now: str) -> None:
    conn.execute(
        "INSERT INTO TB_BUSI_REPT (C_BUSI_REPT_ID, C_INST_EMP_NO, C_DEPT_NO, C_CUST_ID, S_TITLE,"
        " S_BUSI_REPT, C_SIGN_STAT_CD, D_INST_DT) VALUES (?, ?, ?, ?, ?, ?, '010', ?)",
        (journal_id, emp_no, dept_no, cust_id, title, content, now),
    )


def find(conn: sqlite3.Connection, journal_id: str) -> sqlite3.Row | None:
    """일지 하나. 고객사 이름(S_CUST_NM)과 작성자 이름(S_EMP_NM)을 함께 반환한다."""
    return conn.execute(
        "SELECT r.*, c.S_CUST_NM, e.S_EMP_NM"
        "  FROM TB_BUSI_REPT r"
        "  JOIN TB_CUST_INFO c ON c.C_CUST_ID = r.C_CUST_ID"
        "  JOIN TB_EMP e ON e.C_EMP_NO = r.C_INST_EMP_NO"
        " WHERE r.C_BUSI_REPT_ID = ?",
        (journal_id,),
    ).fetchone()


def list_by_writer(conn: sqlite3.Connection, emp_no: str) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT r.C_BUSI_REPT_ID, r.S_TITLE, c.S_CUST_NM, r.C_SIGN_STAT_CD, r.D_INST_DT"
        "  FROM TB_BUSI_REPT r"
        "  JOIN TB_CUST_INFO c ON c.C_CUST_ID = r.C_CUST_ID"
        " WHERE r.C_INST_EMP_NO = ?"
        " ORDER BY r.D_INST_DT DESC, r.C_BUSI_REPT_ID DESC",
        (emp_no,),
    ).fetchall()


def update_text(conn: sqlite3.Connection, journal_id: str, before: str, title: str | None, content: str,
                now: str) -> int:
    """제목과 내용만 수정한다. 읽은 상태(before)일 때만 바꾸고, 그사이 바뀌었으면 0을 반환한다."""
    cur = conn.execute(
        "UPDATE TB_BUSI_REPT SET S_TITLE = ?, S_BUSI_REPT = ?, D_UPD_DT = ?"
        " WHERE C_BUSI_REPT_ID = ? AND C_SIGN_STAT_CD = ?",
        (title, content, now, journal_id, before),
    )
    return cur.rowcount


def delete(conn: sqlite3.Connection, journal_id: str, before: str) -> int:
    """읽은 상태(before)일 때만 삭제한다. 그사이 바뀌었으면 0을 반환한다."""
    return conn.execute("DELETE FROM TB_BUSI_REPT WHERE C_BUSI_REPT_ID = ? AND C_SIGN_STAT_CD = ?",
                        (journal_id, before)).rowcount


def status_names(conn: sqlite3.Connection) -> dict[str, str]:
    return {r[0]: r[1] for r in conn.execute(
        "SELECT C_SPEC_CD, S_CODE_NM FROM TB_SPEC_CODE WHERE C_GROUP_CD = ?", ("SIGN",))}
