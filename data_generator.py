
import csv
import json
import random
import math
from pathlib import Path
from datetime import datetime, timedelta, timezone

# ==========================================================
# ATMOSYNC: GEOGRAPHICAL IOT SENSOR SIMULATOR
# ==========================================================

random.seed(42)

OUTPUT_DIR = Path("AtmoSync_Data")
OUTPUT_DIR.mkdir(exist_ok=True)

# ----------------------------------------------------------
# 1. GEOGRAPHICAL LOCATIONS
# ----------------------------------------------------------
# Place: (latitude, longitude)

PLACES = {
    "Ratnagiri": (16.99, 73.30),
    "Coorg": (12.42, 75.74),
    "Mysore": (12.30, 76.60),
    "Nashik": (19.99, 73.79),
    "Theni": (10.01, 77.48),
    "Delhi Azadpur": (28.71, 77.17),
    "Kolkata": (22.57, 88.36),
    "Chennai Koyambedu": (13.07, 80.19),
    "Hyderabad Bowenpally": (17.47, 78.48),
    "Bengaluru Yeshwanthpur": (13.03, 77.55),
    "Mumbai Vashi": (19.08, 73.00),
    "Pune Gultekdi": (18.49, 73.86),
    "Ahmedabad": (23.02, 72.57),
    "Nagpur": (21.15, 79.09),
    "Indore": (22.72, 75.86)
}

# ----------------------------------------------------------
# 2. SIMULATED EXTERNAL WEATHER PROFILES
# ----------------------------------------------------------
# These are illustrative values, NOT live weather readings.
# Format: location: (ambient temperature, ambient humidity)

WEATHER = {
    "Ratnagiri": (29.0, 82.0),
    "Coorg": (22.0, 85.0),
    "Mysore": (27.0, 65.0),
    "Nashik": (28.0, 48.0),
    "Theni": (31.0, 70.0),
    "Delhi Azadpur": (35.0, 45.0),
    "Kolkata": (32.0, 80.0),
    "Chennai Koyambedu": (34.0, 78.0),
    "Hyderabad Bowenpally": (33.0, 55.0),
    "Bengaluru Yeshwanthpur": (26.0, 65.0),
    "Mumbai Vashi": (31.0, 80.0),
    "Pune Gultekdi": (28.0, 55.0),
    "Ahmedabad": (36.0, 40.0),
    "Nagpur": (34.0, 45.0),
    "Indore": (30.0, 50.0)
}

# ----------------------------------------------------------
# 3. ROUTES WITH INTERMEDIATE WAYPOINTS
# ----------------------------------------------------------

ROUTES = [
    {
        "route_id": "R001",
        "origin": "Coorg",
        "destination": "Delhi Azadpur",
        "commodity": "avocado",
        "waypoints": [
            "Coorg", "Mysore", "Bengaluru Yeshwanthpur",
            "Hyderabad Bowenpally", "Nagpur", "Delhi Azadpur"
        ]
    },
    {
        "route_id": "R002",
        "origin": "Coorg",
        "destination": "Chennai Koyambedu",
        "commodity": "avocado",
        "waypoints": [
            "Coorg", "Mysore", "Bengaluru Yeshwanthpur",
            "Chennai Koyambedu"
        ]
    },
    {
        "route_id": "R003",
        "origin": "Ratnagiri",
        "destination": "Delhi Azadpur",
        "commodity": "mango",
        "waypoints": [
            "Ratnagiri", "Mumbai Vashi", "Pune Gultekdi",
            "Indore", "Delhi Azadpur"
        ]
    },
    {
        "route_id": "R004",
        "origin": "Nashik",
        "destination": "Kolkata",
        "commodity": "grapes",
        "waypoints": [
            "Nashik", "Ahmedabad", "Indore",
            "Nagpur", "Kolkata"
        ]
    },
    {
        "route_id": "R005",
        "origin": "Theni",
        "destination": "Delhi Azadpur",
        "commodity": "banana",
        "waypoints": [
            "Theni", "Bengaluru Yeshwanthpur",
            "Hyderabad Bowenpally", "Nagpur", "Delhi Azadpur"
        ]
    },
    {
        "route_id": "R006",
        "origin": "Nashik",
        "destination": "Delhi Azadpur",
        "commodity": "tomato",
        "waypoints": [
            "Nashik", "Ahmedabad", "Indore", "Delhi Azadpur"
        ]
    }
]

