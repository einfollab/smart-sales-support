"""결재 대기 목록 (REQ-07). 내가 결재자인 상신 일지를 상신한 지 오래된 것부터 표시한다."""
from flask import Blueprint, g, render_template

from app.services import journal_service
from app.ui.common import login_required

bp = Blueprint("sign", __name__)


@bp.get("/inbox")
@login_required
def index():
    return render_template("sign_inbox.html", journals=journal_service.sign_inbox(g.conn, g.user.emp_no))
