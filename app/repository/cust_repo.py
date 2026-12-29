"""고객사(TB_CUST_INFO) 읽기와 쓰기. 업무 판단은 하지 않는다."""
import sqlite3

_CUST_COLUMNS = ("C_CUST_ID, S_CUST_NM, C_BIZ_REG_NO, S_CUST_BUSI_AREA, S_CUST_ADDR, C_ACTIVE_YN,"
                 " D_INST_DT, D_UPD_DT")


def _like_pattern(keyword: str) -> str:
    """이름 일부 찾기. %, _ 는 글자 그대로 찾도록 '\\' 로 막는다 (ESCAPE '\\')."""
    escaped = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search(conn: sqlite3.Connection, keyword: str, active_yn: str | None) -> list[sqlite3.Row]:
    """keyword 가 비어 있으면 이름으로 거르지 않는다. active_yn 이 None 이면 사용 여부로 거르지 않는다."""
    return conn.execute(
        f"SELECT {_CUST_COLUMNS}"
        "  FROM TB_CUST_INFO"
        " WHERE (? = '' OR S_CUST_NM LIKE ? ESCAPE '\\')"
        "   AND (? IS NULL OR C_ACTIVE_YN = ?)"
        " ORDER BY S_CUST_NM, C_CUST_ID",
        (keyword, _like_pattern(keyword), active_yn, active_yn),
    ).fetchall()


def find(conn: sqlite3.Connection, cust_id: str) -> sqlite3.Row | None:
    return conn.execute(
        f"SELECT {_CUST_COLUMNS} FROM TB_CUST_INFO WHERE C_CUST_ID = ?", (cust_id,)
    ).fetchone()


def find_by_biz_reg_no(conn: sqlite3.Connection, biz_reg_no: str) -> sqlite3.Row | None:
    return conn.execute(
        f"SELECT {_CUST_COLUMNS} FROM TB_CUST_INFO WHERE C_BIZ_REG_NO = ?", (biz_reg_no,)
    ).fetchone()


def next_cust_id(conn: sqlite3.Connection) -> str:
    """'C' + 5자리 숫자 형식의 ID 중 가장 큰 번호 다음. 형식이 다른 ID는 세지 않는다."""
    last = conn.execute(
        "SELECT MAX(CAST(substr(C_CUST_ID, 2) AS INTEGER)) FROM TB_CUST_INFO"
        " WHERE C_CUST_ID GLOB 'C[0-9][0-9][0-9][0-9][0-9]'"
    ).fetchone()[0]
    return f"C{(last or 0) + 1:05d}"


def insert(conn: sqlite3.Connection, cust_id: str, name: str, biz_reg_no: str,
           busi_area: str | None, addr: str | None, now: str) -> None:
    conn.execute(
        "INSERT INTO TB_CUST_INFO (C_CUST_ID, S_CUST_NM, C_ACTIVE_YN, C_BIZ_REG_NO, S_CUST_BUSI_AREA,"
        " S_CUST_ADDR, D_INST_DT) VALUES (?, ?, 'Y', ?, ?, ?, ?)",
        (cust_id, name, biz_reg_no, busi_area, addr, now),
    )


def update(conn: sqlite3.Connection, cust_id: str, name: str, busi_area: str | None,
           addr: str | None, active_yn: str, now: str) -> int:
    """사업자등록번호는 바꾸지 않는다. 바뀐 행 수를 반환한다."""
    cur = conn.execute(
        "UPDATE TB_CUST_INFO SET S_CUST_NM = ?, S_CUST_BUSI_AREA = ?, S_CUST_ADDR = ?, C_ACTIVE_YN = ?,"
        " D_UPD_DT = ? WHERE C_CUST_ID = ?",
        (name, busi_area, addr, active_yn, now, cust_id),
    )
    return cur.rowcount


def count_journals(conn: sqlite3.Connection, cust_id: str) -> int:
    """이 고객사로 작성한 영업일지 수 (상태와 상관없이)."""
    return conn.execute("SELECT COUNT(*) FROM TB_BUSI_REPT WHERE C_CUST_ID = ?", (cust_id,)).fetchone()[0]


def delete(conn: sqlite3.Connection, cust_id: str) -> int:
    return conn.execute("DELETE FROM TB_CUST_INFO WHERE C_CUST_ID = ?", (cust_id,)).rowcount
