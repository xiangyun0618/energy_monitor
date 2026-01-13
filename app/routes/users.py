from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required
from werkzeug.security import generate_password_hash
from bson import ObjectId
from app import mongo

bp = Blueprint("users", __name__, url_prefix="/users")


@bp.route("/", strict_slashes=False)
@login_required
def index():
    users = list(mongo.db.users.find({}, {"password_hash": 0}).sort("username", 1))
    return render_template("users.html", users=users)


@bp.route("/create", methods=["POST"])
@login_required
def create():
    username = request.form["username"].strip()
    name = request.form["name"].strip()
    role = request.form["role"].strip()
    password = request.form["password"]

    # 防呆：帳號不可重複
    if mongo.db.users.find_one({"username": username}):
        return "username 已存在，請換一個"

    mongo.db.users.insert_one({
        "username": username,
        "name": name,
        "role": role,
        "password_hash": generate_password_hash(password),
        "is_active": True
    })
    return redirect(url_for("users.index"))


@bp.route("/toggle/<user_id>", methods=["POST"])
@login_required
def toggle_active(user_id):
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        return "找不到使用者"

    mongo.db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"is_active": (not user.get("is_active", True))}}
    )
    return redirect(url_for("users.index"))
