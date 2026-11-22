
import os
import snowflake.connector
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

conn = None
cursor = None

try:
    print("Connecting to Snowflake...")

    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA")
    )

    cursor = conn.cursor()

    print("\nConnection successful!")

    cursor.execute("""
        SELECT
            CURRENT_USER(),
            CURRENT_DATABASE(),
            CURRENT_SCHEMA(),
            CURRENT_WAREHOUSE()
    """)

    result = cursor.fetchone()

    print("\n----- ATMOSYNC CONNECTION DETAILS -----")
    print("User:", result[0])
    print("Database:", result[1])
    print("Schema:", result[2])
    print("Warehouse:", result[3])

except Exception as error:
    print("\nConnection failed!")
    print("Error:", error)

finally:
    if cursor:
        cursor.close()

    if conn:
        conn.close()
        print("\nConnection closed.")
