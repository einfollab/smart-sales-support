"""로그인 화면 테스트."""
from tests.web import 화면


def test_로그인_화면에서_사번과_비밀번호를_확인한다(db_path):
    w = 화면().연다("/login").누른다("LG-03", emp_no="E0001", password="0000")
    assert w.오류 == ["사번 또는 비밀번호가 맞지 않습니다."]
    assert w.누른다("LG-03", password="1234").path == "/"


def test_로그인하면_세션에_사용자가_남는다(db_path):
    w = 화면("E0010")
    assert w.path == "/" and "박팀장 (E0010, 팀장)" in w.html
    assert "박팀장" in w.연다("/customers/").html                # 다른 화면을 열어도 그대로


def test_로그인하지_않으면_어느_주소를_넣어도_로그인_화면이다(db_path):
    w = 화면()
    주소들 = ["/"]
    주소들 += ["/customers/new"]
    주소들 += ["/customers/", "/customers/C00001"]
    주소들 += ["/journals/new", "/journals/R000000001"]
    주소들 += ["/inbox"]
    for 주소 in 주소들:
        assert w.연다(주소).path == "/login", 주소


def test_로그아웃하면_다시_열_수_없다(db_path):
    w = 화면("E0001")
    form, = w.root.all("form", action="/logout")
    w.client.post("/logout", data={"csrf": form.all("input")[0].attrs["value"]})
    assert w.연다("/").path == "/login"


def test_퇴사_처리된_사원은_로그인한_상태에서도_바로_차단된다(conn):
    w = 화면("E0001")
    conn.execute("UPDATE TB_EMP SET C_ACTIVE_YN = 'N' WHERE C_EMP_NO = 'E0001'")
    assert w.연다("/").path == "/login"


def test_팀장에게만_결재_대기_메뉴가_보인다(db_path):
    assert "/inbox" in [a.attrs["href"] for a in 화면("E0010").root.all("a")]
    assert "/inbox" not in [a.attrs["href"] for a in 화면("E0001").root.all("a")]
