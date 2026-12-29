"""공지사항 목록과 상세 (REQ-N01), 등록 (REQ-N02), 삭제 (REQ-N03)."""
from flask import Blueprint, render_template

from app.ui.common import login_required

bp = Blueprint("notice", __name__, url_prefix="/notices")


@bp.get("/")
@login_required
def index():
    return render_template("error.html", info="아직 만들지 않은 화면입니다.")
