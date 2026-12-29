"""화면이 디자인 표준(docs/design/디자인표준.md)을 지키는지 검사한다."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app/ui/static/style.css").read_text(encoding="utf-8")
PAGES = sorted((ROOT / "app/ui/templates").glob("*.html"))


@pytest.mark.parametrize("page", PAGES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_표준에_있는_디자인만_사용한다(page):
    html = re.sub(r"\{#.*?#\}|\{\{.*?\}\}|\{%.*?%\}", "", page.read_text(encoding="utf-8"), flags=re.S)
    known = set(re.findall(r"\.([a-z][\w-]*)", CSS))
    used = {c for v in re.findall(r'class="([^"]*)"', html) for c in v.split()}
    assert used - known - {"icon-"} == set()
    assert not re.search(r'\sstyle\s*=|<style', html), "style 을 직접 쓰지 않는다"


def test_상태_색은_모두_표준에_있다():
    from app.ui.common import EXTRA_STATUS_COLORS, STATUS_COLORS
    for color in {*STATUS_COLORS.values(), *EXTRA_STATUS_COLORS.values()}:
        assert f".badge-{color}{{" in CSS


def test_색_값은_이름을_정하는_곳에만_있다():
    body = CSS.split("}", 1)[1]
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", body) == []
