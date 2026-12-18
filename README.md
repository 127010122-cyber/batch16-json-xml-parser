# Batch 16 – JSON & XML Parser (Life Sciences)

## 1. Project Overview

This project focuses on parsing semi-structured JSON and XML data received from pharmaceutical supply-chain systems.

It extracts useful information, transforms nested data into structured records, validates temperature compliance, calculates shipment values, and stores the processed data in an SQLite database.

## 2. Core Objectives

- Parse nested JSON cold-chain telemetry data.
- Extract shipment and sensor information.
- Identify temperature compliance breaches.
- Parse XML Advance Shipping Notice (ASN) files.
- Calculate the total value of each shipment item.
- Store processed records in database staging tables.
- Maintain execution logs for monitoring and verification.

## 3. Technologies Used

- Python 3.10+
- JSON
- XML ElementTree
- SQLAlchemy
- SQLite
- Pandas
- Logging
- ConfigParser

## 4. Project Structure

```text
batch16-json-xml-parser/
│
├── config/
│   ├── settings.ini
│   └── settings.example.ini
│
├── data/
│   ├── incoming/
│   │   ├── cold_chain_telemetry.json
│   │   └── supplier_asn.xml
│   └── pharma_ops.db
│
├── logs/
│   └── json_xml_parser.log
│
├── sql/
│   └── create_semi_structured_tables.sql
│
├── src/
│   ├── parse_json_telemetry.py
│   └── parse_xml_asn.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

## 5. JSON Processing – Cold Chain Telemetry

The JSON parser extracts shipment details, carrier information, destination details, and temperature readings.

### Temperature Compliance Rules

- Minimum safe temperature: 2.0°C
- Maximum safe temperature: 8.0°C
- Readings within the range are classified as `SAFE`.
- Readings outside the range are classified as `EXCURSION_BREACH`.

### Processing Results

| Metric | Result |
|---|---:|
| Total records processed | 4 |
| Safe readings | 2 |
| Temperature excursions | 2 |

## 6. XML Processing – Supplier ASN

The XML parser extracts Advance Shipping Notice information, including:

- ASN ID
- Supplier name
- Dispatch date
- Drug code
- Batch number
- Shipped vial quantity
- Unit cost

It calculates the line total using:

`Line Total = Shipped Vials × Unit Cost`

### Processing Results

| Drug Code | Shipped Vials | Unit Cost ($) | Line Total ($) |
|---|---:|---:|---:|
| DRG-01 | 100 | 950.00 | 95,000.00 |
| DRG-02 | 50 | 680.00 | 34,000.00 |
| DRG-04 | 80 | 420.00 | 33,600.00 |
| **Total** | **230** | | **162,600.00** |

## 7. Database Storage

The processed data is stored in two staging tables:

- `stg_json_cold_chain`
- `stg_xml_supplier_asn`

SQLAlchemy is used for database connectivity and transactional data insertion.

SQLite is used as the local database.

## 8. Logging

The project uses Python's logging module to record:

- Database table initialization
- JSON processing completion
- XML processing completion
- Number of records persisted
- Temperature excursion count
- Total ASN shipment value

Log file: `logs/json_xml_parser.log`

## 9. How to Run the Project

### Step 1: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Run the JSON parser

```bash
python src/parse_json_telemetry.py
```

### Step 3: Run the XML parser

```bash
python src/parse_xml_asn.py
```

### Step 4: Verify database records

```bash
python -c "import sqlite3; c=sqlite3.connect('data/pharma_ops.db'); print('JSON rows:', c.execute('SELECT COUNT(*) FROM stg_json_cold_chain').fetchone()[0]); print('XML rows:', c.execute('SELECT COUNT(*) FROM stg_xml_supplier_asn').fetchone()[0]); c.close()"
```

## 10. Final Outcome

The project successfully processes JSON and XML feeds, identifies cold-chain temperature excursions, calculates supplier shipment values, and stores structured records in SQLite.

**Final Validation:**
- JSON records stored: 4
- XML records stored: 3
- Total records stored: 7
- Temperature excursions detected: 2
- Total ASN shipment value: $162,600.00

The implementation demonstrates semi-structured data parsing, data transformation, compliance validation, database integration, and operational logging in a Life Sciences supply-chain workflow.