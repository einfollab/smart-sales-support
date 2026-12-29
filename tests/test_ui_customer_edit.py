"""고객사 수정과 삭제 화면 테스트 (브라우저 없이. 도구는 tests/web.py).

기준: docs/approved/고객사관리-v1.md의 REQ-C03, REQ-C05
업무 규칙 자체는 test_reqC03_update.py, test_reqC05_delete.py 가 본다.
여기서는 버튼이 맞는 서비스 함수를 부르는지, 안내 문구가 화면에 나오는지 본다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
from tests.helpers import 고객사_건수, 다시_읽은_고객사, 번호_있는_고객사를_만든다, 일지를_만든다
from tests.web import 화면


# ── 수정 ───────────────────────────────────────────────
def test_수정_팀장이_사용_중지로_수정한다(conn, db_path):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    w = 화면("E0010").연다("/customers/C00001").누른다("CE-05", active="N")
    assert w.성공 == ["고객사 정보를 수정했습니다."]
    row = 다시_읽은_고객사(db_path, "C00001")
    assert (row["C_ACTIVE_YN"], row["S_CUST_NM"]) == ("N", "한빛전자")


def test_수정_폼의_고객사명은_글자_그대로_보인다(conn):
    이름 = "<a href='http://evil.example'>긴급 재로그인</a>"
    번호_있는_고객사를_만든다(conn, "C00001", 이름, "1111111111")
    w = 화면("E0010").연다("/customers/C00001")
    assert w.html.count("<a href='http://evil") == 0
    assert w.root.all("input", **{"data-item": "CE-01"})[0].attrs["value"] == 이름


# ── 삭제 ───────────────────────────────────────────────
def test_삭제_팀장이_삭제하면_목록으로_이동한다(conn, db_path):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    w = 화면("E0010").연다("/customers/C00001").누른다("CD-05")
    assert w.성공 == ["고객사를 삭제했습니다."] and w.path == "/customers/"
    assert 고객사_건수(db_path) == 0


def test_삭제_일지가_있으면_문구를_보이고_상세에_머문다(conn):
    번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
    일지를_만든다(conn, "E0001", "010", 고객사="C00001")
    w = 화면("E0010").연다("/customers/C00001").누른다("CD-05")
    assert w.오류 == ["영업일지가 있는 고객사는 삭제할 수 없습니다. 사용 중지로 바꿔 주십시오."]
    assert "CD-05" in w.항목
