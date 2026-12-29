"""고객사 등록 화면 테스트 (브라우저 없이. 도구는 tests/web.py). 기준: docs/approved/고객사관리-v1.md의 REQ-C02

업무 규칙은 test_reqC02_create.py에서 확인한다. 여기서는 화면이 규칙의 결과를 맞게 보여 주는지 확인한다.
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
from tests.helpers import 고객사_건수
from tests.web import 화면


def test_등록_팀장이_저장하면_성공_문구가_나오고_한_건이_저장된다(conn, db_path):
    w = 화면("E0010").연다("/customers/new").누른다("CN-05", name="새빛상사", biz_no="1234567890")
    assert w.성공 == ["고객사를 등록했습니다."]
    assert 고객사_건수(db_path) == 1


def test_등록_번호가_잘못되면_문구를_보이고_저장하지_않는다(conn, db_path):
    w = 화면("E0010").연다("/customers/new").누른다("CN-05", name="새빛상사", biz_no="123-45-678")
    assert w.오류 == ["사업자등록번호는 숫자 10자리로 입력해 주십시오."]
    assert 고객사_건수(db_path) == 0


def test_등록_사원에게는_등록_폼이_없다(conn):
    w = 화면("E0001").연다("/customers/new")
    assert w.안내 == ["팀장만 고객사를 등록할 수 있습니다."]
    assert "CN-05" not in w.항목


def test_등록_사원이_요청을_직접_보내도_거부된다(conn, db_path):
    w = 화면("E0001")
    csrf = w.root.all("input", name="csrf")[0].attrs["value"]
    r = w.client.post("/customers/new", data={"csrf": csrf, "name": "새빛상사", "biz_no": "1234567890"})
    assert r.status_code == 403 and 고객사_건수(db_path) == 0
