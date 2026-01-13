from flask import Blueprint, jsonify
from flask_login import login_required
from app import mongo
from app.utils.alarm_engine import process_ups_reading

bp = Blueprint("api_ups", __name__, url_prefix="/api/ups")


@bp.route("/latest", methods=["GET"])
@login_required
def latest():
    # 1) 取最新 UPS 讀值
    doc = mongo.db.ups_readings.find_one(sort=[("ts", -1)])
    if not doc:
        return jsonify({"ok": False, "message": "no data"}), 200

    # 2) 先跑告警引擎：會寫入 / 更新 / clear alarms
    process_ups_reading(doc)

    device_id = doc.get("device_id", "UPS-1")

    # 3) 再查最新告警狀態（優先：未確認 active）
    active_unacked = mongo.db.alarms.find_one(
        {"device_id": device_id, "is_active": True, "ack": False},
        sort=[("last_seen_at", -1)]
    )

    active_acked = mongo.db.alarms.find_one(
        {"device_id": device_id, "is_active": True, "ack": True},
        sort=[("last_seen_at", -1)]
    )

    if active_unacked:
        alarm_state = "ACTIVE"
        alarm_text = active_unacked.get("message", "告警")
    elif active_acked:
        alarm_state = "ACKED"
        alarm_text = active_acked.get("message", "已確認告警")
    else:
        alarm_state = "NORMAL"
        alarm_text = "無"

    alarm_count = mongo.db.alarms.count_documents(
        {"device_id": device_id, "is_active": True, "ack": False}
    )

    # 4) ObjectId 轉字串，不然 jsonify 會爆
    doc["_id"] = str(doc["_id"])

    return jsonify({
        "ok": True,
        "data": doc,
        "alarm_state": alarm_state,
        "alarm_text": alarm_text,
        "alarm_count": alarm_count
    }), 200
