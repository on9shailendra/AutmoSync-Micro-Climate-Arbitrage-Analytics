
import os
import json
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

conn = None
cursor = None

BATCH_SIZE = 500

try:
    print("Connecting to Snowflake...")

    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
        autocommit=False
    )

    cursor = conn.cursor()

    file_path = os.path.join(
        "AtmoSync_Data",
        "telemetry.jsonl"
    )

    total_uploaded = 0
    batch = []

    print("Reading telemetry file...")

    def upload_batch(records):

        placeholders = ", ".join(
            ["(%s)"] * len(records)
        )

        query = f"""
            INSERT INTO RAW_TELEMETRY (RECORD)
            SELECT PARSE_JSON(column1)
            FROM VALUES {placeholders}
        """

        cursor.execute(query, tuple(records))
        conn.commit()

    with open(file_path, "r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            json.loads(line)

            batch.append(line.strip())

            if len(batch) == BATCH_SIZE:

                upload_batch(batch)

                total_uploaded += len(batch)

                print("Committed records:", total_uploaded)

                batch.clear()

        # Upload remaining records
        if batch:

            upload_batch(batch)

            total_uploaded += len(batch)

            print("Committed records:", total_uploaded)

    print("\nUpload completed successfully!")
    print("Total records uploaded:", total_uploaded)

except KeyboardInterrupt:

    if conn:
        conn.rollback()

    print("\nUpload interrupted.")
    print("Previously committed batches remain safe.")

except Exception as error:

    if conn:
        conn.rollback()

    print("\nUpload failed:", error)

finally:

    if cursor:
        cursor.close()

    if conn:
        conn.close()

    print("Connection closed.")
