"""영업일지 목록, 작성, 상세, 수정, 삭제 (REQ-01, 03, 04, 12)와 상신, 회수, 결재, 반려 (REQ-05, 06, 07, 08).
작성자와 그 일지의 결재자가 상세를 연다. 버튼을 표시할지는 서비스의 can_* 함수로 확인한다."""
from flask import Blueprint, abort, g, render_template, request

from app.services import journal_service as service
from app.ui.common import STATUS_ORDER, http_status, login_required, nothing_to_show, saved

bp = Blueprint("journal", __name__)
ACTIONS = {"submit": service.submit, "withdraw": service.withdraw, "approve": service.approve}


@bp.get("/")
@login_required
def index():
    me = g.user.emp_no
    return render_template("journal_list.html", rows=service.my_journals(g.conn, me), order=STATUS_ORDER,
                           team_rows=service.team_journals(g.conn, me))       # 본부장이 아니면 None


@bp.route("/journals/new", methods=["GET", "POST"])
@login_required
def new():
    error, status = None, 200
    if request.method == "POST":
        r = service.create(g.conn, g.user.emp_no, request.form.get("cust_id"), request.form.get("title"),
                           request.form.get("content"))
        if r.ok:
            return saved(r, "journal.detail", journal_id=r.journal_id)
        error, status = r.message, http_status(r.code)
    customers = service.active_customers(g.conn)      # 조회에 실패하면 ReadError. 빈 선택 상자를 표시하지 않는다
    return render_template("journal_new.html", customers=customers, form=request.form, error=error), status


@bp.get("/journals/<journal_id>")
@login_required
def detail(journal_id):
    return _detail(journal_id)


def _detail(journal_id, failed=None, editing=False):
    """editing: 수정에 실패했을 때. 수정 폼을 펼치고 입력한 값을 남겨 둔다."""
    d = service.journal_detail(g.conn, journal_id, g.user.emp_no)
    if d is None:
        return nothing_to_show("일지를 찾을 수 없습니다.")
    me = g.user.emp_no
    can = {"edit": service.can_edit(d, me), "delete": service.can_delete(d, me),
           "submit": service.can_submit(d, me), "withdraw": service.can_withdraw(d, me),
           "approve": service.can_approve(d, me), "reject": service.can_reject(d, me)}
    page = render_template("journal_detail.html", d=d, can=can, journal_id=journal_id, form=request.form,
                           editing=editing, reason_max=service.REASON_MAX, error=failed and failed.message)
    return page, http_status(failed.code) if failed else 200


@bp.post("/journals/<journal_id>/<action>")
@login_required
def act(journal_id, action):
    me, form = g.user.emp_no, request.form
    if action == "delete":
        r = service.delete(g.conn, journal_id, me)
        return saved(r, "journal.index") if r.ok else _detail(journal_id, r)
    if action == "edit":
        r = service.edit(g.conn, journal_id, me, form.get("title"), form.get("content"))
    elif action == "reject":
        r = service.reject(g.conn, journal_id, me, form.get("reason"))
    elif action in ACTIONS:
        r = ACTIONS[action](g.conn, journal_id, me)
    else:
        abort(404)
    return saved(r, "journal.detail", journal_id=journal_id) if r.ok else _detail(journal_id, r, action == "edit")
