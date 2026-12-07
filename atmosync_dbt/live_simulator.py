
import csv
import json
import math
import random
import time
from pathlib import Path
from datetime import datetime, timezone

from confluent_kafka import Producer


# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "AtmoSync_Data"

TELEMETRY_FILE = DATA_DIR / "telemetry.jsonl"
ROUTES_FILE = DATA_DIR / "routes.csv"

KAFKA_TOPIC = "container_telemetry"
KAFKA_BROKER = "localhost:9092"

UPDATE_INTERVAL = 5

# Demo speed: route progress increases by 0.15% per update.
PROGRESS_INCREMENT = 0.15

# Existing simulator's known cooling-fault containers
FAULT_CONTAINERS = {
    "CNT-003", "CNT-009", "CNT-014", "CNT-017"
}


# =====================================================
# APPROXIMATE WAYPOINT COORDINATES
# =====================================================

CITY_COORDINATES = {
    "Coorg": (12.3375, 75.8069),
    "Mysore": (12.2958, 76.6394),
    "Bengaluru Yeshwanthpur": (13.0285, 77.5410),
    "Hyderabad Bowenpally": (17.4720, 78.4660),
    "Nagpur": (21.1458, 79.0882),
    "Delhi Azadpur": (28.7070, 77.1810),
    "Chennai Koyambedu": (13.0694, 80.1948),
    "Ratnagiri": (16.9902, 73.3120),
    "Mumbai Vashi": (19.0771, 72.9986),
    "Pune Gultekdi": (18.4900, 73.8630),
    "Indore": (22.7196, 75.8577),
    "Nashik": (19.9975, 73.7898),
    "Kolkata": (22.5726, 88.3639),
    "Ahmedabad": (23.0225, 72.5714),
    "Theni": (10.0104, 77.4777)
}


# =====================================================
# KAFKA PRODUCER
# =====================================================

producer = Producer({
    "bootstrap.servers": KAFKA_BROKER
})


def delivery_callback(error, message):
    if error:
        print("Kafka delivery failed:", error)


# =====================================================
# LOAD ROUTES
# =====================================================

