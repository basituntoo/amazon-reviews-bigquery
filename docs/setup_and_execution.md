
# Setup and Execution Guide

## 1. Project prerequisites

You need:

- A Google account
- Access to Google BigQuery
- A Google Cloud project with BigQuery Sandbox enabled
- The Amazon Reviews dataset files

This project uses BigQuery SQL and the Google Cloud Console.

No paid billing account is required when using the BigQuery Sandbox within its applicable limits.

## 2. Source datasets

Download these two source files:

- `reviews_Clothing_Shoes_and_Jewelry_5.csv.gz`
- `metadata_category_clothing_shoes_and_jewelry_only.csv`

The dataset contains customer reviews and product metadata for the Clothing, Shoes and Jewelry category.

## 3. Create BigQuery datasets

Create the following datasets in your Google Cloud project:

- `bronze`
- `silver`
- `gold`

Use the EU multi-region for all three datasets.

## 4. Load the Bronze layer

Upload the source files into BigQuery:

| Source file | Destination table |
|---|---|
| Reviews CSV | `bronze.raw_reviews` |
| Product metadata CSV | `bronze.raw_product_metadata` |

For the metadata CSV, enable the **Quoted newlines** option in the advanced upload settings.

Keep the source data unchanged in Bronze.

## 5. Build the Silver layer

Run these scripts in order:

1. `sql/silver/03_build_silver_reviews.sql`
2. `sql/silver/04_build_silver_products.sql`
3. `sql/silver/02_build_silver_product_categories.sql`

Then run:

`sql/silver/01_verify_silver.sql`

Expected row counts:

- Reviews: 278,677
- Products: 23,033
- Product categories: 56,381

## 6. Build the Gold layer

Run these scripts in order:

1. `sql/gold/02_build_dim_product.sql`
2. `sql/gold/03_build_dim_category.sql`
3. `sql/gold/04_build_dim_date.sql`
4. `sql/gold/05_build_bridge_product_category.sql`
5. `sql/gold/06_build_fact_reviews.sql`

Then run:

`sql/gold/01_verify_gold.sql`

Expected row counts:

- `dim_product`: 23,033
- `dim_category`: 2,053
- `dim_date`: 2,691
- `bridge_product_category`: 56,381
- `fact_reviews`: 278,677

## 7. Run data quality checks

Execute:

`sql/data_quality/01_gold_data_quality.sql`

The checks cover:

- Duplicate review records
- Invalid ratings
- Missing product keys
- Missing date keys
- Invalid product-category relationships

All five checks passed in the completed project.

## 8. Run business analytics

Execute:

1. `sql/analytics/01_category_monthly_ratings.sql`
2. `sql/analytics/02_brand_monthly_ratings.sql`

These queries analyse average customer ratings by category and brand over time.

## 9. Important data observations

Only 17.11% of products have brand information in the source metadata.

Missing brands are preserved as NULL in the Silver layer and displayed as `Unknown` in the brand analytics.

Products can belong to multiple categories. Therefore, category-level review counts can overlap.

## 10. Final architecture

Amazon Reviews CSV files
→ Bronze
→ Silver
→ Gold
→ Data Quality Checks
→ Business Analytics
