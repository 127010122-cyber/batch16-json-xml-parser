
# ============================================================
#                    BATCH 16 - TASK 4
#                 XML SUPPLIER ASN PARSER
# ============================================================
# Author      : Shiny Alina W
# Date        : 17-12-2026
# Objective   :
#     To parse hierarchical XML supplier Advance Shipping
#     Notice (ASN) data, extract shipment and item details,
#     calculate line-item values, and store the flattened
#     records in PostgreSQL.
#
# Pseudocode :
#     1. Import required Python libraries.
#     2. Load database and file path configurations.
#     3. Configure logging for console and log file.
#     4. Initialize PostgreSQL staging tables.
#     5. Parse the incoming XML document.
#     6. Extract ASN and supplier details from root attributes.
#     7. Extract dispatch date from ShipmentHeader.
#     8. Read all nested Item elements.
#     9. Extract drug, batch, vial and unit-cost details.
#    10. Calculate each line-item total.
#    11. Insert records using a database transaction.
#    12. Log total rows and shipment valuation.
# ============================================================

import logging
import xml.etree.ElementTree as ET

from sqlalchemy import text

from parse_json_telemetry import (
    load_config,
    get_engine,
    setup_logging,
    initialize_tables,
    BASE_DIR
)


# ------------------------------------------------------------
# XML PROCESSING
# ------------------------------------------------------------

def process_xml():

    config = load_config()
    setup_logging(config)

    logging.info("XML processing started")

    engine = get_engine(config)

    try:
        initialize_tables(engine, config)
        logging.info("Database tables initialized")

        xml_file = BASE_DIR / config["paths"]["xml_input_file"]

        # Parse XML document
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()

        except ET.ParseError as error:
            logging.error("Invalid XML document: %s", error)
            return

        # Extract root-level attributes
        asn_id = root.get("asn_id")
        supplier_name = root.get("supplier")

        # Extract shipment header
        shipment_header = root.find("ShipmentHeader")

        if shipment_header is None:
            raise ValueError("ShipmentHeader element is missing")

        dispatch_date = shipment_header.get("dispatch_date")

        records = []

        # Extract nested line items
        for item in root.findall("./Items/Item"):

            drug_code = item.findtext("drug_code", default="").strip()
            batch_no = item.findtext("batch_no", default="").strip()

            shipped_vials = int(
                item.findtext("shipped_vials", default="0")
            )

            unit_cost_usd = float(
                item.findtext("unit_cost_usd", default="0")
            )

            # Calculate line-item valuation
            line_total_usd = round(
                shipped_vials * unit_cost_usd, 2
            )

            record = {
                "asn_id": asn_id,
                "supplier_name": supplier_name,
                "dispatch_date": dispatch_date,
                "drug_code": drug_code,
                "batch_no": batch_no,
                "shipped_vials": shipped_vials,
                "unit_cost_usd": unit_cost_usd,
                "line_total_usd": line_total_usd
            }

            records.append(record)

        # Transactional database insertion
        with engine.begin() as connection:

            connection.execute(
                text(
                    "TRUNCATE TABLE "
                    "stg_xml_supplier_asn RESTART IDENTITY"
                )
            )

            if records:
                connection.execute(
                    text("""
                        INSERT INTO stg_xml_supplier_asn (
                            asn_id,
                            supplier_name,
                            dispatch_date,
                            drug_code,
                            batch_no,
                            shipped_vials,
                            unit_cost_usd,
                            line_total_usd
                        )
                        VALUES (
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

        # Calculate total shipment valuation
        total_rows = len(records)

        total_asn_value = sum(
            record["line_total_usd"] for record in records
        )

        logging.info("XML processing completed")
        logging.info("Total XML rows persisted: %d", total_rows)
        logging.info(
            "Total ASN valuation: $%.2f",
            total_asn_value
        )

    except Exception:
        logging.exception("XML processing failed")
        raise

    finally:
        engine.dispose()


# ------------------------------------------------------------
# MAIN EXECUTION
# ------------------------------------------------------------

if __name__ == "__main__":
    process_xml()
