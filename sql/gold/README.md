# Gold Layer

The Gold layer implements a Kimball dimensional data warehouse
for analysing Amazon customer reviews.

## Tables

### Fact table

- `gold.fact_reviews` — 278,677 review records.
  - One row per review.
  - Contains numerical measures and dimension keys.
  - Does not contain descriptive review text.

### Review details

- `gold.review_details` — 278,677 review records.
  - Stores reviewer ID, review text and summary.
  - Linked to the fact table using `source_review_id`.

### Dimension tables

- `gold.dim_product` — 23,033 products.
- `gold.dim_category` — 2,053 unique category paths.
- `gold.dim_date` — 2,691 calendar dates.

### Bridge table

- `gold.bridge_product_category` — 56,381 product-category relationships.

## Design

- Fact table grain: one row per customer review.
- Review details grain: one row per customer review.
- `source_review_id` connects the fact and review details tables.
- Surrogate keys connect facts to dimensions.
- The bridge table handles many-to-many product-category relationships.

## Purpose

The Gold layer supports the assignment's two analytical requirements:

1. Average review rating per category per month.
2. Average review rating per brand per month.
