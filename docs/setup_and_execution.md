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

## 6. Validate and load the Bronze layer

From the repository root, run the script without arguments first:

    python scripts/bronze/load_bronze_bigquery.py

This is a dry run. It checks that both source files exist, validates CSV headers and column counts, checks expected record counts, and writes execution details to the console and logs/bronze_ingestion.log. It does not connect to BigQuery or change cloud data.

When the dry run passes, the actual load command is:

    python scripts/bronze/load_bronze_bigquery.py --load

With --load, the script connects to BigQuery, creates missing Bronze tables using the declared schemas, validates existing table schemas, loads the CSV files in batch jobs, and checks final row counts.

**Existing-data protection:** if either destination table already contains rows, the script stops rather than overwriting it. The optional --replace-existing flag enables table replacement:

    python scripts/bronze/load_bronze_bigquery.py --load --replace-existing

This uses BigQuery truncate-and-load behaviour. Only use it when replacing existing Bronze data is intentional and approved. Do not use it just to rerun the pipeline.

The loader expects the bronze dataset to exist and does not create or modify the silver or gold datasets.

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
