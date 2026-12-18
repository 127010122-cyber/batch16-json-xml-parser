
# Batch 16 - Task 4: JSON and XML Feed Parser

## Project Objective

To parse semi-structured JSON and XML files, extract relevant pharmaceutical supply-chain information, transform nested data into relational records, and store the processed data in PostgreSQL.

## Technologies Used

- Python
- PostgreSQL
- pgAdmin 4
- SQLAlchemy
- psycopg2
- JSON
- XML

## Project Structure

```text
batch16-json-xml-parser/
├── config/
├── data/
│   └── incoming/
├── logs/
├── sql/
├── src/
├── .gitignore
├── README.md
└── requirements.txt
```

## Key Features

### 1. JSON Cold-Chain Telemetry Parser

- Reads nested JSON shipment data.
- Extracts carrier, route and sensor details.
- Flattens multiple sensor readings into individual records.
- Validates temperatures against the safe range of 2.0°C to 8.0°C.
- Classifies readings as SAFE or EXCURSION_BREACH.
- Stores processed records in PostgreSQL.

### 2. XML Supplier ASN Parser

- Reads hierarchical XML supplier shipment data.
- Extracts ASN, supplier and dispatch information.
- Extracts drug codes, batch numbers and shipped quantities.
- Calculates line-item values.
- Stores processed records in PostgreSQL.

## Database Tables

| Table Name | Purpose |
|---|---|
| stg_json_cold_chain | Stores flattened JSON telemetry records |
| stg_xml_supplier_asn | Stores extracted XML supplier ASN records |

## Execution Steps

### Step 1: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Run JSON parser

```bash
python src/parse_json_telemetry.py
```

### Step 3: Run XML parser

```bash
python src/parse_xml_asn.py
```

## Expected Results

### JSON Processing

- Total records: 4
- SAFE readings: 2
- EXCURSION_BREACH readings: 2

### XML Processing

- Total records: 3
- Total ASN valuation: $162,600.00

## Logging

Processing information, record counts, compliance results and errors are recorded in:

```text
logs/json_xml_parser.log
```

## GitHub Repository

https://github.com/127010122-cyber/batch16-json-xml-parser
