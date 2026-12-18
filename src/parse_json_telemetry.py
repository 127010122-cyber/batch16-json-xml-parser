
import json
import logging
import configparser
from pathlib import Path
from sqlalchemy import create_engine, text


# 1. Load configuration
config = configparser.ConfigParser()
config.read("config/settings.ini")

json_file = Path(config["paths"]["json_input_file"])
sql_file = Path(config["paths"]["sql_init_file"])
log_file = Path(config["paths"]["log_file"])

min_temp = config.getfloat("compliance", "min_safe_temp_c")
max_temp = config.getfloat("compliance", "max_safe_temp_c")

database_url = config["sqlite"]["database_url"]


# 2. Configure logging
log_file.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)


# 3. Create database engine
Path("data").mkdir(parents=True, exist_ok=True)
engine = create_engine(database_url)


# 4. Initialize database tables
with engine.begin() as conn:
    sql_commands = sql_file.read_text(encoding="utf-8")
    for command in sql_commands.split(";"):
        if command.strip():
            conn.execute(text(command))

logger.info("Database tables initialized")


# 5. Read JSON input
try:
    with json_file.open("r", encoding="utf-8") as file:
        shipments = json.load(file)

except json.JSONDecodeError as err:
    logger.error("Invalid JSON file: %s", err)
    raise SystemExit(1)


# 6. Flatten JSON and check compliance
records = []

for shipment in shipments:

    shipment_id = shipment.get("shipment_id")
    carrier_name = (shipment.get("carrier") or {}).get("name", "UNKNOWN")

    route = shipment.get("route") or {}
    origin_hub = route.get("origin_hub", "UNKNOWN")
    destination_site = route.get("destination_site", "UNKNOWN")

    for reading in shipment.get("readings", []):

        timestamp = reading.get("timestamp")
        temperature = float(reading.get("temp_celsius"))

        if temperature < min_temp or temperature > max_temp:
            status = "EXCURSION_BREACH"
        else:
            status = "SAFE"

        records.append({
            "shipment_id": shipment_id,
            "carrier_name": carrier_name,
            "origin_hub": origin_hub,
            "destination_site": destination_site,
            "sensor_timestamp": timestamp,
            "temp_celsius": temperature,
            "compliance_status": status
        })


# 7. Load records into database
with engine.begin() as conn:

    conn.execute(text("DELETE FROM stg_json_cold_chain"))

    if records:
        conn.execute(
            text("""
                INSERT INTO stg_json_cold_chain
                (
                    shipment_id,
                    carrier_name,
                    origin_hub,
                    destination_site,
                    sensor_timestamp,
                    temp_celsius,
                    compliance_status
                )
                VALUES
                (
                    :shipment_id,
                    :carrier_name,
                    :origin_hub,
                    :destination_site,
                    :sensor_timestamp,
                    :temp_celsius,
                    :compliance_status
                )
            """),
            records
        )

# 8. Log operational summary
total_rows = len(records)
excursions = sum(
    1 for record in records
    if record["compliance_status"] == "EXCURSION_BREACH"
)

logger.info("JSON processing completed")
logger.info("Total rows persisted: %s", total_rows)
logger.info("Temperature excursions detected: %s", excursions)

engine.dispose()
