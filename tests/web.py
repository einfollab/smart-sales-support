"""화면 테스트 도구. 브라우저 없이 화면을 열고, 입력란을 채우고, 버튼을 누른다 (Flask 테스트 도구와 표준 라이브러리 사용).

    w = 화면("E0001").연다("/journals/new")
    w.누른다("JN-04", cust_id="C00001", content="면담")     # 버튼은 항목 번호(data-item)로 찾는다
화면에 없는 버튼을 누르거나 없는 입력란을 채우면 테스트가 실패한다. 화면과 주소가 올바르게 연결되었는지도 확인할 수 있다.
"""
from html.parser import HTMLParser

from app.main import create_app

VOID = {"meta", "link", "input", "br", "hr", "img"}


class Node:
    def __init__(self, tag="", attrs=(), parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def walk(self):
        for c in self.children:
            if isinstance(c, Node):
                yield c
                yield from c.walk()

    @property
    def text(self):
        return "".join(c if isinstance(c, str) else c.text for c in self.children)

    def all(self, tag=None, cls=None, **attrs):
        return [n for n in self.walk() if (tag is None or n.tag == tag)
                and (cls is None or cls in n.attrs.get("class", "").split())
                and all(n.attrs.get(k) == v for k, v in attrs.items())]


class _Tree(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.root = self.now = Node()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.now)
        self.now.children.append(n)
        if tag not in VOID:
            self.now = n

    def handle_endtag(self, tag):
        if tag not in VOID:
            assert self.now.tag == tag, f"HTML 태그의 짝이 맞지 않는다: <{self.now.tag}> 안에서 </{tag}>"
            self.now = self.now.parent

    def handle_data(self, data):
        self.now.children.append(data)


class 화면:
    def __init__(self, 사번=None):
        self.client = create_app().test_client()
        if 사번:
            self.연다("/login").누른다("LG-03", emp_no=사번, password="1234")

    def _read(self, r):
        self.status, self.html, self.path = r.status_code, r.get_data(as_text=True), r.request.path
        self.root = _Tree(self.html).root
        return self

    def 연다(self, 주소):
        return self._read(self.client.get(주소, follow_redirects=True))

    def 누른다(self, 항목, 행=None, **값):
        """화면에 있는 값에 전달받은 값(입력란 이름=내용)을 더해 폼을 보낸다. 행: 같은 버튼이 여러 개일 때 사용하는 data-row 값."""
        buttons = [b for b in self.root.all("button", **{"data-item": 항목}) if 행 is None or _행(b) == 행]
        assert len(buttons) == 1, f"버튼 {항목} 이 {len(buttons)}개"
        form = buttons[0]
        while form.tag != "form":
            form = form.parent
        data = {}
        for n in form.walk():
            name = n.attrs.get("name")
            if not name:
                continue
            if n.tag == "textarea":
                data[name] = n.text
            elif n.tag == "select":
                options = n.all("option")
                data[name] = next((o for o in options if "selected" in o.attrs), options[0]).attrs.get("value", "")
            elif n.attrs.get("type") == "radio":
                data.setdefault(name, None)
                if "checked" in n.attrs:
                    data[name] = n.attrs["value"]
            else:
                data[name] = n.attrs.get("value", "")
        assert set(값) <= set(data), f"폼에 없는 입력란: {set(값) - set(data)}"
        data = {k: v for k, v in {**data, **값}.items() if v is not None}
        url = form.attrs.get("action", self.path)
        if form.attrs.get("method") == "post":
            return self._read(self.client.post(url, data=data, follow_redirects=True))
        return self._read(self.client.get(url, query_string=data, follow_redirects=True))

    # ── 화면에 보이는 것 ──
    @property
    def 항목(self):
        return {n.attrs["data-item"] for n in self.root.walk() if "data-item" in n.attrs}

    @property
    def 오류(self):
        return [n.text for n in self.root.all("p", "notice") if "error" in n.attrs["class"].split()]

    @property
    def 성공(self):
        return [n.text for n in self.root.all("p", "notice") if "ok" in n.attrs["class"].split()]

    @property
    def 안내(self):
        return [n.text for n in self.root.all("p", "notice") if n.attrs["class"].split() == ["notice"]]

    @property
    def 설명(self):
        return [n.text for n in self.root.all("p", "note")]

    @property
    def 글(self):
        """사용자가 입력한 글 [(이름, 내용)] 을 화면에 나온 순서대로 반환한다."""
        return list(zip([n.text for n in self.root.all(cls="name")], [n.text for n in self.root.all(cls="usertext")],
                        strict=True))

    @property
    def 배지(self):
        return [(n.text, next(c for c in n.attrs["class"].split() if c != "badge")) for n in self.root.all("span", "badge")]

    @property
    def 요약(self):
        return [n.text for n in self.root.all("dd")]

    @property
    def 소제목(self):
        return [n.text for n in self.root.all("h2")]

    def 표(self, 항목):
        table, = self.root.all("table", **{"data-item": 항목})
        head = [th.text for th in table.all("th")]
        return [dict(zip(head, [td.text for td in tr.all("td")], strict=True)) for tr in table.all("tbody")[0].all("tr")]

    def 이름표(self, 칸):
        """입력란(name)의 이름표."""
        field, = [n for n in self.root.walk() if n.attrs.get("name") == 칸]
        label, = self.root.all("label", **{"for": field.attrs["id"]})
        return label.text


def _행(node):
    while node is not None:
        if "data-row" in node.attrs:
            return node.attrs["data-row"]
        node = node.parent
    return None
