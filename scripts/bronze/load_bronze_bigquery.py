import argparse
import csv
import logging
import os
import sys
from pathlib import Path

from google.api_core.exceptions import NotFound
from google.cloud import bigquery


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "amazon-reviews-data-warehouse")
DATASET_ID = "bronze"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "bronze_ingestion.log"


# --------------------------------------------------
# 2. SOURCE FILES, EXPECTED COUNTS AND SCHEMAS
# --------------------------------------------------

FILES = [
    {
        "name": "reviews_Clothing_Shoes_and_Jewelry_5.csv",
        "table": "raw_reviews",
        "expected_rows": 278677,
        "expected_headers": [
            "",
            "reviewerID",
            "asin",
            "reviewerName",
            "helpful",
            "reviewText",
            "overall",
            "summary",
            "unixReviewTime",
            "reviewTime",
        ],
        "expected_schema": [
            ("int64_field_0", "INT64"),
            ("reviewerID", "STRING"),
            ("asin", "STRING"),
            ("reviewerName", "STRING"),
            ("helpful", "STRING"),
            ("reviewText", "STRING"),
            ("overall", "FLOAT64"),
            ("summary", "STRING"),
            ("unixReviewTime", "INT64"),
            ("reviewTime", "STRING"),
        ],
    },
    {
        "name": "metadata_category_clothing_shoes_and_jewelry_only.csv",
        "table": "raw_product_metadata",
        "expected_rows": 23033,
        "expected_headers": [
            "metadataid",
            "asin",
            "salesrank",
            "imurl",
            "categories",
            "title",
            "description",
            "price",
            "related",
            "brand",
        ],
        "expected_schema": [
            ("metadataid", "INT64"),
            ("asin", "STRING"),
            ("salesrank", "STRING"),
            ("imurl", "STRING"),
            ("categories", "STRING"),
            ("title", "STRING"),
            ("description", "STRING"),
            ("price", "FLOAT64"),
            ("related", "STRING"),
            ("brand", "STRING"),
        ],
    },
]


# --------------------------------------------------
# 3. LOGGING
# --------------------------------------------------

def configure_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )

    return logging.getLogger(__name__)


logger = logging.getLogger(__name__)


# --------------------------------------------------
# 4. VALIDATE AND COUNT CSV RECORDS
# --------------------------------------------------

def inspect_csv(file_config):
    file_path = RAW_DATA_DIR / file_config["name"]

    if not file_path.is_file():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    logger.info("Inspecting file: %s", file_path.name)

    row_count = 0

    with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.reader(csv_file, strict=True)
        headers = next(reader, None)

        if headers != file_config["expected_headers"]:
            raise ValueError(
                f"Unexpected CSV headers in {file_path.name}.\n"
                f"Expected: {file_config['expected_headers']}\n"
                f"Found: {headers}"
            )

        expected_columns = len(headers)

        for record_number, row in enumerate(reader, start=1):
            if len(row) != expected_columns:
                raise ValueError(
                    f"Invalid column count in {file_path.name}, "
                    f"CSV record {record_number}: expected "
                    f"{expected_columns}, got {len(row)}"
                )
            row_count += 1

    logger.info(
        "CSV structure valid: %s | Records: %s",
        file_path.name,
        row_count,
    )

    expected_rows = file_config["expected_rows"]
    if row_count != expected_rows:
        raise ValueError(
            f"Record-count mismatch in {file_path.name}. "
            f"Expected {expected_rows}, found {row_count}."
        )

    logger.info(
        "Record-count check passed: expected %s, found %s",
        expected_rows,
        row_count,
    )

    return file_path, row_count


# --------------------------------------------------
# 5. BIGQUERY SCHEMA AND DESTINATION VALIDATION
# --------------------------------------------------

def build_bigquery_schema(file_config):
    return [
        bigquery.SchemaField(column_name, field_type)
        for column_name, field_type in file_config["expected_schema"]
    ]


def normalize_bigquery_type(field_type):
    """Return a canonical BigQuery type name for schema comparisons.

    BigQuery exposes some types using aliases, for example INTEGER instead
    of INT64 and FLOAT instead of FLOAT64. These names represent the same
    underlying types and must not cause a false schema mismatch.
    """
    aliases = {
        "INTEGER": "INT64",
        "FLOAT": "FLOAT64",
        "BOOLEAN": "BOOL",
        "RECORD": "STRUCT",
    }
    normalized_type = field_type.strip().upper()
    return aliases.get(normalized_type, normalized_type)


