from flask import Blueprint, render_template
from flask_login import login_required
from app import mongo
bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.route("/")
@login_required
def index():
    # 先用假資料，後面接 MongoDB 統計
    stats = {
        "total_tasks": mongo.db.tasks.count_documents({}),
        "done_tasks": mongo.db.tasks.count_documents({"status": "done"}),
        "pending_tasks": mongo.db.tasks.count_documents({"status": {"$in": ["pending", "doing"]}}),
        "alarm_count": mongo.db.alarms.count_documents({"is_active": True, "ack": False}),
    }
    return render_template("dashboard.html", stats=stats)
