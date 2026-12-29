"""고객사 목록과 상세 (REQ-C01), 등록 (REQ-C02), 수정 (REQ-C03), 삭제 (REQ-C05).
화면에서 버튼을 숨겨도 권한은 서비스가 다시 검사한다."""
from flask import Blueprint, g, render_template, request

from app.services import customer_service as service
from app.ui.common import http_status, login_required, nothing_to_show, saved

bp = Blueprint("customer", __name__, url_prefix="/customers")
# 업종 입력란에서 고를 수 있는 값. 없으면 직접 쓴다 (REQ-C02)
AREAS = ("전자부품", "정밀기계", "도소매", "유통", "식품", "건설", "정보통신")


@bp.get("/")
@login_required
def index():
    q, active = request.args.get("q", ""), request.args.get("active", "")      # 처음에는 전체를 표시한다
    return render_template("customer_list.html", rows=service.customers(g.conn, g.user.emp_no, q, active or None),
                           q=q, active=active, manager=service.can_manage(g.user))


@bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    form, error, status = request.form, None, 200
    if request.method == "POST":
        r = service.create_customer(g.conn, g.user.emp_no, form.get("name"), form.get("biz_no"), form.get("area"),
                                    form.get("addr"))
        if r.ok:
            return saved(r, "customer.detail", cust_id=r.cust_id)
        error, status = r.message, http_status(r.code)
    elif not service.can_manage(g.user):
        return nothing_to_show("팀장만 고객사를 등록할 수 있습니다.")
    return render_template("customer_new.html", form=form, error=error, limit=service, areas=AREAS), status


@bp.get("/<cust_id>")
@login_required
def detail(cust_id):
    return _detail(cust_id)


def _detail(cust_id, failed=None, opened=None):
    """opened: 저장에 실패한 폼. 그 폼을 펼치고 입력한 값을 남겨 둔다."""
    d = service.customer_detail(g.conn, cust_id, g.user.emp_no)
    if d is None:
        return nothing_to_show("고객사를 찾을 수 없습니다.")
    page = render_template("customer_detail.html", d=d, manager=service.can_manage(g.user), opened=opened,
                           form=request.form, limit=service, areas=AREAS, error=failed and failed.message)
    return page, http_status(failed.code) if failed else 200


@bp.post("/<cust_id>")
@login_required
def update(cust_id):
    form = request.form
    r = service.update_customer(g.conn, cust_id, g.user.emp_no, form.get("name"), form.get("area"), form.get("addr"),
                                form.get("active"))
    return saved(r, "customer.detail", cust_id=cust_id) if r.ok else _detail(cust_id, r, "edit")


@bp.post("/<cust_id>/delete")
@login_required
def delete(cust_id):
    r = service.delete_customer(g.conn, cust_id, g.user.emp_no)
    return saved(r, "customer.index") if r.ok else _detail(cust_id, r)
