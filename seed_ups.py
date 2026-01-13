import time
from datetime import datetime
from pymongo import MongoClient
import random

from app.utils.alarm_engine import process_ups_reading

client = MongoClient("mongodb://localhost:27017")
db = client["energy_monitor"]
col = db["ups_readings"]

for i in range(5):  # ✅ 只灌 30 筆
    doc = {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "vin": round(219 + random.uniform(-1.0, 1.0), 1),
        "vout": round(220 + random.uniform(-0.5, 0.5), 1),
        "iin": round(3.0 + random.uniform(0, 1.0), 1),
        "temp": 80,  # ✅ 故意超標，會觸發 TEMP_HIGH
        "soc": int(80 + random.uniform(0, 10))
    }
    col.insert_one(doc)
    process_ups_reading(doc)   # ✅ 新增：寫入後立刻跑告警
    print("inserted:", doc)
    time.sleep(1)

print("✅ done seeding 5 docs")
