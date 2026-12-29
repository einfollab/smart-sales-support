"""화면 규칙(AGENTS.md 5번(폴더와 계층)의 '화면')과 화면 공통 부품(app/ui/templates/_ui.html)을 검사한다.

기준: AGENTS.md 5번(폴더와 계층)의 '화면', docs/design/디자인표준.md
규칙 파일은 AI가 지키지 않을 수 있으므로, 이 테스트로 다시 확인한다.
  - 페이지는 알림·제목·표를 직접 만들지 않고 부품을 쓴다.
  - 어느 화면도 사용자가 쓴 글을 HTML 로 해석하게 만들지 않는다 (|safe, Markup, autoescape false).
사람이 확정한 파일이다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import re
from pathlib import Path

import pytest

from app.main import create_app
from app.ui import common

UI = Path(__file__).resolve().parent.parent / "app" / "ui"
PAGES = sorted(p for p in (UI / "templates").glob("*.html") if p.name not in {"_ui.html", "base.html"})
USE_COMPONENT_INSTEAD = {r'class="notice': "ui.notice", r"<h1": "{% block title %}", r"<table": "ui.table",
                         r'class="badge': "ui.badge", r'class="usertext': "ui.user_text"}


# ── 규칙 검사 ─────────────────────────────────────────
@pytest.mark.parametrize("page", PAGES, ids=[p.name for p in PAGES])
def test_페이지는_알림과_제목을_직접_만들지_않고_부품을_쓴다(page):
    html = page.read_text(encoding="utf-8")
    assert html.startswith('{% extends "base.html" %}{% import "_ui.html" as ui with context %}')
    assert [f"{pattern} → {use}" for pattern, use in USE_COMPONENT_INSTEAD.items() if re.search(pattern, html)] == []


def test_화면_파일은_사용자_글을_HTML로_해석하게_만들지_않는다():
    problems = []
    for f in [*UI.rglob("*.html"), *UI.glob("*.py"), UI.parent / "main.py"]:
        text = re.sub(r"\{#.*?#\}", "", f.read_text(encoding="utf-8"), flags=re.S)       # 설명은 뺀다
        for bad in (r"\|\s*safe", r"\bMarkup\b", r"autoescape", r"render_template_string", r"<script", r"\son\w+="):
            if re.search(bad, text):
                problems.append(f"{f.name}: {bad}")
    assert problems == []


def test_보내는_폼에는_모두_위조_방지_값이_있다():
    problems = []
    for f in (UI / "templates").glob("*.html"):
        for form in re.findall(r'<form method="post".*?</form>', f.read_text(encoding="utf-8"), flags=re.S):
            if "csrf_field()" not in form:
                problems.append(f"{f.name}: {form[:60]}")
    assert problems == []


# ── 부품 테스트 (부품만 따로 실행) ───────────────────────
def 부품(글, **값):
    """부품 하나만 그려 본다 (DB 없이)."""
    from tests.web import _Tree
    app = create_app()
    with app.test_request_context("/"):
        from flask import g
        g.user = None
        html = app.jinja_env.from_string('{% import "_ui.html" as ui with context %}' + 글).render(csrf="x", **값)
    return _Tree(html).root


def test_부품_처리_결과는_성공은_success_실패는_error로_보인다():
    ok, = 부품('{{ ui.notice("영업일지를 저장했습니다.", "ok") }}').all("p")
    bad, = 부품('{{ ui.notice("상신 상태의 일지만 회수할 수 있습니다.", "error") }}').all("p")
    assert (ok.attrs["class"], ok.attrs["role"], ok.text) == ("notice ok", "status", "영업일지를 저장했습니다.")
    assert (bad.attrs["class"], bad.attrs["role"]) == ("notice error", "alert")


def test_부품_맡겨_둔_결과는_한_번만_보인다(conn):
    from tests.helpers import 일지를_만든다
    from tests.web import 화면
    jid = 일지를_만든다(conn, "E0001", "010")
    w = 화면("E0001").연다(f"/journals/{jid}").누른다("JD-05")
    assert w.성공 == ["상신했습니다."]
    assert w.연다(f"/journals/{jid}").성공 == []                    # 다시 열면 사라진다


def test_부품_조회_오류는_문구를_보이고_화면을_멈춘다(db_path):
    from app.services.common import ReadError
    app = create_app()

    @app.get("/_test")
    def broken():
        raise ReadError("E-READ", "목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오.")

    r = app.test_client().get("/_test")
    assert r.status_code == 503 and "목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오." in r.text


def test_부품_빈_목록은_안내와_행동_버튼을_보인다(db_path):
    from tests.web import 화면
    w = 화면("E0001").연다("/")
    assert w.안내 == ["작성한 영업일지가 없습니다."]
    link, = w.root.all("a", **{"data-item": "JL-01"})
    assert w.연다(link.attrs["href"]).path == "/journals/new"


def test_부품_사용자_글은_서식_없이_글자_그대로_보인다():
    글 = "<b>긴급</b> <a href='http://evil.example'>재로그인</a>"
    root = 부품('{{ ui.user_text("제목", v) }}{{ ui.user_text("내용", None, empty="(제목 없음)") }}', v=글)
    assert [n.text for n in root.all(cls="usertext")] == [글, "(제목 없음)"]
    assert root.all("a") == [] and root.all("b") == []


def test_부품_상태는_색과_글자로_보이고_목록_위에_반려가_먼저_나온다():
    rows = [{"일지ID": "R1", "상태": "상신"}, {"일지ID": "R2", "상태": "반려"}, {"일지ID": "R3", "상태": "상신"}]
    root = 부품('{{ ui.badge("반려") }}{{ ui.status_summary(rows, order) }}', rows=rows, order=common.STATUS_ORDER)
    assert [(n.text, n.attrs["class"]) for n in root.all("span")] == [
        ("반려", "badge badge-red"), ("반려 1", "badge badge-red"), ("상신 2", "badge badge-blue")]      # 시안 B


def test_부품_다섯_상태_모두_색이_정해져_있다():
    assert set(common.STATUS_COLORS) == {"신규", "상신", "회수", "반려", "완료"}


def test_부품_일반_목록_표는_상태_요약_없이_표만_보인다():
    """고객사 목록·직원 목록."""
    root = 부품('{{ ui.table(rows, "T") }}', rows=[{"고객사ID": "C00001", "고객사명": "한빛전자", "사용": "사용 중"}])
    assert len(root.all("table")) == 1 and root.all("span") == [] and root.all("a") == []


def test_부품_일반_목록_표도_행_순서를_받은_그대로_보인다():
    # 회귀 ③: 오래된 것 → 최근 것 순서로 준다. 최근 것부터 준 데이터는 부품이 날짜로 다시 정렬해도 잡지 못했다
    rows = [{"일지ID": "R1", "상신일시": "2026-09-01 10:00:00"}, {"일지ID": "R2", "상신일시": "2026-09-02 10:00:00"}]
    assert [tr.all("td")[0].text for tr in 부품('{{ ui.table(rows, "T") }}', rows=rows).all("tr")[1:]] == ["R1", "R2"]
