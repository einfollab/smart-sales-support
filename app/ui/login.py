"""교육용 로그인·로그아웃. 실제 인증 기능이 아니다."""
from flask import Blueprint, g, redirect, render_template, request, session, url_for

from app.services import auth_service

bp = Blueprint("login", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    emp_no, error = request.form.get("emp_no", ""), None
    if request.method == "POST":
        user = auth_service.login(g.conn, emp_no, request.form.get("password", ""))
        if user:
            session.clear()                 # 이전 사용자의 세션을 지운다
            session["emp_no"] = user.emp_no
            return redirect(url_for("journal.index"))
        error = "사번 또는 비밀번호가 맞지 않습니다."
    return render_template("login.html", emp_no=emp_no, error=error)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login.login"))
