"""화면 항목 정리(docs/mockup/화면-항목-정의.md)에 적은 항목이 실제 화면에 모두 있는지 확인한다."""
import re
from pathlib import Path

import pytest

from tests.helpers import 번호_있는_고객사를_만든다, 일지를_만든다
from tests.web import 화면

항목_정리 = Path(__file__).resolve().parent.parent / "docs" / "mockup" / "화면-항목-정의.md"


def 적어_둔_항목(*화면_번호):
    """표의 첫 칸에서 그 화면의 항목 번호를 모은다."""
    번호 = re.findall(r"^\| ([A-Z]{2}-\d{2}) \|", 항목_정리.read_text(encoding="utf-8"), re.M)
    return [n for n in 번호 if n[:2] in 화면_번호]


def 화면에_있는_항목(conn, 이름):
    """실제 화면을 열어 항목 번호를 모은다. 상태나 사람에 따라 달라지는 화면은 여러 번 연다."""
    사원, 팀장 = 화면("E0001"), 화면("E0010")
    if 이름 == "고객사 등록":
        return 팀장.연다("/customers/new").항목
    if 이름 == "고객사 관리":
        빈_목록 = 팀장.연다("/customers/").항목
        번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
        return 빈_목록 | 팀장.연다("/customers/").항목
    if 이름 == "고객사 정보":
        번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
        return 팀장.연다("/customers/C00001").항목
    if 이름 == "영업일지 작성":
        번호_있는_고객사를_만든다(conn, "C00001", "한빛전자", "1111111111")
        return 사원.연다("/journals/new").항목
    if 이름 == "내 영업일지":
        빈_목록 = 사원.연다("/").항목
        일지를_만든다(conn, "E0001", "010")
        return 빈_목록 | 사원.연다("/").항목
    if 이름 == "영업일지 상세":
        주소 = f"/journals/{일지를_만든다(conn, 'E0001', '010')}"
        신규 = 사원.연다(주소).항목
        상신 = 사원.누른다("JD-05").항목                              # 상신하면 결재 이력(JD-10)도 생긴다
        return 신규 | 상신 | 팀장.연다(주소).항목
    if 이름 == "결재 대기":
        빈_목록 = 팀장.연다("/inbox").항목
        일지를_만든다(conn, "E0001", "020", 결재자="E0010")
        return 빈_목록 | 팀장.연다("/inbox").항목
    raise AssertionError(f"확인할 화면이 없다: {이름}")


@pytest.mark.parametrize("이름, 화면_번호", [
    ("고객사 등록", "CN"),
    ("고객사 관리", "CL"), ("고객사 정보", "CD CE"),
    ("영업일지 작성", "JN"), ("내 영업일지", "JL"),
    ("영업일지 상세", "JD"), ("결재 대기", "SI"),
])
def test_적어_둔_모든_항목이_실제_화면에_있다(conn, 이름, 화면_번호):
    적은_것, 실제 = 적어_둔_항목(*화면_번호.split()), 화면에_있는_항목(conn, 이름)
    assert 적은_것 and [n for n in 적은_것 if n not in 실제] == []
