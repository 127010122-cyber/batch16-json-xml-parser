
# ============================================================
#                    BATCH 16 - TASK 4
#              JSON COLD-CHAIN TELEMETRY PARSER
# ============================================================
# Author      : Shiny Alina W
# Date        : 17-12-2026
# Objective   :
#     To parse nested JSON cold-chain telemetry data,
#     flatten sensor readings into relational records,
#     validate temperatures against the safe range of
#     2.0°C to 8.0°C, and store the results in PostgreSQL.
#
# Pseudocode :
#     1. Import required Python libraries.
#     2. Read database, file path and compliance settings.
#     3. Configure logging to console and log file.
#     4. Initialize the PostgreSQL staging tables.
#     5. Read and parse the incoming JSON file.
#     6. Extract shipment, carrier, route and sensor details.
#     7. Flatten every sensor reading into an individual row.
#     8. Check whether each temperature is within 2.0°C–8.0°C.
#     9. Mark readings as SAFE or EXCURSION_BREACH.
#    10. Insert all records using a database transaction.
#    11. Log total rows and compliance counts.
# ============================================================

import json
import logging
import configparser
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ------------------------------------------------------------
# PATH CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_FILE = BASE_DIR / "config" / "settings.ini"


# ------------------------------------------------------------
# LOAD CONFIGURATION
# ------------------------------------------------------------

def load_config():
    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)
    return config


# ------------------------------------------------------------
# DATABASE CONNECTION
# ------------------------------------------------------------

def get_engine(config):
    db = config["database"]

    database_url = URL.create(
        "postgresql+psycopg2",
        username=db["user"],
        password=db["password"],
        host=db["host"],
        port=db.getint("port"),
        database=db["dbname"]
    )

    return create_engine(database_url)


# ------------------------------------------------------------
# LOGGING CONFIGURATION
# ------------------------------------------------------------

def setup_logging(config):
    log_file = BASE_DIR / config["paths"]["log_file"]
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


# ------------------------------------------------------------
# DATABASE TABLE INITIALIZATION
# ------------------------------------------------------------

def initialize_tables(engine, config):
    sql_file = BASE_DIR / config["paths"]["sql_init_file"]
    sql_script = sql_file.read_text(encoding="utf-8")

    with engine.begin() as connection:
        for statement in sql_script.split(";"):
            if statement.strip():
                connection.execute(text(statement))


# ------------------------------------------------------------
# JSON PROCESSING
# ------------------------------------------------------------

def process_json():

    config = load_config()
    setup_logging(config)

    logging.info("JSON processing started")

    engine = get_engine(config)

    try:
        initialize_tables(engine, config)
        logging.info("Database tables initialized")

        json_file = BASE_DIR / config["paths"]["json_input_file"]

        try:
            with open(json_file, "r", encoding="utf-8") as file:
                shipments = json.load(file)

        except json.JSONDecodeError as error:
            logging.error("Invalid JSON file: %s", error)
            return

        min_temp = config.getfloat(
            "compliance", "min_safe_temp_c"
        )
        max_temp = config.getfloat(
            "compliance", "max_safe_temp_c"
        )

        records = []

        # Extract shipment and sensor information
        for shipment in shipments:

            carrier = shipment.get("carrier") or {}
            route = shipment.get("route") or {}

            for reading in shipment.get("readings", []):

                temperature = float(reading["temp_celsius"])

                # Check temperature compliance
                if temperature < min_temp or temperature > max_temp:
                    status = "EXCURSION_BREACH"
                else:
                    status = "SAFE"

                # Flatten nested JSON data
                record = {
                    "shipment_id": shipment.get("shipment_id"),
                    "carrier_name": carrier.get("name"),
                    "origin_hub": route.get("origin_hub"),
                    "destination_site": route.get("destination_site"),
                    "sensor_timestamp": reading.get("timestamp"),
                    "temp_celsius": temperature,
                    "compliance_status": status
                }

                records.append(record)

        # Transactional database insertion
        with engine.begin() as connection:

            connection.execute(
                text(
                    "TRUNCATE TABLE "
                    "stg_json_cold_chain RESTART IDENTITY"
                )
            )

            if records:
                connection.execute(
                    text("""
                        INSERT INTO stg_json_cold_chain (
                            shipment_id,
                            carrier_name,
                            origin_hub,
                            destination_site,
                            sensor_timestamp,
                            temp_celsius,
                            compliance_status
                        )
                        VALUES (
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

        # Calculate processing summary
        safe_count = sum(
            record["compliance_status"] == "SAFE"
            for record in records
        )

        breach_count = sum(
            record["compliance_status"] == "EXCURSION_BREACH"
            for record in records
        )

        logging.info("JSON processing completed")
        logging.info("Total JSON rows persisted: %d", len(records))
        logging.info("SAFE readings: %d", safe_count)
        logging.info("EXCURSION_BREACH readings: %d", breach_count)

    except Exception:
        logging.exception("JSON processing failed")
        raise

    finally:
        engine.dispose()


# ------------------------------------------------------------
# MAIN EXECUTION
# ------------------------------------------------------------

if __name__ == "__main__":
    process_json()
