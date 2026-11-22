import json
from pathlib import Path

path = Path("AtmoSync_Data") / "kafka_received.jsonl"

with open(path, encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

print("Total received records:", len(rows))
print("First record:", rows[0])
print("Unique containers:", len(set(r["container_id"] for r in rows)))