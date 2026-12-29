"""고객사(TB_CUST_INFO) 읽기와 쓰기. 업무 판단은 하지 않는다."""
import sqlite3

_CUST_COLUMNS = ("C_CUST_ID, S_CUST_NM, C_BIZ_REG_NO, S_CUST_BUSI_AREA, S_CUST_ADDR, C_ACTIVE_YN,"
                 " D_INST_DT, D_UPD_DT")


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
