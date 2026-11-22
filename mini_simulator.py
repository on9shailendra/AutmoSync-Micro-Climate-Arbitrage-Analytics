import json
import random
import time
from datetime import datetime

# Current temperature of each container (ideal for avocado is about 5°C)
temps = {"CNT-001": 5.0, "CNT-002": 5.0, "CNT-003": 5.0}


def make_reading(container_id):
    """Create one sensor reading for one container."""
    if container_id == "CNT-003":
        temps[container_id] += 0.5                          # broken cooling: keeps getting hotter
    else:
        temps[container_id] += random.uniform(-0.2, 0.2)    # normal small wobble

    return {
        "container_id": container_id,
        "commodity": "avocado",
        "temperature_c": round(temps[container_id], 2),
        "humidity_pct": round(random.uniform(85, 95), 2),
        "timestamp": datetime.now().isoformat(),
    }


for round_number in range(10):            # 10 "seconds" of data
    for cid in temps:                     # every container reports
        reading = make_reading(cid)
        print(json.dumps(reading))
        with open("telemetry.jsonl", "a") as f:
            f.write(json.dumps(reading) + "\n")
    time.sleep(1)                         # wait 1 second