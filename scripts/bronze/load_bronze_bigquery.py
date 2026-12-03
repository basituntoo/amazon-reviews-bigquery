import argparse
import csv
import logging
import os
import sys
from pathlib import Path

from google.api_core.exceptions import NotFound
from google.cloud import bigquery

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "amazon-reviews-data-warehouse")
DATASET_ID = "bronze"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "bronze_ingestion.log"

FILES = [
    {
        "name": "reviews_Clothing_Shoes_and_Jewelry_5.csv",
        "table": "raw_reviews",
        "staging_table": "_stg_raw_reviews",
        "baseline_rows": 278677,
        "key_columns": ["reviewerID", "asin", "unixReviewTime"],
        "expected_headers": [
            "", "reviewerID", "asin", "reviewerName", "helpful",
            "reviewText", "overall", "summary", "unixReviewTime", "reviewTime",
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
        "staging_table": "_stg_raw_product_metadata",
        "baseline_rows": 23033,
        "key_columns": ["asin"],
        "expected_headers": [
            "metadataid", "asin", "salesrank", "imurl", "categories",
            "title", "description", "price", "related", "brand",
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


logger = logging.getLogger(__name__)


def inspect_csv(file_config):
    """Validate a source CSV; baseline row counts are informational only."""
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

        key_indexes = [
            headers.index(column_name)
            for column_name in file_config["key_columns"]
        ]

        for record_number, row in enumerate(reader, start=1):
            if len(row) != len(headers):
                raise ValueError(
                    f"Invalid column count in {file_path.name}, "
                    f"CSV record {record_number}: expected {len(headers)}, "
                    f"got {len(row)}"
                )

            for column_name, column_index in zip(
                file_config["key_columns"], key_indexes
            ):
                if not row[column_index].strip():
                    raise ValueError(
                        f"Missing required key '{column_name}' in "
                        f"{file_path.name}, CSV record {record_number}"
                    )
            row_count += 1

    if row_count == 0:
        raise ValueError(f"Source file contains no data records: {file_path.name}")

    baseline_rows = file_config["baseline_rows"]
    if row_count != baseline_rows:
        logger.info(
            "Source row count differs from original baseline: %s | "
            "Baseline: %s | Current: %s",
            file_path.name, baseline_rows, row_count,
        )

    logger.info("CSV validation passed: %s | Records: %s", file_path.name, row_count)
    return file_path, row_count


def build_bigquery_schema(file_config):
    return [
        bigquery.SchemaField(column_name, field_type)
        for column_name, field_type in file_config["expected_schema"]
    ]


def normalize_bigquery_type(field_type):
    """Normalise equivalent BigQuery type names before comparing schemas."""
    aliases = {
        "INTEGER": "INT64",
        "FLOAT": "FLOAT64",
        "BOOLEAN": "BOOL",
        "RECORD": "STRUCT",
    }
    normalized_type = field_type.strip().upper()
    return aliases.get(normalized_type, normalized_type)


def validate_or_create_target_tables(client):
    """Validate target schemas and create missing empty target tables.

    Existing target rows are never truncated or replaced.
    """
    destinations = {}

    for file_config in FILES:
        table_id = f"{PROJECT_ID}.{DATASET_ID}.{file_config['table']}"
        try:
            table = client.get_table(table_id)
            logger.info(
                "Found target table: %s | Existing rows: %s",
                table_id, table.num_rows,
            )
        except NotFound:
            table = bigquery.Table(
                table_id, schema=build_bigquery_schema(file_config)
            )
            table = client.create_table(table)
            logger.info("Created empty target table: %s", table_id)

        actual_schema = [
            (field.name, normalize_bigquery_type(field.field_type))
            for field in table.schema
        ]
        expected_schema = [
            (name, normalize_bigquery_type(field_type))
            for name, field_type in file_config["expected_schema"]
        ]
        if actual_schema != expected_schema:
            raise ValueError(
                f"Schema mismatch in {table_id}.\n"
                f"Expected: {expected_schema}\n"
                f"Found: {actual_schema}"
            )
        destinations[file_config["table"]] = table_id

    return destinations


def load_to_staging(client, file_config, file_path, expected_rows, location):
    """Replace only the staging table with the current source-file contents."""
    staging_id = f"{PROJECT_ID}.{DATASET_ID}.{file_config['staging_table']}"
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
        create_disposition=bigquery.CreateDisposition.CREATE_IF_NEEDED,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )

    logger.info("Loading %s records into staging table %s", expected_rows, staging_id)
    with file_path.open("rb") as source_file:
        job = client.load_table_from_file(
            source_file, staging_id, job_config=job_config, location=location
        )
    job.result()

    if job.errors:
        raise RuntimeError(f"Staging load failed for {staging_id}: {job.errors}")

    staged_table = client.get_table(staging_id)
    if staged_table.num_rows != expected_rows:
        raise RuntimeError(
            f"Staging row-count mismatch for {staging_id}. "
            f"Expected {expected_rows}, found {staged_table.num_rows}"
        )

    logger.info(
        "Staging load successful: %s | Rows: %s",
        staging_id, staged_table.num_rows,
    )
    return staging_id


REVIEW_COLUMNS = [
    "int64_field_0", "reviewerID", "asin", "reviewerName", "helpful",
    "reviewText", "overall", "summary", "unixReviewTime", "reviewTime",
]
# Best available natural review key in this dataset. The source has no
# documented immutable review ID; the generated CSV index is not stable.
REVIEW_FINGERPRINT_COLUMNS = ["reviewerID", "asin", "unixReviewTime"]
METADATA_COLUMNS = [
    "metadataid", "asin", "salesrank", "imurl", "categories",
    "title", "description", "price", "related", "brand",
]


def review_fingerprint(alias):
    """Build a stable SHA-256 fingerprint, excluding the generated CSV index."""
    fields = ", ".join(
        f"{alias}.{column} AS {column}"
        for column in REVIEW_FINGERPRINT_COLUMNS
    )
    return f"TO_HEX(SHA256(TO_JSON_STRING(STRUCT({fields}))))"


def build_review_merge_sql(project_id=PROJECT_ID):
    target = f"`{project_id}.{DATASET_ID}.raw_reviews`"
    staging = f"`{project_id}.{DATASET_ID}._stg_raw_reviews`"
    insert_columns = ", ".join(REVIEW_COLUMNS)
    insert_values = ", ".join(f"S.{column}" for column in REVIEW_COLUMNS)
    immutable_columns = {
        "int64_field_0", "reviewerID", "asin", "unixReviewTime"
    }
    update_columns = [
        column for column in REVIEW_COLUMNS if column not in immutable_columns
    ]
    update_values = ",\n        ".join(
        f"{column} = S.{column}" for column in update_columns
    )
    target_values = ", ".join(
        f"T.{column} AS {column}" for column in update_columns
    )
    source_values = ", ".join(
        f"S.{column} AS {column}" for column in update_columns
    )

    return f"""
MERGE {target} AS T
USING (
    SELECT *
    FROM (
        SELECT S.*, {review_fingerprint("S")} AS _row_hash
        FROM {staging} AS S
    )
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY _row_hash
        ORDER BY int64_field_0
    ) = 1
) AS S
ON {review_fingerprint("T")} = S._row_hash
WHEN MATCHED AND
    TO_JSON_STRING(STRUCT({target_values}))
    IS DISTINCT FROM
    TO_JSON_STRING(STRUCT({source_values}))
THEN UPDATE SET
        {update_values}
WHEN NOT MATCHED THEN
    INSERT ({insert_columns})
    VALUES ({insert_values})
"""


def build_metadata_merge_sql(project_id=PROJECT_ID):
    target = f"`{project_id}.{DATASET_ID}.raw_product_metadata`"
    staging = f"`{project_id}.{DATASET_ID}._stg_raw_product_metadata`"
    insert_columns = ", ".join(METADATA_COLUMNS)
    insert_values = ", ".join(f"S.{column}" for column in METADATA_COLUMNS)
    update_values = ",\n        ".join(
        f"{column} = S.{column}"
        for column in METADATA_COLUMNS
        if column != "asin"
    )
    target_struct = ", ".join(
        f"T.{column} AS {column}" for column in METADATA_COLUMNS
    )
    source_struct = ", ".join(
        f"S.{column} AS {column}" for column in METADATA_COLUMNS
    )

    return f"""
MERGE {target} AS T
USING (
    SELECT *
    FROM {staging}
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY asin
        ORDER BY metadataid DESC
    ) = 1
) AS S
ON T.asin = S.asin
WHEN MATCHED AND
    TO_JSON_STRING(STRUCT({target_struct}))
    IS DISTINCT FROM
    TO_JSON_STRING(STRUCT({source_struct}))
THEN UPDATE SET
        {update_values}
WHEN NOT MATCHED THEN
    INSERT ({insert_columns})
    VALUES ({insert_values})
"""


def run_merge(client, sql, description, location, staged_rows):
    logger.info("Starting incremental merge: %s", description)
    job = client.query(sql, location=location)
    job.result()

    if job.errors:
        raise RuntimeError(f"Incremental merge failed for {description}: {job.errors}")

    affected_rows = job.num_dml_affected_rows or 0
    logger.info(
        "Incremental merge completed: %s | Staged rows: %s | "
        "Rows inserted or updated: %s",
        description, staged_rows, affected_rows,
    )
    return affected_rows


def verify_target_tables(client, location):
    """Report final row counts and detect pre-existing duplicate business keys.

    This check does not delete or rewrite existing records. Any duplicates
    are reported for investigation so existing Bronze data is preserved.
    """
    review_table = f"`{PROJECT_ID}.{DATASET_ID}.raw_reviews`"
    metadata_table = f"`{PROJECT_ID}.{DATASET_ID}.raw_product_metadata`"

    review_sql = f"""
    SELECT
        COUNT(*) AS row_count,
        COUNT(DISTINCT TO_JSON_STRING(
            STRUCT(reviewerID, asin, unixReviewTime)
        )) AS unique_key_count
    FROM {review_table}
    """
    metadata_sql = f"""
    SELECT
        COUNT(*) AS row_count,
        COUNT(DISTINCT asin) AS unique_key_count
    FROM {metadata_table}
    """

    for table_name, sql in [
        ("raw_reviews", review_sql),
        ("raw_product_metadata", metadata_sql),
    ]:
        result = next(iter(client.query(sql, location=location).result()))
        duplicate_count = result.row_count - result.unique_key_count
        logger.info(
            "Final target verification: %s | Rows: %s | Unique keys: %s",
            table_name, result.row_count, result.unique_key_count,
        )
        if duplicate_count:
            logger.warning(
                "Existing duplicate business keys detected in %s: %s. "
                "No existing records were deleted.",
                table_name, duplicate_count,
            )
        else:
            logger.info("Duplicate-key check passed: %s", table_name)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Validate Amazon Reviews CSV files and incrementally merge "
            "them into BigQuery Bronze."
        )
    )
    parser.add_argument(
        "--load",
        action="store_true",
        help="Load staging tables and merge new/changed records into Bronze.",
    )
    args = parser.parse_args()

    logger.info("Amazon Reviews incremental ingestion started.")
    inspected_files = [
        (file_config, *inspect_csv(file_config))
        for file_config in FILES
    ]

    if not args.load:
        logger.info("DRY RUN COMPLETE. No BigQuery changes were made.")
        for file_config, file_path, row_count in inspected_files:
            logger.info(
                "%s -> %s.%s | %s records",
                file_path.name, DATASET_ID, file_config["table"], row_count,
            )
        return

    client = bigquery.Client(project=PROJECT_ID)
    dataset = client.get_dataset(f"{PROJECT_ID}.{DATASET_ID}")
    location = dataset.location
    validate_or_create_target_tables(client)

    # Load both staging tables successfully before changing either target.
    for file_config, file_path, row_count in inspected_files:
        load_to_staging(client, file_config, file_path, row_count, location)

    review_rows = next(
        count for config, _, count in inspected_files
        if config["table"] == "raw_reviews"
    )
    metadata_rows = next(
        count for config, _, count in inspected_files
        if config["table"] == "raw_product_metadata"
    )

    run_merge(
        client, build_review_merge_sql(), "raw_reviews", location, review_rows
    )
    run_merge(
        client, build_metadata_merge_sql(),
        "raw_product_metadata", location, metadata_rows,
    )

    verify_target_tables(client, location)
    logger.info("Amazon Reviews incremental ingestion completed successfully.")
    logger.info("Permanent Bronze target tables were never truncated or replaced.")


if __name__ == "__main__":
    try:
        configure_logging()
        main()
    except Exception:
        logger.exception("INGESTION FAILED")
        sys.exit(1)
