import json
import random
from datetime import datetime

# one fake container reading, stored as a "dictionary"
reading = {
    "container_id": "CNT-001",
    "commodity": "avocado",
    "temperature_c": round(random.uniform(4, 8), 2),
    "humidity_pct": round(random.uniform(85, 95), 2),
    "timestamp": datetime.now().isoformat(),
}

# convert it to JSON text, the format Kafka will carry later
print(json.dumps(reading))