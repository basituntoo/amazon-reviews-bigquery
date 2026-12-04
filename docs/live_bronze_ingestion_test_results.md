# Live Bronze Ingestion Test Results

## Purpose

This document records validation of the incremental Bronze ingestion implementation in `scripts/bronze/load_bronze_bigquery.py`.

The tests were run against the BigQuery project `amazon-reviews-data-warehouse` on 3 December 2026.

Two separate tests were performed:
1. A live execution against the existing Bronze tables.
2. An isolated integration test using temporary test tables to verify actual append behaviour and duplicate prevention.

## Source files and validated input counts

| Source file | Validated records |
|---|---:|
| `reviews_Clothing_Shoes_and_Jewelry_5.csv` | 278,677 |
| `metadata_category_clothing_shoes_and_jewelry_only.csv` | 23,033 |

Both files passed CSV validation.

## Test 1: Live ingestion execution

The loader was executed using:

```powershell
python scripts/bronze/load_bronze_bigquery.py --load
```

The execution confirmed:

- Both CSV files passed validation.
- Existing `bronze.raw_reviews` contained 278,677 rows before loading.
- Existing `bronze.raw_product_metadata` contained 23,033 rows before loading.
- `bronze._stg_raw_reviews` loaded 278,677 rows.
- `bronze._stg_raw_product_metadata` loaded 23,033 rows.
- The review delta contained zero new records.
- No review rows were appended because all staged review keys already existed.
- The product metadata CTAS upsert completed successfully.
- Final review count: 278,677 rows and 278,677 unique review keys.
- Final metadata count: 23,033 rows and 23,033 unique metadata keys.
- Both duplicate-key checks passed.

The loader reported successful completion.

**Important:** This live execution validated the empty-delta path. It did not exercise an actual append to the original `bronze.raw_reviews` table because the source snapshot contained no new review records.

## Test 2: Isolated incremental append and idempotency test

Three separate test tables were used:

- `bronze._test_raw_reviews`
- `bronze._test_stg_raw_reviews`
- `bronze._test_delta_raw_reviews`

The target initially contained one existing review. Staging contained that existing review plus one synthetic new review.

The delta-generation query correctly identified only the synthetic new review.

### First append

The test used the BigQuery Python client with `CREATE_NEVER` and `WRITE_APPEND`.

| Check | Result |
|---|---:|
| Target rows before append | 1 |
| Delta rows before append | 1 |
| Target rows after append | 2 |

Result: `FIRST APPEND PASSED`

This confirms that BigQuery successfully appended the new review in the isolated test.

### Second execution: duplicate prevention

The delta was rebuilt using the same staging data.

Because the synthetic review now existed in the target, the anti-join excluded it.

| Check | Result |
|---|---:|
| Delta rows after second run | 0 |
| Target rows after second run | 2 |

Result: `SECOND RUN PASSED`

The target remained at two rows. The test reported:

`SUCCESS: Incremental append and duplicate prevention verified.`

**Important:** The append and idempotency test used only the isolated `_test_` tables. The original `bronze.raw_reviews` table was not modified by this test.

## Current ingestion strategy

| Table | Loading strategy | Purpose |
|---|---|---|
| `bronze.raw_reviews` | Delta detection followed by `WRITE_APPEND` | Append only previously unseen reviews |
| `bronze.raw_product_metadata` | CTAS upsert | Rebuild metadata from the incoming snapshot so existing product attributes can be updated |

For reviews, the loader:
1. Loads incoming records into staging.
2. Deduplicates staged records.
3. Identifies records not already present in the target.
4. Appends only the delta.
5. Verifies the final row count and duplicate keys.

If the delta is empty, the append is skipped.

## What the tests demonstrate

- CSV structure and required-key validation.
- Successful loading into BigQuery staging tables.
- Review deduplication using a composite key.
- Detection of previously unseen review records.
- Successful `WRITE_APPEND` behaviour in an isolated test.
- Prevention of duplicate insertion when the same staged data is processed again.
- Successful handling of an empty review delta.
- Successful product metadata CTAS upsert.
- Final row-count and duplicate-key verification.

## Important implementation limitations

- The review key is the best available composite natural key in this dataset: `reviewerID`, `asin`, and `unixReviewTime`. The source does not provide a documented immutable review ID.
- The loader assumes only one ingestion run operates on these target tables at a time. Concurrent runs could identify and append the same new review before either sees the other's changes.
- Review appending and product metadata replacement are separate BigQuery jobs, not one atomic transaction. One operation may complete even if the other fails.
- Product metadata is rebuilt using CTAS. Table options such as expiration timestamps may need to be restored after replacement; the loader does not automatically preserve all existing table options.
- The isolated append test does not simulate concurrent ingestion runs.