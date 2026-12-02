# Bronze Layer

The Bronze layer stores the original Amazon source data in BigQuery with minimal transformations.

## Source files and destination tables

| Source file | BigQuery table | Expected rows |
|---|---|---:|
| reviews_Clothing_Shoes_and_Jewelry_5.csv | bronze.raw_reviews | 278,677 |
| metadata_category_clothing_shoes_and_jewelry_only.csv | bronze.raw_product_metadata | 23,033 |

## Ingestion

The files are ingested by the reusable Python batch loader at scripts/bronze/load_bronze_bigquery.py.

The loader validates source file existence, exact headers, row structure and expected record counts; uses explicit BigQuery schemas; creates missing Bronze tables in the existing bronze dataset; supports quoted newlines in the metadata CSV; loads the files as BigQuery batch jobs; checks destination schemas and final row counts; logs activity to the console and logs/bronze_ingestion.log; and refuses to overwrite populated tables unless --replace-existing is explicitly supplied.

Run without arguments for local validation only:

    python scripts/bronze/load_bronze_bigquery.py

Run with --load only when the target tables are empty or do not exist:

    python scripts/bronze/load_bronze_bigquery.py --load

The target BigQuery bronze dataset must already exist. The script does not create datasets.

See docs/setup_and_execution.md for authentication and full instructions.

## Purpose

Preserve the source data so that downstream transformations can be reproduced and validated.