def load_routes():

    routes = {}

    with open(ROUTES_FILE, newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for row in reader:

            waypoints = [
                point.strip()
                for point in row["waypoints"].split("->")
            ]

            missing = [
                point for point in waypoints
                if point not in CITY_COORDINATES
            ]

            if missing:
                raise ValueError(
                    f"Missing coordinates for route "
                    f"{row['route_id']}: {missing}"
                )

            routes[row["route_id"]] = {
                "origin": row["origin"],
                "destination": row["destination"],
                "commodity": row["commodity"],
                "waypoints": waypoints
            }

    return routes


# =====================================================
# LOAD LATEST EXISTING CONTAINER RECORDS
# =====================================================

def load_latest_containers():

    latest = {}

    with open(TELEMETRY_FILE, encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            record = json.loads(line)

            container_id = record["container_id"]

            timestamp = datetime.fromisoformat(
                record["event_ts"]
            )

            previous = latest.get(container_id)

            if previous is None or timestamp > previous["_parsed_ts"]:
                record["_parsed_ts"] = timestamp
                latest[container_id] = record

    return latest


# =====================================================
# DISTANCE AND ROUTE INTERPOLATION
# =====================================================

def haversine(lat1, lon1, lat2, lon2):

    radius = 6371

    lat1, lon1, lat2, lon2 = map(
        math.radians,
        [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


def route_position(waypoints, progress):

    points = [
        CITY_COORDINATES[name]
        for name in waypoints
    ]

    distances = []

    for index in range(len(points) - 1):

        distance = haversine(
            *points[index],
            *points[index + 1]
        )

        distances.append(distance)

    total_distance = sum(distances)

    target_distance = total_distance * progress / 100

    travelled = 0

    for index, segment_distance in enumerate(distances):

        if travelled + segment_distance >= target_distance:

            fraction = (
                (target_distance - travelled)
                / segment_distance
                if segment_distance > 0 else 0
            )

            start = points[index]
            end = points[index + 1]

            latitude = (
                start[0] + fraction * (end[0] - start[0])
            )

            longitude = (
                start[1] + fraction * (end[1] - start[1])
            )

            location = (
                f"Between {waypoints[index]} "
                f"and {waypoints[index + 1]}"
            )

            return latitude, longitude, location

        travelled += segment_distance

    return points[-1][0], points[-1][1], waypoints[-1]


# =====================================================
# UPDATE SENSOR READINGS
# =====================================================

def update_container(record, routes):

    route = routes[record["route_id"]]

    ideal_temp = float(record["ideal_temperature_c"])

    container_id = record["container_id"]

    progress = min(
        100.0,
        float(record["route_progress_pct"])
        + PROGRESS_INCREMENT
    )

    latitude, longitude, location = route_position(
        route["waypoints"],
        progress
    )

    # Ambient weather simulation
    ambient_temp = (
        float(record["ambient_temperature_c"])
        + random.uniform(-0.3, 0.3)
    )

    ambient_humidity = (
        float(record["ambient_humidity_pct"])
        + random.uniform(-1.0, 1.0)
    )

    # Faulty cooling containers gradually warm up
    if container_id in FAULT_CONTAINERS:

        cooling_fault = True
        cooling_fault_active = True
        cooling_strength = 0.25

        internal_temp = (
            float(record["internal_temperature_c"])
            + random.uniform(0.04, 0.10)
        )

    else:

        cooling_fault = False
        cooling_fault_active = False
        cooling_strength = 1.0

        old_temp = float(record["internal_temperature_c"])

        internal_temp = (
            old_temp
            + (ideal_temp - old_temp) * 0.08
            + random.uniform(-0.08, 0.08)
        )

    internal_humidity = (
        float(record["internal_humidity_pct"])
        + random.uniform(-0.5, 0.5)
    )

    vibration = max(
        0.01,
        float(record["vibration_g"])
        + random.uniform(-0.02, 0.02)
    )

    # Keep values within sensible simulation ranges
    ambient_humidity = max(0, min(100, ambient_humidity))
    internal_humidity = max(0, min(100, internal_humidity))

    # Update the original record structure
    record.update({

        "current_location": location,

        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),

        "route_progress_pct": round(progress, 2),

        "ambient_temperature_c": round(ambient_temp, 2),
        "ambient_humidity_pct": round(ambient_humidity, 2),

        "internal_temperature_c": round(internal_temp, 2),
        "internal_humidity_pct": round(internal_humidity, 2),

        "vibration_g": round(vibration, 3),

        "temperature_deviation_c": round(
            max(0, internal_temp - ideal_temp), 2
        ),

        "cooling_fault": cooling_fault,
        "cooling_fault_active": cooling_fault_active,
        "cooling_strength": cooling_strength,

        "event_ts": datetime.now(timezone.utc).isoformat()
    })

    record.pop("_parsed_ts", None)

    return record


# =====================================================
# MAIN LIVE SIMULATOR
# =====================================================

def main():

    routes = load_routes()
    containers = load_latest_containers()

    print("AtmoSync Live Simulator Started")
    print("Containers:", len(containers))
    print("Kafka topic:", KAFKA_TOPIC)
    print("Update interval:", UPDATE_INTERVAL, "seconds")
    print("Press CTRL+C to stop.\n")

    try:

        while True:

            for container_id, record in containers.items():

                updated_record = update_container(
                    record,
                    routes
                )

                message = json.dumps(updated_record)

                producer.produce(
                    KAFKA_TOPIC,
                    key=container_id,
                    value=message,
                    on_delivery=delivery_callback
                )

                producer.poll(0)

                print(
                    f"{container_id} | "
                    f"{updated_record['current_location']} | "
                    f"Temp: {updated_record['internal_temperature_c']} C | "
                    f"Progress: {updated_record['route_progress_pct']}%"
                )

            producer.flush()

            print("\nNext update in 5 seconds...\n")

            time.sleep(UPDATE_INTERVAL)

    except KeyboardInterrupt:

        print("\nStopping AtmoSync simulator...")

    finally:

        producer.flush()

        print("Simulator stopped safely.")


if __name__ == "__main__":
    main()
