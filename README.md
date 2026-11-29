
# Amazon Reviews Data Warehouse — BigQuery

A Data Engineering case study building an analytical data warehouse using Google BigQuery, SQL, and the Bronze-Silver-Gold (Medallion) architecture.

## Project Overview

This project transforms Amazon customer reviews and product metadata into a structured data warehouse for business analysis.

The warehouse supports analysis of customer ratings across product categories and brands over time.

## Dataset

The project uses the Amazon Reviews — Clothing, Shoes and Jewelry dataset.

| Source | Records |
|---|---:|
| Customer reviews | 278,677 |
| Product metadata | 23,033 |

## Technology Stack

- Google BigQuery
- SQL
- Google Cloud
- Git and GitHub

## Architecture

The project follows the Medallion architecture:

### Bronze
Stores the original source data with minimal changes.

### Silver
Cleans, standardises and transforms the source data into structured tables.

### Gold
Implements a Kimball dimensional model for analytical queries.

See [BigQuery Architecture](docs/bigquery_architecture.md).

## Gold Data Warehouse Model

The Gold layer contains:

| Table | Rows | Purpose |
|---|---:|---|
| fact_reviews | 278,677 | Review facts |
| dim_product | 23,033 | Product attributes |
| dim_category | 2,053 | Product categories |
| dim_date | 2,691 | Calendar attributes |
| bridge_product_category | 56,381 | Product-category relationships |

The fact table grain is one row per review.

A bridge table handles the many-to-many relationship between products and categories.

## Business Analytics

The warehouse answers two main business questions:

1. How do average customer ratings change by product category and month?
2. How do average customer ratings change by brand and month?

See the SQL queries in `sql/analytics/`.

## Data Quality

Five Gold-layer validation checks were performed:

- Duplicate reviews
- Invalid ratings
- Missing product keys
- Missing date keys
- Invalid product-category relationships

All five checks passed with zero failed records.

## Data Quality Observation

Only 17.11% of product records contain brand information in the original metadata.

Missing brand values are preserved as NULL rather than guessed. Reports display missing brands as `Unknown`.

## Repository Structure

```text
amazon-reviews-bigquery/
├── docs/
├── sql/
│   ├── bronze/
│   ├── silver/
│   ├── gold/
│   ├── analytics/
│   └── data_quality/
└── README.md
```

## Project Scope

This repository contains the BigQuery implementation. The PostgreSQL implementation is maintained separately.

## Author

**Abdul Basit Untoo**

Data Engineering | SQL | BigQuery | Data Warehousing