# ----------------------------------------------------------
# 4. COMMODITY SPECIFICATIONS
# ----------------------------------------------------------
# These are prototype assumptions, not validated storage limits.
# (ideal temperature, shelf life in days)

SPECS = {
    "avocado": (5.0, 21),
    "mango": (13.0, 14),
    "banana": (13.0, 14),
    "tomato": (12.0, 12),
    "grapes": (1.0, 21)
}

# ----------------------------------------------------------
# 5. MARKET INFORMATION
# ----------------------------------------------------------
# (state, market type, price multiplier)

MARKETS = {
    "Delhi Azadpur": ("Delhi", "primary", 1.20),
    "Kolkata": ("West Bengal", "primary", 1.10),
    "Chennai Koyambedu": ("Tamil Nadu", "primary", 1.10),
    "Hyderabad Bowenpally": ("Telangana", "secondary", 1.05),
    "Bengaluru Yeshwanthpur": ("Karnataka", "secondary", 1.08),
    "Mumbai Vashi": ("Maharashtra", "secondary", 1.12),
    "Pune Gultekdi": ("Maharashtra", "secondary", 1.00),
    "Ahmedabad": ("Gujarat", "secondary", 0.98)
}

BASE_PRICE = {
    "avocado": 200,
    "mango": 80,
    "banana": 40,
    "tomato": 30,
    "grapes": 90
}

# ----------------------------------------------------------
# 6. SIMULATION SETTINGS
# ----------------------------------------------------------

N_CONTAINERS = 20
HOURS = 48
STEP_MIN = 5
TRIP_HOURS = 96

FAULTY_CONTAINERS = {3, 9, 14, 17}

