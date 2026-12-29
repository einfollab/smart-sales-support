"""일정관리 화면 테스트 (브라우저 없이. 도구는 tests/web.py). 기준: docs/approved/일정관리-v1.md

사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
from tests.web import 화면

먼_날짜 = "2099-01-15"      # 언제 실행해도 지난 날짜가 되지 않는다


def test_등록하면_목록에_나오고_상세에서_삭제한다(conn):
    w = 화면("E0001").연다("/schedules/")
    assert w.안내 == ["등록된 일정이 없습니다."] and {"SL-01", "SL-03"} <= w.항목
    w.연다("/schedules/new").누른다("SN-04", date=먼_날짜, time="09:30", title="<b>방문</b>")
    assert w.성공 == ["일정을 등록했습니다."]
    행, = w.표("SL-02")
    assert (행["날짜"], 행["시각"], 행["제목"]) == (먼_날짜, "09:30", "<b>방문</b>")
    w.연다(f"/schedules/{행['일정ID']}")
    assert ("제목", "<b>방문</b>") in w.글
    w.누른다("SD-02")
    assert w.성공 == ["일정을 삭제했습니다."] and "SL-03" in w.항목


def test_다른_사람의_일정은_열_수_없다(conn):
    w = 화면("E0001").연다("/schedules/new").누른다("SN-04", date=먼_날짜, time="09:30", title="방문")
    번호 = w.표("SL-02")[0]["일정ID"]
    팀장 = 화면("E0010").연다(f"/schedules/{번호}")
    assert 팀장.status == 404 and 팀장.안내 == ["일정을 찾을 수 없습니다."]


def test_잘못_입력하면_문구가_나오고_입력한_값이_남는다(conn):
    w = 화면("E0001").연다("/schedules/new").누른다("SN-04", date="2099/01/15", time="09:30", title="방문")
    assert w.오류 == ["날짜는 2027-01-15, 시각은 09:30처럼 입력해 주십시오."]
    assert w.root.all("input", name="date")[0].attrs["value"] == "2099/01/15"
