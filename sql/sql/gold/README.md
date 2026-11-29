
# Gold Layer

The Gold layer implements a Kimball dimensional data warehouse.

## Tables

### Fact table
- `gold.fact_reviews` — 278,677 review records.

### Dimension tables
- `gold.dim_product` — 23,033 products.
- `gold.dim_category` — 2,053 unique category paths.
- `gold.dim_date` — 2,691 calendar dates.

### Bridge table
- `gold.bridge_product_category` — 56,381 product-category relationships.

## Design

- Fact table grain: one row per review.
- Surrogate keys connect facts to dimensions.
- The bridge table handles many-to-many product-category relationships.

## Purpose

Provide a structured data model for reporting and analytical queries.
