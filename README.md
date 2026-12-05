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

- Python — reusable CSV validation, incremental Bronze ingestion and scheduling
- Pandas — CSV reading and data handling
- Google BigQuery — cloud data warehouse
- SQL — Silver transformations, dimensional modelling, data quality and analytics
- APScheduler — schedules multiple daily ingestion runs
- Google Cloud CLI — local Application Default Credentials
- Git and GitHub — version control

## Ingestion and Architecture

Two local CSV files are validated and loaded through staging tables into BigQuery Bronze by `scripts/bronze/load_bronze_bigquery.py`. The loader uses explicit schemas, checks headers and required keys, and supports quoted newlines.

Reviews use an insert-only incremental pattern: the loader deduplicates the staged batch, identifies review business keys not already in Bronze, materialises those rows in a delta table, and appends the delta with a BigQuery table-copy job configured with `WRITE_APPEND`. Re-running the same source snapshot should therefore append zero additional review rows.

Product metadata retains a CTAS upsert because an incoming snapshot can contain changed attributes for an existing ASIN. The approach avoids DML statements such as `INSERT` and `MERGE` in the implemented BigQuery Sandbox workflow.

The review business key is the best available composite key in this source (`reviewerID`, `asin`, `unixReviewTime`); the generated CSV row index is not treated as an immutable review ID. Staging and delta tables are reusable working tables. The append operation assumes source, delta and target tables are in the same BigQuery location.

Run the script without arguments for a dry run. Add `--load` to stage the source files, append previously unseen reviews, and upsert product metadata. See [the setup and execution guide](docs/setup_and_execution.md) before running the loader.

The project follows the Medallion architecture:

- **Bronze:** original source records in `raw_reviews` and `raw_product_metadata`.
- **Silver:** standardised reviews and products, plus exploded product-category relationships.
- **Gold:** Kimball dimensional model for monthly category and brand analysis.

## Architecture and Model Documentation

- [End-to-end Bronze–Silver–Gold architecture](docs/bigquery_architecture.md)
- [Gold-layer ER diagram and dimensional model](docs/gold_data_model.md)
- [Setup and execution guide](docs/setup_and_execution.md)
- [Live Bronze ingestion and rerun test evidence](docs/live_bronze_ingestion_test_results.md)

## Incremental and High-Volume Loading

The project includes a high-volume benchmark using a synthetic review dataset ten times larger than the original.

| Dataset | Records |
|---|---:|
| Original dataset (1x) | 278,677 |
| Synthetic dataset (10x) | 2,786,770 |

The benchmark was conducted in the isolated BigQuery Sandbox dataset `bronze_perf_test`, keeping synthetic test data separate from the main warehouse.

The tests cover high-volume upload, unique-key validation, CTAS processing, incremental review detection and duplicate prevention on repeated processing.

See [Performance Optimisation and 10x High-Volume Loading](docs/performance_optimisation.md) for measurements, observations and limitations.

**Benchmark scope:** The 10x dataset contains synthetic records, not additional real Amazon reviews. The benchmark does not represent a complete 10x end-to-end pipeline across Bronze, Silver and Gold.

## Scheduled Ingestion

The project includes an APScheduler-based Python scheduler that is configured to run the existing Bronze ingestion script three times per day.

| Scheduled time | Timezone |
|---|---|
| 06:00 | Europe/Amsterdam |
| 12:00 | Europe/Amsterdam |
| 18:00 | Europe/Amsterdam |

The scheduler is implemented in `scripts/bronze/run_scheduled_ingestion.py`. It includes prevention of overlapping job instances, missed-run coalescing and logging to `logs/scheduled_ingestion.log`.

The scheduler startup, job registration and dry-run execution have been verified. A live scheduled BigQuery ingestion has **not** been verified; the normal scheduled job invokes the loader with `--load` and therefore performs a live load when it runs.

See [Scheduled Bronze Ingestion](docs/scheduled_ingestion.md) for configuration, operational instructions and test evidence.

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

Only 17.11% of product records contain brand information in the original metadata. Missing brand values are preserved as NULL rather than guessed. Reports display missing brands as `Unknown`.

## Repository Structure

```text
amazon-reviews-bigquery/
├── docs/
│   ├── bigquery_architecture.md
│   ├── gold_data_model.md
│   ├── setup_and_execution.md
│   ├── live_bronze_ingestion_test_results.md
│   ├── scheduled_ingestion.md
│   └── performance_optimisation.md
├── scripts/
│   └── bronze/
│       ├── load_bronze_bigquery.py
│       ├── run_scheduled_ingestion.py
│       └── benchmark_*.py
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
```

Local source data, logs, virtual environments and credentials are excluded from Git.

## Project Scope

This repository contains the BigQuery implementation. The PostgreSQL implementation is maintained separately.

## Author

**Abdul Basit Untoo**

Data Engineering | SQL | BigQuery | Data Warehousing
