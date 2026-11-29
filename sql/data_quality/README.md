
# Data Quality Checks

This folder contains SQL queries used to validate the Gold data warehouse.

## Validation checks

1. Duplicate reviews — verify that each source review appears only once.
2. Invalid ratings — ensure ratings are between 1 and 5.
3. Missing product keys — verify product relationships.
4. Missing date keys — verify review date relationships.
5. Invalid category relationships — verify bridge table references.

## Results

All five validation checks passed.

## Purpose

Ensure that the data warehouse is accurate, complete and reliable before business reporting.
