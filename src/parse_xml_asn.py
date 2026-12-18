
import logging
import configparser
import xml.etree.ElementTree as ET
from pathlib import Path
from sqlalchemy import create_engine, text


# 1. Load configuration
config = configparser.ConfigParser()
config.read("config/settings.ini")

xml_file = Path(config["paths"]["xml_input_file"])
sql_file = Path(config["paths"]["sql_init_file"])
log_file = Path(config["paths"]["log_file"])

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
engine = create_engine(database_url)


# 4. Initialize database tables
with engine.begin() as conn:
    sql_commands = sql_file.read_text(encoding="utf-8")

    for command in sql_commands.split(";"):
        if command.strip():
            conn.execute(text(command))

logger.info("Database tables initialized")


# 5. Parse XML document
try:
    tree = ET.parse(xml_file)
    root = tree.getroot()

except ET.ParseError as err:
    logger.error("Invalid XML document: %s", err)
    raise SystemExit(1)


# 6. Extract shipment information
asn_id = root.get("asn_id")
supplier_name = root.get("supplier")

shipment_header = root.find("ShipmentHeader")
dispatch_date = shipment_header.get("dispatch_date")


# 7. Extract and flatten line items
records = []

for item in root.findall("./Items/Item"):

    drug_code = item.findtext("drug_code", default="").strip()
    batch_no = item.findtext("batch_no", default="").strip()

    shipped_vials = int(
        item.findtext("shipped_vials", default="0").strip()
    )

    unit_cost_usd = float(
        item.findtext("unit_cost_usd", default="0").strip()
    )

    line_total_usd = round(
        shipped_vials * unit_cost_usd, 2
    )

    records.append({
        "asn_id": asn_id,
        "supplier_name": supplier_name,
        "dispatch_date": dispatch_date,
        "drug_code": drug_code,
        "batch_no": batch_no,
        "shipped_vials": shipped_vials,
        "unit_cost_usd": unit_cost_usd,
        "line_total_usd": line_total_usd
    })


# 8. Load records into database
with engine.begin() as conn:

    conn.execute(text("DELETE FROM stg_xml_supplier_asn"))

    if records:
        conn.execute(
            text("""
                INSERT INTO stg_xml_supplier_asn
                (
                    asn_id,
                    supplier_name,
                    dispatch_date,
                    drug_code,
                    batch_no,
                    shipped_vials,
                    unit_cost_usd,
                    line_total_usd
                )
                VALUES
                (
                    :asn_id,
                    :supplier_name,
                    :dispatch_date,
                    :drug_code,
                    :batch_no,
                    :shipped_vials,
                    :unit_cost_usd,
                    :line_total_usd
                )
            """),
            records
        )


# 9. Calculate total shipment value
total_value = sum(
    record["line_total_usd"] for record in records
)

logger.info("XML processing completed")
logger.info("Total rows persisted: %s", len(records))
logger.info("Total ASN shipment value: $%.2f", total_value)

engine.dispose()
