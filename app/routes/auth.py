from flask import Blueprint,request,render_template,redirect,url_for
from flask_login import login_user,logout_user,UserMixin
from werkzeug.security import check_password_hash
from bson import ObjectId

from app import mongo, login_manager

bp = Blueprint("auth", __name__)


class User(UserMixin):
    def __init__(self, user_doc):
        self.id = str(user_doc["_id"])
        self.name = user_doc.get("name", "")
        self.username = user_doc.get("username", "")
        self.role = user_doc.get("role", "")

@login_manager.user_loader
def load_user(user_id):
    try:
        user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        user = None
    return User(user) if user else None


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = mongo.db.users.find_one({"username": username})
        if user and check_password_hash(user["password_hash"], password):
            login_user(User(user))
            return redirect("/dashboard/")


        return "帳號或密碼錯誤"

    return render_template("login.html")


@bp.route("/logout")
def logout():
    logout_user()
    return redirect("/login")