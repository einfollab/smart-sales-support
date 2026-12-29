"""고객사 등록 화면 (REQ-C02). 화면에서 버튼을 숨겨도 권한은 서비스가 다시 검사한다."""
from flask import Blueprint, g, render_template, request

from app.services import customer_service as service
from app.ui.common import http_status, login_required, nothing_to_show, saved

bp = Blueprint("customer", __name__, url_prefix="/customers")
# 업종 입력란에서 고를 수 있는 값. 없으면 직접 쓴다 (REQ-C02)
AREAS = ("전자부품", "정밀기계", "도소매", "유통", "식품", "건설", "정보통신")


@bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    form, error, status = request.form, None, 200
    if request.method == "POST":
        r = service.create_customer(g.conn, g.user.emp_no, form.get("name"), form.get("biz_no"), form.get("area"),
                                    form.get("addr"))
        if r.ok:
            return saved(r, "customer.new")      # 상세 화면은 섹션 13에서 만든다
        error, status = r.message, http_status(r.code)
    elif not service.can_manage(g.user):
        return nothing_to_show("팀장만 고객사를 등록할 수 있습니다.")
    return render_template("customer_new.html", form=form, error=error, limit=service, areas=AREAS), status
