"""스마트영업지원시스템: 시작 파일.  실행: python -m app.main  → http://127.0.0.1:5050

모든 화면에 공통으로 적용하는 기능만 여기에 둔다: DB 연결, 로그인한 사용자, 폼 위조 방지, 오류 화면, 보안 헤더.
"""
import hmac
import logging
import os
import secrets

from flask import Flask, abort, g, render_template, request, session

from app.repository.db import connect
from app.services import auth_service
from app.services.common import ReadError
from app.ui import common, customer, journal, login, notice, schedule, sign_inbox

log = logging.getLogger(__name__)
PAGES = [login.bp, journal.bp, customer.bp, sign_inbox.bp, notice.bp, schedule.bp]


def create_app() -> Flask:
    app = Flask(__name__, template_folder="ui/templates", static_folder="ui/static")
    # 세션 쿠키에 서명하는 비밀값. 코드에 적지 않는다. 값이 없으면 실행할 때마다 새로 만들기 때문에, 다시 실행하면 다시 로그인해야 한다
    app.secret_key = os.environ.get("SSS_SECRET_KEY") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      MAX_CONTENT_LENGTH=256 * 1024, TEMPLATES_AUTO_RELOAD=True)
    for bp in PAGES:
        app.register_blueprint(bp)
    app.jinja_env.globals.update(status_class=common.status_class, status_counts=common.status_counts)

    @app.before_request
    def prepare():
        if request.endpoint == "static":
            return
        g.conn = connect()
        # 요청마다 로그인한 사원을 다시 조회한다. 퇴사나 팀장 해제가 바로 반영된다
        g.user = auth_service.find_user(g.conn, session["emp_no"]) if "emp_no" in session else None
        if request.method == "POST":        # 다른 사이트에서 보낸 폼 요청을 막는다 (폼 위조, CSRF)
            sent, mine = request.form.get("csrf", ""), session.get("csrf", "")
            if not mine or not hmac.compare_digest(sent.encode(), mine.encode()):
                abort(400)

    @app.teardown_request
    def close(_):
        if "conn" in g:
            g.conn.close()

    @app.context_processor
    def for_all_pages():
        session.setdefault("csrf", secrets.token_hex(16))
        return {"user": g.get("user"), "csrf": session["csrf"]}

    @app.after_request
    def headers(response):
        # 이 사이트의 파일만 사용하고, 다른 사이트 화면에 포함되지 않게 한다
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"     # 로그아웃한 뒤 '뒤로 가기'를 눌러도 화면이 보이지 않게 한다
        return response

    @app.errorhandler(ReadError)
    def read_error(e):                      # 조회 실패를 0건으로 표시하지 않는다
        return render_template("error.html", error=e.message), common.http_status(e.code)

    @app.errorhandler(400)
    def bad_request(_):
        return render_template("error.html", error="요청을 확인할 수 없습니다. 화면을 새로 열어 다시 시도해 주십시오."), 400

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", info="화면을 찾을 수 없습니다."), 404

    @app.errorhandler(500)
    def server_error(_):                    # 오류 원문은 터미널에만 출력하고, 화면에는 정해 둔 문구를 표시한다 (AGENTS.md 7번)
        return render_template("error.html", error="처리하지 못했습니다. 잠시 후 다시 시도해 주십시오."), 500

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("SSS_PORT", "5050")))
