# Live Bronze Ingestion Test Results

## Purpose

This document records the live execution evidence for the Bronze ingestion script:

`scripts/bronze/load_bronze_bigquery.py`

The tests were run against the BigQuery project `amazon-reviews-data-warehouse` on 3 December 2026.

## Source files and validated input counts

| Source file | Validated records |
|---|---:|
| `reviews_Clothing_Shoes_and_Jewelry_5.csv` | 278,677 |
| `metadata_category_clothing_shoes_and_jewelry_only.csv` | 23,033 |

Both files passed CSV validation before loading.

## First live execution

The script was run with:

```powershell
python scripts/bronze/load_bronze_bigquery.py --load
```

The execution log confirmed:

- Both CSV files passed validation.
- Both staging uploads completed successfully.
- `bronze._stg_raw_reviews` loaded 278,677 rows.
- `bronze._stg_raw_product_metadata` loaded 23,033 rows.
- The replacement-based CTAS operation completed for both permanent Bronze tables.
- The script's final verification reported 278,677 rows and 278,677 unique review keys.
- The script's final verification reported 23,033 rows and 23,033 unique metadata keys.
- The script logged: `Amazon Reviews incremental ingestion completed successfully.`

BigQuery job IDs from this execution:

| Target | Job ID |
|---|---|
| `raw_reviews` | `0646eb5c-e2fd-4cd2-8dd7-978dc66761f6` |
| `raw_product_metadata` | `26f1bc96-17d5-4fd1-91cd-3309d9f18b8e` |

## Post-load BigQuery verification

A separate BigQuery count query returned:

| Bronze table | Verified rows |
|---|---:|
| `raw_reviews` | 278,677 |
| `raw_product_metadata` | 23,033 |

The table expiration timestamps that existed before the first replacement were restored and verified after that execution:

| Table | Expiration timestamp (UTC) |
|---|---|
| `raw_reviews` | 2027-01-28 18:25:42.726 |
| `raw_product_metadata` | 2027-01-28 18:42:27.135 |

**Operational note:** `CREATE OR REPLACE TABLE AS SELECT` can replace table options as well as table data. After any subsequent live rerun, inspect `INFORMATION_SCHEMA.TABLE_OPTIONS` and restore required expiration settings if they have been cleared. The loader currently does not preserve table expiration options automatically.

## Second execution (rerun test)

The same `--load` command was executed a second time with the same source files. The user confirmed that the second execution completed successfully.

This repeat execution is evidence that the same source snapshot can be processed again without the ingestion process failing. The first execution's explicit final verification recorded the row and unique-key counts shown above.

## What this test demonstrates

- CSV structure and required-key validation.
- Staging-table loading before permanent-table replacement.
- Replacement-based incremental upsert using CTAS.
- Deduplication using the configured review and product metadata keys.
- Logging of ingestion stages and final verification.
- Successful repeat execution with the same source snapshot.

## Important implementation limitations

- The review deduplication key is the best available composite key in this dataset: `reviewerID`, `asin`, and `unixReviewTime`. The source does not provide a documented immutable review ID.
- The two permanent table replacements are separate BigQuery DDL jobs, not one atomic transaction. If the second replacement fails, the first may already have completed.
- The CTAS approach rebuilds each target table; it is a Sandbox-compatible alternative to DML `MERGE`, not a row-level merge.
- The final duplicate-key verification reports duplicates in the log; it does not repair unexpected duplicates after replacement.
