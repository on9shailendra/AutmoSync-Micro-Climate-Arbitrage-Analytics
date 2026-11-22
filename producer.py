import json
import time
from pathlib import Path
from confluent_kafka import Producer

TOPIC = "container_telemetry"
DATA_FILE = Path("AtmoSync_Data") / "telemetry.jsonl"
MESSAGES_PER_SECOND = 200   # kam karoge to slow, zyada karoge to fast

producer = Producer({"bootstrap.servers": "localhost:9092"})


def on_delivery(err, msg):
    if err is not None:
        print("Delivery failed:", err)


sent = 0
with open(DATA_FILE, encoding="utf-8") as f:
    for line in f:
        record = json.loads(line)
        producer.produce(
            TOPIC,
            key=record["container_id"],   # ek container ke messages same partition me jaate hain
            value=line.strip(),
            on_delivery=on_delivery,
        )
        producer.poll(0)
        sent += 1
        if sent % MESSAGES_PER_SECOND == 0:
            time.sleep(1)
            print(f"Sent {sent} messages")

producer.flush()
print(f"Done. Total sent: {sent}")