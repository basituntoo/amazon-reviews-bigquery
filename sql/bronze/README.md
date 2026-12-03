# Bronze Layer

The Bronze layer stores the original Amazon source data in BigQuery with minimal transformations.

## Source files and destination tables

| Source file | BigQuery table | Original baseline rows |
|---|---|---:|
| reviews_Clothing_Shoes_and_Jewelry_5.csv | bronze.raw_reviews | 278,677 |
| metadata_category_clothing_shoes_and_jewelry_only.csv | bronze.raw_product_metadata | 23,033 |

## Ingestion

The files are ingested by the reusable Python staging-and-CTAS loader at scripts/bronze/load_bronze_bigquery.py.

The loader validates source file existence, exact headers, row structure and required business keys; uses explicit BigQuery schemas; creates missing Bronze target tables in the existing bronze dataset; loads each source into a reusable staging table; and uses CREATE OR REPLACE TABLE AS SELECT to combine existing and staged rows, deduplicate reviews by the composite review key, and upsert product metadata by ASIN. Staging tables are replaced on each run, and permanent target tables are rebuilt from the combined data. This approach avoids BigQuery Sandbox's DML restriction on MERGE. Activity is logged to the console and logs/bronze_ingestion.log.

Run without arguments for local validation only:

    python scripts/bronze/load_bronze_bigquery.py

Run with --load to stage the files and incrementally upsert records into the target tables using CTAS:

    python scripts/bronze/load_bronze_bigquery.py --load

The target BigQuery bronze dataset must already exist. The script does not create datasets. Re-running the same input is designed to be safe.

See docs/setup_and_execution.md for authentication and full instructions.

## Purpose

Preserve the source data so that downstream transformations can be reproduced and validated.
