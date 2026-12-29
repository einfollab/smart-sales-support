"""사원(TB_EMP) 읽기."""
import sqlite3


def find(conn: sqlite3.Connection, emp_no: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN "
        "FROM TB_EMP WHERE C_EMP_NO = ?",
        (emp_no,),
    ).fetchone()
