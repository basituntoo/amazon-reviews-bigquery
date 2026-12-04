# Amazon Reviews Data Warehouse — BigQuery

A Data Engineering case study building an analytical data warehouse using Google BigQuery, Python, SQL, and the Bronze-Silver-Gold (Medallion) architecture.

## Project Overview

This project transforms Amazon customer reviews and product metadata into a structured data warehouse for business analysis. It supports monthly rating analysis by product category and brand.

## Dataset

The project uses the Amazon Reviews — Clothing, Shoes and Jewelry dataset.

| Source | Records |
|---|---:|
| Customer reviews | 278,677 |
| Product metadata | 23,033 |

## Technology Stack

- Python — reusable CSV validation and incremental Bronze ingestion
- Google BigQuery — cloud data warehouse
- SQL — Silver transformations, dimensional modelling, data quality and analytics
- Google Cloud CLI — local Application Default Credentials
- Git and GitHub — version control

## Ingestion and Architecture

Two local CSV files are validated and loaded through staging tables into BigQuery Bronze by `scripts/bronze/load_bronze_bigquery.py`. The loader uses explicit schemas, checks headers and required keys, and supports quoted newlines. Reviews use a true insert-only incremental pattern: the loader deduplicates the staged batch, identifies review business keys not already in Bronze, materialises those rows in a delta table, and appends the delta with a BigQuery table-copy job configured with `WRITE_APPEND`. Re-running the same source snapshot should therefore append zero additional review rows. Product metadata retains a CTAS upsert because an incoming snapshot can contain changed attributes for an existing ASIN. The approach avoids DML statements such as `INSERT` and `MERGE`, which are not supported in BigQuery Sandbox.

The review business key is the best available composite key in this source (`reviewerID`, `asin`, `unixReviewTime`); the generated CSV row index is not treated as an immutable review ID. Staging and delta tables are reusable working tables. The append operation assumes source, delta and target tables are in the same BigQuery location.

Run the script without arguments for a dry run. Add `--load` to stage the source files, append previously unseen reviews, and upsert product metadata. See [the setup and execution guide](docs/setup_and_execution.md) before running the loader.

The project follows the Medallion architecture:

- **Bronze:** original source records in `raw_reviews` and `raw_product_metadata`.
- **Silver:** standardised reviews and products, plus exploded product-category relationships.
- **Gold:** Kimball dimensional model for monthly category and brand analysis.

Architecture and model documentation:

- [End-to-end Bronze–Silver–Gold architecture](docs/bigquery_architecture.md)
- [Gold-layer ER diagram and dimensional model](docs/gold_data_model.md)
- [Setup and execution guide](docs/setup_and_execution.md)
- [Live Bronze ingestion and rerun test evidence](docs/live_bronze_ingestion_test_results.md)

## Gold Data Warehouse Model

The Gold layer contains:

| Table | Rows | Purpose |
|---|---:|---|
| `fact_reviews` | 278,677 | One row per review; dimension keys and numerical measures |
| `review_details` | 278,677 | Reviewer ID, review text and summary, separate from the fact |
| `dim_product` | 23,033 | Product attributes including brand |
| `dim_category` | 2,053 | Product category paths |
| `dim_date` | 2,691 | Calendar attributes |
| `bridge_product_category` | 56,381 | Many-to-many product-category relationships |

The fact table grain is one row per review. Descriptive text is kept in `review_details` rather than the fact table. A bridge table handles the many-to-many relationship between products and categories.

See the [Gold-layer ER diagram](docs/gold_data_model.md).

## Business Analytics

The warehouse answers two main business questions:

1. How does the average customer rating change by product category and month?
2. How does the average customer rating change by brand and month?

See the SQL queries in `sql/analytics/`.

## Data Quality

Gold-layer validation covers duplicate reviews, invalid ratings, missing product keys, missing date keys and invalid product-category relationships. The completed dataset passed these five checks with zero failed records.

## Data Quality Observation

Only 17.11% of product records contain brand information in the original metadata. Missing brand values are preserved as NULL rather than guessed. Reports display missing brands as Unknown.

## Repository Structure

    amazon-reviews-bigquery/
    ├── docs/
    ├── scripts/
    │   └── bronze/
    │       └── load_bronze_bigquery.py
    ├── sql/
    │   ├── bronze/
    │   ├── silver/
    │   ├── gold/
    │   ├── analytics/
    │   └── data_quality/
    ├── tests/
    ├── requirements.txt
    ├── .gitignore
    └── README.md

Local source data, logs, virtual environments and credentials are excluded from Git.

## Project Scope

This repository contains the BigQuery implementation. The PostgreSQL implementation is maintained separately.

## Author

**Abdul Basit Untoo**

Data Engineering | SQL | BigQuery | Data Warehousing
