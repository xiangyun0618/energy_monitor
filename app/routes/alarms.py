from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required
from app import mongo
from datetime import datetime
from bson import ObjectId

bp = Blueprint("alarms", __name__, url_prefix="/alarms")#網址名

def _serialize_alarm(a):
    # MongoDB ObjectId 轉字串，避免模板出錯
    a["_id"] = str(a["_id"])
    return a

@bp.route("/", methods=["GET"])
@login_required
def list_alarms():
    tab = request.args.get("tab", "active")

    if tab == "active":
        q = {"is_active": True, "ack": False}
    elif tab == "acked":
        q = {"is_active": True, "ack": True}
    elif tab == "cleared":
        q = {"is_active": False}
    else:
        tab = "active"
        q = {"is_active": True, "ack": False}

    alarms = list(mongo.db.alarms.find(q).sort("last_seen_at", -1))
    alarms = [_serialize_alarm(a) for a in alarms]

    counts = {
        "active": mongo.db.alarms.count_documents({"is_active": True, "ack": False}),
        "acked": mongo.db.alarms.count_documents({"is_active": True, "ack": True}),
        "cleared": mongo.db.alarms.count_documents({"is_active": False}),
    }

    return render_template("alarms.html", alarms=alarms, tab=tab, counts=counts)


@bp.route("/ack/<alarm_id>", methods=["POST"])
@login_required
def ack_alarm(alarm_id):
    a = mongo.db.alarms.find_one({"_id": ObjectId(alarm_id)})
    if a:
        mongo.db.alarms.update_one(
            {"_id": ObjectId(alarm_id)},
            {"$set": {"ack": True, "ack_at": datetime.utcnow()}}
        )
        mongo.db.alarm_events.insert_one({
            "ts": datetime.utcnow(),
            "device_id": a.get("device_id", "UPS-1"),
            "code": a.get("code", ""),
            "event": "ACK",
            "message": a.get("message"),
            "level": a.get("level")
        })

    tab = request.args.get("tab", "active")
    return redirect(url_for("alarms.list_alarms", tab=tab))


@bp.route("/events", methods=["GET"])
@login_required
def alarm_events():
    events = list(mongo.db.alarm_events.find().sort("ts", -1).limit(200))
    for e in events:
        e["_id"] = str(e["_id"])
        # ts 轉字串顯示
        if "ts" in e:
            e["ts"] = e["ts"].strftime("%Y-%m-%d %H:%M:%S")
    return render_template("alarm_events.html", events=events)


