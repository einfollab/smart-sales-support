"""내 일정 목록과 상세 (REQ-S01), 등록 (REQ-S02), 삭제 (REQ-S03)."""
from flask import Blueprint, render_template

from app.ui.common import login_required

bp = Blueprint("schedule", __name__, url_prefix="/schedules")


@bp.get("/")
@login_required
def index():
    return render_template("error.html", info="아직 만들지 않은 화면입니다.")
