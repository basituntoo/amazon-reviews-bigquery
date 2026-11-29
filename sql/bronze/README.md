
# Bronze Layer

The Bronze layer stores the original Amazon source data in BigQuery with minimal transformations.

## Tables

- `bronze.raw_reviews` — 278,677 review records.
- `bronze.raw_product_metadata` — 23,033 product records.

## Purpose

Preserve the source data so that downstream transformations can be reproduced and validated.
