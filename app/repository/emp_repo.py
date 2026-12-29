"""사원(TB_EMP) 읽기."""
import sqlite3


def find(conn: sqlite3.Connection, emp_no: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN "
        "FROM TB_EMP WHERE C_EMP_NO = ?",
        (emp_no,),
    ).fetchone()


def list_dept_leaders(conn: sqlite3.Connection, dept_no: str) -> list[sqlite3.Row]:
    """그 부서의 재직 중 팀장들. 몇 명인지·작성자인지의 판단은 서비스가 한다."""
    return conn.execute(
        "SELECT C_EMP_NO, S_EMP_NM FROM TB_EMP"
        " WHERE C_DEPT_NO = ? AND C_LEADER_YN = 'Y' AND C_ACTIVE_YN = 'Y' ORDER BY C_EMP_NO",
        (dept_no,),
    ).fetchall()
