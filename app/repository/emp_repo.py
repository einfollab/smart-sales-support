"""사원(TB_EMP) 읽기."""
import sqlite3


def find(conn: sqlite3.Connection, emp_no: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_HEAD_YN, C_ACTIVE_YN "
        "FROM TB_EMP WHERE C_EMP_NO = ?",
        (emp_no,),
    ).fetchone()
def list_dept(conn: sqlite3.Connection, dept_no: str) -> list[sqlite3.Row]:
    """그 부서의 사원들. 누가 팀장인지는 서비스가 app/services/permission.py로 확인한다."""
    return conn.execute(
        "SELECT C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_HEAD_YN, C_ACTIVE_YN FROM TB_EMP"
        " WHERE C_DEPT_NO = ? ORDER BY C_EMP_NO",
        (dept_no,),
    ).fetchall()


def list_team_nos(conn: sqlite3.Connection, dept_no: str) -> list[str]:
    """그 본부에 속한 팀의 부서 번호. 팀에는 하위 부서가 없으므로 빈 목록이다."""
    return [r[0] for r in conn.execute(
        "SELECT C_DEPT_NO FROM TB_DEPT WHERE C_UP_DEPT_NO = ? ORDER BY C_DEPT_NO", (dept_no,))]
