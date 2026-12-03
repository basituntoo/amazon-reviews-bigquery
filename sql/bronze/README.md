# Bronze Layer

The Bronze layer stores the original Amazon source data in BigQuery with minimal transformations.

## Source files and destination tables

| Source file | BigQuery table | Original baseline rows |
|---|---|---:|
| reviews_Clothing_Shoes_and_Jewelry_5.csv | bronze.raw_reviews | 278,677 |
| metadata_category_clothing_shoes_and_jewelry_only.csv | bronze.raw_product_metadata | 23,033 |

## Ingestion

The files are ingested by the reusable Python staging-and-merge loader at scripts/bronze/load_bronze_bigquery.py.

The loader validates source file existence, exact headers, row structure and required business keys; uses explicit BigQuery schemas; creates missing Bronze target tables in the existing bronze dataset; loads each source into a reusable staging table; and uses BigQuery MERGE to insert new reviews, prevent repeated review records and upsert product metadata by ASIN. Only staging tables are replaced. Permanent Bronze target tables are never truncated. Activity is logged to the console and logs/bronze_ingestion.log.

Run without arguments for local validation only:

    python scripts/bronze/load_bronze_bigquery.py

Run with --load to stage the files and incrementally merge records into the target tables:

    python scripts/bronze/load_bronze_bigquery.py --load

The target BigQuery bronze dataset must already exist. The script does not create datasets. Re-running the same input is designed to be safe.

See docs/setup_and_execution.md for authentication and full instructions.

## Purpose

Preserve the source data so that downstream transformations can be reproduced and validated.
