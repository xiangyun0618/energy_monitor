from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint("devices", __name__, url_prefix="/devices")


@bp.route("/", strict_slashes=False)
@login_required
def index():
    return render_template("devices.html")
