from datetime import datetime
from pymongo import MongoClient
from datetime import datetime, timedelta

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "energy_monitor"

TEMP_HIGH = 45
SOC_LOW = 20
VIN_LOW = 200
VIN_HIGH = 250
RENOTIFY_MINUTES = 1 # ✅ 已 Ack 仍持續異常，隔幾分鐘重新提醒（把 ack 打回 False）

def log_event(db, *, device_id, code, event, message=None, level=None):
    db["alarm_events"].insert_one({
        "ts": datetime.utcnow(),
        "device_id": device_id,
        "code": code,
        "event": event,   # RAISED / ACK / CLEARED / RENOTIFY
        "message": message,
        "level": level
    })




def upsert_alarm(db, *, device_id, device_type, code, level, message, ts_str):
    alarms = db["alarms"]
    now = datetime.utcnow()

    old = alarms.find_one({"device_id": device_id, "code": code})

    # ✅ 第一次出現：新增（未確認、active）
    if old is None:
        alarms.update_one(
            {"device_id": device_id, "code": code},
            {
                "$setOnInsert": {
                    "created_at": now,
                    "ack": False,
                },
                "$set": {
                    "device_type": device_type,
                    "level": level,
                    "message": message,
                    "is_active": True,
                    "last_seen_at": now,
                    "last_seen_ts": ts_str,
                },
            },
            upsert=True,
        )
        log_event(db, device_id=device_id, code=code, event="RAISED", message=message, level=level)

        return

    # ✅ 若已存在且仍 active：更新 last_seen
    #    若已 ack 且超過重提醒時間：把 ack 打回 False（重新提醒）
    if old.get("is_active") is True:
        update_set = {
            "device_type": device_type,
            "level": level,
            "message": message,
            "last_seen_at": now,
            "last_seen_ts": ts_str,
            
        }

        if old.get("ack") is True:
            last_seen_at = old.get("last_seen_at")
            # 防護：last_seen_at 可能不是 datetime（或不存在）
            if isinstance(last_seen_at, datetime):
                if now - last_seen_at >= timedelta(minutes=RENOTIFY_MINUTES):
                    update_set["ack"] = False
                    log_event(db, device_id=device_id, code=code, event="RENOTIFY", message=message, level=level)


        alarms.update_one(
            {"device_id": device_id, "code": code},
            {"$set": update_set},
        )
        return

    # ✅ 曾 cleared，現在重新發生：回到 Active 未確認
    alarms.update_one(
        {"device_id": device_id, "code": code},
        {
            "$set": {
                "device_type": device_type,
                "level": level,
                "message": message,
                "is_active": True,
                "ack": False,
                "last_seen_at": now,
                "last_seen_ts": ts_str,
            }
        },
    )



def clear_alarm(db, *, device_id, code):
    alarms = db["alarms"]
    alarms.update_one(
        {"device_id": device_id, "code": code, "is_active": True},
        {"$set": {"is_active": False}},
    )
    log_event(db, device_id=device_id, code=code, event="CLEARED")


def process_ups_reading(reading: dict):
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    device_id = reading.get("device_id", "UPS-1")
    ts_str = reading.get("ts", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    temp = reading.get("temp")
    soc = reading.get("soc")
    vin = reading.get("vin")

    if temp is not None and temp >= TEMP_HIGH:
        upsert_alarm(
            db,
            device_id=device_id,
            device_type="UPS",
            code="TEMP_HIGH",
            level="warn",
            message=f"溫度過高 Temp={temp}°C",
            ts_str=ts_str,
        )
    else:
        clear_alarm(db, device_id=device_id, code="TEMP_HIGH")

    if soc is not None and soc <= SOC_LOW:
        upsert_alarm(
            db,
            device_id=device_id,
            device_type="UPS",
            code="SOC_LOW",
            level="warn",
            message=f"SOC 過低 SOC={soc}%",
            ts_str=ts_str,
        )
    else:
        clear_alarm(db, device_id=device_id, code="SOC_LOW")

    if vin is not None and (vin < VIN_LOW or vin > VIN_HIGH):
        upsert_alarm(
            db,
            device_id=device_id,
            device_type="UPS",
            code="VIN_ABNORMAL",
            level="warn",
            message=f"輸入電壓異常 Vin={vin}V",
            ts_str=ts_str,
        )
    else:
        clear_alarm(db, device_id=device_id, code="VIN_ABNORMAL")

    client.close()
