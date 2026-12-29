"""여러 화면에서 함께 사용하는 함수. 디자인은 templates/_ui.html(공통 부품)과 static/style.css(디자인 표준)에 있다.

규칙: AGENTS.md 5번(폴더와 계층)의 '화면'. 업무 규칙과 권한은 처리하지 않고, 서비스가 반환한 결과(ok·code·message)만 사용한다.
"""
from collections import Counter
from functools import wraps

from flask import flash, g, redirect, render_template, url_for

# 상태 이름 → 색 (style.css 의 badge-*). 색만으로 구분하지 않고, 배지에 상태 이름을 함께 표시한다.
STATUS_COLORS = {"신규": "gray", "상신": "blue", "회수": "orange", "반려": "red", "완료": "green"}
# 결재 상태 다섯 개 밖의 상태 이름. 영업비용의 정산(060), 근태 소명 상태
EXTRA_STATUS_COLORS = {"정산": "violet", "소명요청": "orange", "소명신청": "blue", "확정": "green", "미확정": "gray"}
# 목록 위 상태 요약의 순서: 먼저 처리할 상태부터
STATUS_ORDER = ["반려", "회수", "신규", "상신", "완료"]
EXPENSE_STATUS_ORDER = ["반려", "회수", "신규", "상신", "완료", "정산"]
DILIG_STATUS_ORDER = ["반려", "소명요청", "소명신청", "미확정", "확정"]

HTTP_STATUS = {"E-INPUT": 400, "E-AUTH": 403, "E-NOTFOUND": 404, "E-STATE": 409, "E-SAVE": 500, "E-READ": 503}


def http_status(code: str | None) -> int:
    return HTTP_STATUS.get(code, 400)


def login_required(view):
    """로그인하지 않았으면 로그인 화면으로 보낸다. 권한은 서비스에서 다시 검사한다."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        return view(*args, **kwargs) if g.user else redirect(url_for("login.login"))
    return wrapped


def saved(result, endpoint: str, **values):
    """성공 메시지를 다음 화면에 한 번 표시한다. 새로고침해도 같은 요청을 다시 보내지 않는다."""
    flash(result.message)
    return redirect(url_for(endpoint, **values))


def nothing_to_show(message: str):
    """데이터가 없을 때와 권한이 없을 때 똑같이 안내한다. 다른 사원의 데이터가 있는지 알 수 없게 한다."""
    return render_template("error.html", info=message), 404


def status_class(name: str) -> str:
    return "badge-" + (STATUS_COLORS.get(name) or EXTRA_STATUS_COLORS.get(name, "gray"))


def status_counts(rows: list[dict], order: list[str]) -> list[tuple[str, int]]:
    """[(상태, 건수)] 를 정해진 순서로 반환한다. 순서에 없는 상태는 마지막에 넣는다."""
    counts = Counter(r["상태"] for r in rows)
    names = [n for n in order if counts[n]] + sorted(n for n in counts if n not in order)
    return [(n, counts[n]) for n in names]
