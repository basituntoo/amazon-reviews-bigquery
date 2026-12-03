# Setup and Execution Guide

## 1. Prerequisites

- Python 3.10 or later
- A Google account with permission to use BigQuery in the target Google Cloud project
- Google Cloud CLI (gcloud) installed
- The Amazon Reviews source CSV files

This project uses the Google BigQuery Python client for Bronze ingestion and BigQuery SQL for Silver, Gold, data quality and analytics.

The BigQuery datasets must already exist. This project expects datasets named bronze, silver and gold in the EU multi-region. The Python loader creates the two Bronze tables when they are missing; it does not create datasets.

## 2. Source data

Place these exact, uncompressed CSV files in the repository's data/raw/ directory:

- reviews_Clothing_Shoes_and_Jewelry_5.csv
- metadata_category_clothing_shoes_and_jewelry_only.csv

Expected source record counts:

| File | Data records (excluding header) |
|---|---:|
| Reviews | 278,677 |
| Product metadata | 23,033 |

If the reviews file was downloaded as .csv.gz, decompress it first. The ingestion script expects the uncompressed .csv file.

Do not commit source data files to GitHub. The repository's .gitignore excludes the local data/ directory.

## 3. Install Python dependencies

From the repository root, create and activate a virtual environment.

Windows PowerShell:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

macOS/Linux:

    python3 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements.txt

## 4. Configure BigQuery authentication

The script uses Application Default Credentials (ADC). It does not store credentials in the repository.

Run:

    gcloud auth application-default login

If your Google Cloud project differs from the repository's default project, set the project ID before running the script.

Windows PowerShell:

    $env:GOOGLE_CLOUD_PROJECT = "YOUR_PROJECT_ID"

macOS/Linux:

    export GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"

The default project ID is amazon-reviews-data-warehouse. The environment variable overrides this default. The authenticated account needs permission to create tables and run BigQuery load jobs in the existing bronze dataset.

## 5. Prepare BigQuery datasets

Create these datasets in the target project if they do not already exist:

- bronze
- silver
- gold

Use the EU multi-region for all three datasets so they are compatible with the project's existing BigQuery tables and queries.

The loader does not create datasets. It creates bronze.raw_reviews and bronze.raw_product_metadata automatically if those tables do not exist.

## 6. Validate and incrementally load the Bronze layer

From the repository root, run the script without arguments first:

    python scripts/bronze/load_bronze_bigquery.py

This is a dry run. It validates that both source files exist, checks exact headers and column counts, verifies required business keys, and reports current row counts. The original dataset row counts are treated as baselines, not fixed limits, so a later source delivery can contain a different number of records. A dry run does not connect to BigQuery or change cloud data.

When the dry run passes, run:

    python scripts/bronze/load_bronze_bigquery.py --load

The loader follows a staging-and-replacement process compatible with BigQuery Sandbox (which does not permit DML such as MERGE):

1. It validates both source files before connecting to BigQuery.
2. It checks the existing Bronze target schemas. It creates a missing target table when needed.
3. It loads each CSV into a staging table: _stg_raw_reviews and _stg_raw_product_metadata. Only staging tables are replaced on each run.
4. It combines existing reviews with staged reviews and uses ROW_NUMBER() over the composite key (reviewerID, asin and unixReviewTime) to keep one record. The incoming staged version takes priority when the key already exists. The generated CSV row number is only a deterministic tie-breaker; it is not part of the business key.
5. It combines existing product metadata with staged metadata and keeps one row per ASIN, preferring the incoming staged version and then the highest metadataid.
6. It uses CREATE OR REPLACE TABLE AS SELECT to rebuild each Bronze target from the combined, deduplicated records. This is a DDL-based upsert, not a row-level MERGE. It works around the BigQuery Sandbox restriction on DML, but rewrites the target table and can have different cost/performance characteristics from MERGE.
7. It verifies final target row counts and checks for duplicate review keys and product ASINs. Activity and final counts are logged.

**Safe reruns:** running the same source files again should not insert the same review records a second time. Re-running the same metadata snapshot should not create duplicate ASIN records or update unchanged records.

The staging tables are reusable working tables and contain the most recently loaded source batch. The permanent raw tables are replaced by CTAS queries, but each replacement query first unions the existing rows with staged rows and deduplicates them. Do not manually clear the target tables before running ingestion.

The loader requires the bronze dataset to exist. It does not create datasets or rebuild Silver and Gold. After ingestion, run the Bronze verification SQL and then rebuild downstream layers when needed.

## 7. Verify Bronze

Run sql/bronze/01_verify_bronze.sql.

Expected row counts:

- raw_reviews: 278,677
- raw_product_metadata: 23,033

## 8. Build the Silver layer

Run these scripts in order:

1. sql/silver/03_build_silver_reviews.sql
2. sql/silver/04_build_silver_products.sql
3. sql/silver/02_build_silver_product_categories.sql

Then run sql/silver/01_verify_silver.sql.

Expected row counts: reviews 278,677; products 23,033; product categories 56,381.

## 9. Build the Gold layer

Run these scripts in order:

1. sql/gold/02_build_dim_product.sql
2. sql/gold/03_build_dim_category.sql
3. sql/gold/04_build_dim_date.sql
4. sql/gold/05_build_bridge_product_category.sql
5. sql/gold/06_build_fact_reviews.sql
6. sql/gold/07_build_review_details.sql

Then run sql/gold/01_verify_gold.sql.

Expected row counts: dim_product 23,033; dim_category 2,053; dim_date 2,691; bridge_product_category 56,381; fact_reviews 278,677; review_details 278,677.

The fact table contains dimension keys and numerical review measures. Reviewer IDs, review text and summaries are stored separately in review_details.

## 10. Run data quality checks

Execute sql/data_quality/01_gold_data_quality.sql. The checks cover duplicate reviews, invalid ratings, missing product keys, missing date keys and invalid product-category relationships. The checks should return zero failed records for the validated dataset.

## 11. Run business analytics

Execute:

1. sql/analytics/01_category_monthly_ratings.sql
2. sql/analytics/02_brand_monthly_ratings.sql

These queries answer the assignment's two questions: average review rating per product category per month, and average review rating per brand per month.

## 12. Important data observations

- Only 17.11% of products have brand information in the source metadata.
- Missing brands are preserved as NULL in Silver and displayed as Unknown in brand analytics.
- Products can belong to multiple categories. Category-level review counts can therefore overlap and should not be added together as if they were unique reviews.

## 13. End-to-end architecture

Amazon Reviews CSV files → Python batch ingestion → BigQuery Bronze raw tables → BigQuery SQL Silver transformations → Kimball Gold dimensional model → Data quality checks → Monthly category and brand analytics
