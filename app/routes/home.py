from flask import Blueprint, redirect, url_for
from flask_login import current_user

bp = Blueprint("home", __name__)

@bp.route("/", strict_slashes=False)
def index():
    # 已登入就去 dashboard，沒登入就去 login
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))
