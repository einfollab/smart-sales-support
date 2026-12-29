"""화면 시나리오. 사용자가 하는 순서 그대로 브라우저에서 해 본다.

- 기대 결과는 승인된 명세에서 가져온다. 현재 앱의 실행 결과를 보고 적지 않는다.
- 화면 요소는 목업에서 정한 항목 번호(data-item)로 찾는다.
- 화면에 표시된 문구와 DB에 저장된 값을 함께 확인한다. 엉뚱한 이유로 통과하지 않게.
이 파일은 사람이 확정한다. 화면이 바뀌면 '찾는 방법'만 수정한다.
"""
from playwright.sync_api import expect

from tests.helpers import 다시_읽은_상태, 다시_읽은_일지, 이력_사유, 일지_건수


def 항목(page, 번호):
    return page.locator(f'[data-item="{번호}"]')


def 메뉴(page, 이름):
    page.locator("header").get_by_role("link", name=이름, exact=True).click()


def 로그인(page, 사번):
    page.goto("/login")
    항목(page, "LG-01").fill(사번)
    항목(page, "LG-02").fill("1234")
    항목(page, "LG-03").click()
    expect(page.locator("header")).to_contain_text(사번)


def 로그아웃(page):
    page.get_by_role("button", name="로그아웃").click()
    expect(항목(page, "LG-01")).to_be_visible()


def 일지를_작성한다(page, 내용="신제품 견적 상담"):
    메뉴(page, "영업일지 작성")
    항목(page, "JN-01").select_option(label="테스트상사01")
    항목(page, "JN-03").fill(내용)
    항목(page, "JN-04").click()


def 번호(page):
    return page.url.rsplit("/", 1)[1]


def test_SC_01_반려된_일지를_수정해서_다시_상신하고_결재받는다(page, db):
    """REQ-03, REQ-04, REQ-05, REQ-07, REQ-08"""
    사유 = "견적 금액을 적어 주십시오."
    로그인(page, "E0001")
    일지를_작성한다(page)
    jid = 번호(page)
    항목(page, "JD-05").click()
    expect(항목(page, "JD-01")).to_have_text("상신")
    로그아웃(page)

    로그인(page, "E0010")
    메뉴(page, "결재 대기")
    항목(page, "SI-01").get_by_role("link").click()
    항목(page, "JD-08").fill(사유)
    항목(page, "JD-09").click()
    expect(항목(page, "JD-01")).to_have_text("반려")
    assert (다시_읽은_상태(db, jid), 이력_사유(db, jid)[-1]) == ("040", 사유)
    로그아웃(page)

    로그인(page, "E0001")
    항목(page, "JL-02").get_by_role("link").click()
    expect(항목(page, "JD-10")).to_contain_text(사유)
    page.get_by_text("일지 수정하기").click()                    # 접혀 있는 수정 칸을 연다
    항목(page, "JD-12").fill("신제품 견적 상담. 견적 금액 300만 원")
    항목(page, "JD-13").click()
    항목(page, "JD-05").click()
    expect(항목(page, "JD-01")).to_have_text("상신")
    로그아웃(page)

    로그인(page, "E0010")
    메뉴(page, "결재 대기")
    항목(page, "SI-01").get_by_role("link").click()
    항목(page, "JD-07").click()
    expect(항목(page, "JD-01")).to_have_text("완료")
    저장된_일지 = 다시_읽은_일지(db, jid)
    assert 저장된_일지["C_SIGN_STAT_CD"] == "050"
    assert 저장된_일지["S_BUSI_REPT"] == "신제품 견적 상담. 견적 금액 300만 원"


def test_SC_02_내용을_비우고_저장하면_저장되지_않는다(page, db):
    """REQ-03"""
    로그인(page, "E0001")
    일지를_작성한다(page, 내용="")
    expect(page.get_by_role("alert")).to_have_text("내용을 입력해 주십시오.")
    assert 일지_건수(db) == 0
