"""영업일지 화면의 기본 틀."""
from flask import Blueprint, g, render_template
from app.ui.common import login_required
bp = Blueprint("journal", __name__)

@bp.get("/")
@login_required
def index():
    return render_template("journal_placeholder.html")
