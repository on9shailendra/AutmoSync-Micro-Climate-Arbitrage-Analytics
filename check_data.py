import json
from pathlib import Path

path = Path("AtmoSync_Data") / "telemetry.jsonl"
rows = [json.loads(line) for line in open(path, encoding="utf-8")]
print("Total readings:", len(rows))
print("First reading:", rows[0])

worst = {}
for r in rows:
    cid, dev = r["container_id"], r["temperature_deviation_c"]
    if cid not in worst or dev > worst[cid]["dev"]:
        worst[cid] = {"dev": dev, "fruit": r["commodity"], "route": r["route_id"]}

print("\nHighest temperature deviation per container (top 8):")
for cid, w in sorted(worst.items(), key=lambda x: x[1]["dev"], reverse=True)[:8]:
    print(cid, w["fruit"], w["route"], "max deviation:", w["dev"], "°C")