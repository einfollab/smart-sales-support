"""공지사항 화면 테스트 (브라우저 없이. 도구는 tests/web.py). 기준: docs/approved/공지사항-v1.md

사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
from tests.web import 화면


def test_팀장이_등록하고_사원이_읽는다(conn):
    w = 화면("E0010").연다("/notices/")
    assert w.안내 == ["등록된 공지가 없습니다."] and {"NL-01", "NL-03"} <= w.항목
    w.연다("/notices/new").누른다("NN-03", title="점검 안내", content="<b>1월 20일</b>")
    assert w.성공 == ["공지를 등록했습니다."] and {"ND-01", "ND-02", "ND-03"} <= w.항목
    사원 = 화면("E0001").연다("/notices/")
    assert [r["제목"] for r in 사원.표("NL-02")] == ["점검 안내"] and "NL-01" not in 사원.항목
    사원.연다(w.path)
    assert ("내용", "<b>1월 20일</b>") in 사원.글 and "ND-03" not in 사원.항목


def test_사원에게는_등록_폼이_없다(conn):
    w = 화면("E0001").연다("/notices/new")
    assert w.안내 == ["팀장만 공지를 등록할 수 있습니다."] and "NN-03" not in w.항목


def test_잘못_입력하면_문구가_나오고_입력한_값이_남는다(conn):
    w = 화면("E0010").연다("/notices/new").누른다("NN-03", title="점검 안내", content="")
    assert w.오류 == ["제목과 내용을 입력해 주십시오."]
    assert w.root.all("input", name="title")[0].attrs["value"] == "점검 안내"


def test_삭제하면_목록으로_이동한다(conn):
    w = 화면("E0010").연다("/notices/new").누른다("NN-03", title="점검 안내", content="내용").누른다("ND-03")
    assert w.성공 == ["공지를 삭제했습니다."] and "NL-03" in w.항목