# ----------------------------------------------------------
# 7. GEOGRAPHICAL CALCULATIONS
# ----------------------------------------------------------

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate approximate distance between two coordinates.
    Returns distance in kilometres.
    """

    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * earth_radius * math.asin(math.sqrt(a))


def interpolate_route(waypoints, progress):
    """
    Find container position and external weather
    based on its progress along the route.
    """

    coordinates = [PLACES[name] for name in waypoints]

    distances = []

    for i in range(len(coordinates) - 1):

        distance = haversine(
            *coordinates[i],
            *coordinates[i + 1]
        )

        distances.append(distance)

    total_distance = sum(distances)

    target_distance = total_distance * progress

    travelled = 0

    for i, segment_distance in enumerate(distances):

        if travelled + segment_distance >= target_distance:

            fraction = (
                (target_distance - travelled) / segment_distance
                if segment_distance > 0 else 0
            )

            start_lat, start_lon = coordinates[i]
            end_lat, end_lon = coordinates[i + 1]

            lat = start_lat + (end_lat - start_lat) * fraction
            lon = start_lon + (end_lon - start_lon) * fraction

            start_weather = WEATHER[waypoints[i]]
            end_weather = WEATHER[waypoints[i + 1]]

            ambient_temp = (
                start_weather[0]
                + (end_weather[0] - start_weather[0]) * fraction
            )

            ambient_humidity = (
                start_weather[1]
                + (end_weather[1] - start_weather[1]) * fraction
            )

            nearest_location = (
                waypoints[i] if fraction < 0.5
                else waypoints[i + 1]
            )

            return (
                lat,
                lon,
                ambient_temp,
                ambient_humidity,
                nearest_location
            )

        travelled += segment_distance

    # If shipment reaches the destination

    final_location = waypoints[-1]
    lat, lon = PLACES[final_location]
    temp, humidity = WEATHER[final_location]

    return lat, lon, temp, humidity, final_location


# ----------------------------------------------------------
# 8. CONTAINER CREATION
# ----------------------------------------------------------

containers = []

for i in range(1, N_CONTAINERS + 1):

    route = random.choice(ROUTES)

    commodity = route["commodity"]

    ideal_temp, shelf_life = SPECS[commodity]

    containers.append({

        "container_id": f"CNT-{i:03d}",

        "route_id": route["route_id"],

        "commodity": commodity,

        "origin": route["origin"],

        "destination": route["destination"],

        "waypoints": route["waypoints"],

        "ideal_temp": ideal_temp,

        "shelf_life": shelf_life,

        "cooling_fault": i in FAULTY_CONTAINERS,

        "fault_start_hour": random.uniform(8, 25),

        "initial_progress": random.uniform(0.05, 0.20),

        "internal_temp": ideal_temp + random.uniform(-0.2, 0.2),

        "internal_humidity": 88.0

    })


# ----------------------------------------------------------
# 9. GENERATE TELEMETRY DATA
# ----------------------------------------------------------

start_time = datetime.now(timezone.utc) - timedelta(hours=HOURS)

steps = HOURS * 60 // STEP_MIN

telemetry_file = OUTPUT_DIR / "telemetry.jsonl"

with open(telemetry_file, "w", encoding="utf-8") as f:

    for step in range(steps):

        elapsed_minutes = step * STEP_MIN

        timestamp = start_time + timedelta(minutes=elapsed_minutes)

        elapsed_hours = elapsed_minutes / 60

        for c in containers:

            # ----------------------------------------------
            # A. ROUTE PROGRESS
            # ----------------------------------------------

            progress = min(
                1.0,
                c["initial_progress"] + elapsed_hours / TRIP_HOURS
            )

            (
                lat,
                lon,
                ambient_temp,
                ambient_humidity,
                nearest_location
            ) = interpolate_route(c["waypoints"], progress)

            # ----------------------------------------------
            # B. COOLING SYSTEM PERFORMANCE
            # ----------------------------------------------

            cooling_strength = 1.0

            fault_active = (
                c["cooling_fault"]
                and elapsed_hours >= c["fault_start_hour"]
            )

            if fault_active:

                failure_duration = (
                    elapsed_hours - c["fault_start_hour"]
                )

                cooling_strength = max(
                    0.20,
                    1.0 - failure_duration / 12
                )

            # ----------------------------------------------
            # C. INTERNAL TEMPERATURE
            # ----------------------------------------------

            ideal = c["ideal_temp"]

            # A healthy refrigeration system limits
            # the effect of external heat.

            normal_heat_influence = 0.03

            # Cooling failure increases environmental influence.

            heat_influence = (
                normal_heat_influence
                + (1 - cooling_strength) * 0.35
            )

            equilibrium_temp = (
                ideal
                + (ambient_temp - ideal) * heat_influence
            )

            temperature_change = (
                equilibrium_temp - c["internal_temp"]
            ) * 0.12

            temperature_noise = random.gauss(0, 0.10)

            c["internal_temp"] += (
                temperature_change + temperature_noise
            )

            internal_temp = c["internal_temp"]

            # ----------------------------------------------
            # D. INTERNAL HUMIDITY
            # ----------------------------------------------

            humidity_influence = (
                0.08 + (1 - cooling_strength) * 0.15
            )

            target_humidity = (
                88 + (ambient_humidity - 70) * humidity_influence
            )

            humidity_change = (
                target_humidity - c["internal_humidity"]
            ) * 0.08

            humidity_noise = random.gauss(0, 0.25)

            c["internal_humidity"] += (
                humidity_change + humidity_noise
            )

            internal_humidity = min(
                100,
                max(60, c["internal_humidity"])
            )

            c["internal_humidity"] = internal_humidity

            # ----------------------------------------------
            # E. VIBRATION SENSOR
            # ----------------------------------------------

            vibration = abs(random.gauss(0.30, 0.10))

            # Occasional simulated road vibration events

            if random.random() < 0.03:
                vibration += random.uniform(0.2, 0.7)

            # ----------------------------------------------
            # F. QUALITY EXPOSURE INDICATORS
            # ----------------------------------------------

            temp_deviation = max(0, internal_temp - ideal)

            # Prototype indicators only; these are not
            # scientifically calibrated spoilage predictions.

            record = {

                "container_id": c["container_id"],

                "route_id": c["route_id"],

                "commodity": c["commodity"],

                "origin": c["origin"],

                "destination": c["destination"],

                "current_location": nearest_location,

                "latitude": round(lat, 5),

                "longitude": round(lon, 5),

                "route_progress_pct": round(progress * 100, 2),

                "ambient_temperature_c": round(ambient_temp, 2),

                "ambient_humidity_pct": round(ambient_humidity, 2),

                "internal_temperature_c": round(internal_temp, 2),

                "internal_humidity_pct": round(internal_humidity, 2),

                "vibration_g": round(vibration, 3),

                "ideal_temperature_c": ideal,

                "shelf_life_days_at_ideal": c["shelf_life"],

                "temperature_deviation_c": round(temp_deviation, 2),

                "cooling_fault": c["cooling_fault"],

                "cooling_fault_active": fault_active,

                "cooling_strength": round(cooling_strength, 3),

                "event_ts": timestamp.isoformat()

            }

            f.write(json.dumps(record) + "\n")


# ----------------------------------------------------------
# 10. GENERATE COMMODITY MARKET PRICES
# ----------------------------------------------------------

today = datetime.now(timezone.utc).date()

price_file = OUTPUT_DIR / "commodity_prices.csv"

with open(price_file, "w", newline="", encoding="utf-8") as f:

    writer = csv.writer(f)

    writer.writerow([
        "commodity",
        "market",
        "price_date",
        "price_inr_per_kg"
    ])

    for commodity, base_price in BASE_PRICE.items():

        for market, (_, _, multiplier) in MARKETS.items():

            price = base_price * multiplier

            for d in range(30, -1, -1):

                price *= 1 + random.gauss(0, 0.02)

                writer.writerow([
                    commodity,
                    market,
                    today - timedelta(days=d),
                    round(price, 2)
                ])


# ----------------------------------------------------------
# 11. GENERATE MARKET MASTER DATA
# ----------------------------------------------------------

markets_file = OUTPUT_DIR / "markets.csv"

with open(markets_file, "w", newline="", encoding="utf-8") as f:

    writer = csv.writer(f)

    writer.writerow([
        "market",
        "state",
        "market_type",
        "latitude",
        "longitude"
    ])

    for market, (state, market_type, _) in MARKETS.items():

        lat, lon = PLACES[market]

        writer.writerow([
            market,
            state,
            market_type,
            lat,
            lon
        ])


# ----------------------------------------------------------
# 12. GENERATE COMMODITY SPECIFICATIONS
# ----------------------------------------------------------

specs_file = OUTPUT_DIR / "commodity_specs.csv"

with open(specs_file, "w", newline="", encoding="utf-8") as f:

    writer = csv.writer(f)

    writer.writerow([
        "commodity",
        "ideal_temp_c",
        "shelf_life_days"
    ])

    for commodity, (temperature, days) in SPECS.items():

        writer.writerow([
            commodity,
            temperature,
            days
        ])


# ----------------------------------------------------------
# 13. GENERATE ROUTE MASTER DATA
# ----------------------------------------------------------

routes_file = OUTPUT_DIR / "routes.csv"

with open(routes_file, "w", newline="", encoding="utf-8") as f:

    writer = csv.writer(f)

    writer.writerow([
        "route_id",
        "origin",
        "destination",
        "commodity",
        "waypoints"
    ])

    for route in ROUTES:

        writer.writerow([
            route["route_id"],
            route["origin"],
            route["destination"],
            route["commodity"],
            " -> ".join(route["waypoints"])
        ])


# ----------------------------------------------------------
# 14. FINAL SUMMARY
# ----------------------------------------------------------

print("\n==========================================")
print("       ATMOSYNC SIMULATION COMPLETED")
print("==========================================")

print(f"Containers generated: {N_CONTAINERS}")
print(f"Telemetry records: {N_CONTAINERS * steps}")
print(f"Simulation duration: {HOURS} hours")
print(f"Sensor interval: {STEP_MIN} minutes")

print("\nFiles generated:")

for file in OUTPUT_DIR.iterdir():

    print(f" - {file.name}")

print("\nOutput folder:", OUTPUT_DIR.resolve())

print("\nSimulation completed successfully!")
