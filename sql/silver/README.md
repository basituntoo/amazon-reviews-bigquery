
# Silver Layer

The Silver layer contains cleaned, standardised and transformed data.

## Tables

- `silver.silver_reviews` — 278,677 cleaned review records.
- `silver.silver_products` — 23,033 cleaned product records.
- `silver.silver_product_categories` — 56,381 product-category relationships.

## Transformations

- Standardise column names and data types.
- Convert Unix timestamps into dates.
- Extract helpful votes and total votes.
- Parse nested product category information.
- Preserve missing brand values as NULL.

## Purpose

Prepare reliable data for dimensional modelling and business analytics.
