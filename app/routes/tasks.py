from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required
from bson import ObjectId
from datetime import datetime
from app import mongo

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


@bp.route("/", strict_slashes=False)
@login_required
def index():
    # 先全部列出（之後再加篩選）
    tasks = list(mongo.db.tasks.find().sort("created_at", -1))
    return render_template("tasks.html", tasks=tasks)


@bp.route("/create", methods=["POST"])
@login_required
def create():
    title = request.form["title"].strip()
    factory = request.form["factory"].strip()
    assignee = request.form["assignee"].strip()  # 先用文字，之後再接 users
    due_date = request.form["due_date"].strip()  # YYYY-MM-DD 字串先存著
    note = request.form.get("note", "").strip()

    mongo.db.tasks.insert_one({
        "title": title,
        "factory": factory,
        "assignee": assignee,
        "due_date": due_date,
        "note": note,
        "status": "pending",   # pending / doing / done / abnormal
        "created_at": datetime.utcnow()
    })

    return redirect(url_for("tasks.index"))


@bp.route("/set_status/<task_id>", methods=["POST"])
@login_required
def set_status(task_id):
    status = request.form["status"]

    if status not in ["pending", "doing", "done", "abnormal"]:
        return "狀態不合法"

    mongo.db.tasks.update_one(
        {"_id": ObjectId(task_id)},
        {"$set": {"status": status}}
    )
    return redirect(url_for("tasks.index"))