def check_or_create_destinations(client, replace_existing):
    """Validate existing tables or create missing empty Bronze tables.

    The Bronze dataset must already exist. This function never creates or
    replaces a dataset. Existing populated tables are protected unless the
    caller explicitly supplies --replace-existing.
    """
    destinations = {}

    for file_config in FILES:
        table_id = (
            f"{PROJECT_ID}.{DATASET_ID}.{file_config['table']}"
        )

        try:
            table = client.get_table(table_id)
            logger.info(
                "Found destination: %s | Existing rows: %s",
                table_id,
                table.num_rows,
            )
        except NotFound:
            table = bigquery.Table(
                table_id,
                schema=build_bigquery_schema(file_config),
            )
            table = client.create_table(table)
            logger.info("Created empty Bronze table: %s", table_id)

        actual_schema = [
            (field.name, normalize_bigquery_type(field.field_type))
            for field in table.schema
        ]
        expected_schema = [
            (column_name, normalize_bigquery_type(field_type))
            for column_name, field_type in file_config["expected_schema"]
        ]

        if actual_schema != expected_schema:
            raise ValueError(
                f"Schema mismatch in {table_id}.\n"
                f"Expected: {expected_schema}\n"
                f"Found: {actual_schema}"
            )

        logger.info("Schema validation passed: %s", table_id)

        if table.num_rows and not replace_existing:
            raise RuntimeError(
                f"{table_id} already contains {table.num_rows} rows. "
                "Refusing to overwrite existing data. "
                "Use --replace-existing only when replacement is intended."
            )

        destinations[file_config["table"]] = table_id

    return destinations


# --------------------------------------------------
# 6. LOAD CSV FILE INTO BIGQUERY
# --------------------------------------------------

def load_csv(client, file_config, file_path, expected_rows, table_id,
             replace_existing):
    write_disposition = (
        bigquery.WriteDisposition.WRITE_TRUNCATE
        if replace_existing
        else bigquery.WriteDisposition.WRITE_EMPTY
    )

    job_config = bigquery.LoadJobConfig(
        schema=build_bigquery_schema(file_config),
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=False,
        allow_quoted_newlines=True,
        encoding="UTF-8",
        field_delimiter=",",
        quote_character='"',
        max_bad_records=0,
        create_disposition=bigquery.CreateDisposition.CREATE_NEVER,
        write_disposition=write_disposition,
    )

    logger.info("Starting BigQuery load: %s -> %s", file_path.name, table_id)

    with file_path.open("rb") as source_file:
        job = client.load_table_from_file(
            source_file,
            table_id,
            job_config=job_config,
        )

    job.result()

    if job.errors:
        raise RuntimeError(f"BigQuery load errors for {table_id}: {job.errors}")

    table = client.get_table(table_id)
    if table.num_rows != expected_rows:
        raise RuntimeError(
            f"Row-count mismatch for {table_id}. "
            f"Expected {expected_rows}, found {table.num_rows}"
        )

    logger.info("LOAD SUCCESSFUL: %s | Rows: %s", table_id, table.num_rows)


# --------------------------------------------------
# 7. MAIN EXECUTION
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Validate and load the Amazon Reviews CSV files into BigQuery Bronze."
    )
    parser.add_argument(
        "--load",
        action="store_true",
        help="Execute actual BigQuery load jobs. Without this flag, run validation only.",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="Replace existing Bronze table data. Requires --load.",
    )
    args = parser.parse_args()

    if args.replace_existing and not args.load:
        parser.error("--replace-existing requires --load.")

    logger.info("Amazon Reviews BigQuery ingestion started.")

    # Validate both local source files before making any BigQuery changes.
    inspected_files = [
        (file_config, *inspect_csv(file_config))
        for file_config in FILES
    ]

    if not args.load:
        logger.info("DRY RUN COMPLETE. No BigQuery changes were made.")
        for file_config, file_path, row_count in inspected_files:
            logger.info(
                "%s -> %s.%s | %s records",
                file_path.name,
                DATASET_ID,
                file_config["table"],
                row_count,
            )
        return

    # Connect only when the user explicitly requests a load.
    client = bigquery.Client(project=PROJECT_ID)

    # Check/create both destination tables before starting either load.
    destinations = check_or_create_destinations(
        client,
        args.replace_existing,
    )

    for file_config, file_path, row_count in inspected_files:
        load_csv(
            client,
            file_config,
            file_path,
            row_count,
            destinations[file_config["table"]],
            args.replace_existing,
        )

    logger.info("BigQuery ingestion completed successfully.")


if __name__ == "__main__":
    try:
        configure_logging()
        main()
    except Exception:
        logger.exception("INGESTION FAILED")
        sys.exit(1)
