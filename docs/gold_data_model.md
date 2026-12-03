# Gold Layer — Entity Relationship Diagram

## Overview

The Gold layer follows Kimball dimensional modelling principles.

It contains a central review fact table, supporting dimensions, a bridge table for the many-to-many product-category relationship, and a separate table for descriptive review information.

## Entity Relationship Diagram

```mermaid
erDiagram

    DIM_PRODUCT ||--o{ FACT_REVIEWS : has
    DIM_DATE ||--o{ FACT_REVIEWS : records
    FACT_REVIEWS ||--|| REVIEW_DETAILS : describes
    DIM_PRODUCT ||--o{ BRIDGE_PRODUCT_CATEGORY : belongs_to
    DIM_CATEGORY ||--o{ BRIDGE_PRODUCT_CATEGORY : contains

    DIM_PRODUCT {
        INT64 product_key PK
        STRING asin
        STRING product_title
        STRING brand
        FLOAT64 price
        STRING image_url
    }

    DIM_DATE {
        INT64 date_key PK
        DATE full_date
        INT64 day
        INT64 month
        STRING month_name
        INT64 quarter
        INT64 year
    }

    DIM_CATEGORY {
        INT64 category_key PK
        STRING category_path
        STRING category_level_1
        STRING category_level_2
        STRING category_level_3
        STRING category_level_4
        STRING category_level_5
        STRING category_level_6
        STRING category_level_7
    }

    FACT_REVIEWS {
        INT64 source_review_id PK
        INT64 product_key FK
        INT64 date_key FK
        FLOAT64 rating
        INT64 helpful_votes
        INT64 total_votes
    }

    REVIEW_DETAILS {
        INT64 source_review_id PK
        STRING reviewer_id
        STRING review_text
        STRING summary
    }

    BRIDGE_PRODUCT_CATEGORY {
        INT64 product_key FK
        INT64 category_key FK
    }
```

## Table descriptions

| Table | Purpose |
|---|---|
| `fact_reviews` | Stores one record per customer review, including numerical measures and dimension keys |
| `review_details` | Stores reviewer identifiers, review text and summaries |
| `dim_product` | Stores product attributes such as title, brand and price |
| `dim_date` | Provides calendar attributes for time-based analysis |
| `dim_category` | Stores the product category hierarchy |
| `bridge_product_category` | Connects products to multiple categories |

## Grain

The grain of `fact_reviews` is one row per customer review.

The grain of `review_details` is one row per customer review.

The grain of `bridge_product_category` is one row per unique product-category relationship.

`source_review_id` links `fact_reviews` to `review_details`.

## Source review identifier

In this implementation, `source_review_id` is populated from the source CSV's `int64_field_0` column. This is the row index supplied with the dataset; it is not a documented immutable Amazon review ID. It is unique for the supplied dataset snapshot and is used to link the fact and detail tables. For a production pipeline receiving changing or reordered source extracts, a durable source review ID or a carefully governed stable key would be preferable.

The Bronze ingestion process uses a separate best-available review deduplication key: `reviewerID`, `asin`, and `unixReviewTime`.

## Design decisions

- Numerical review measures are kept in the fact table.
- Descriptive review information is stored separately.
- Surrogate keys connect facts to product and date dimensions.
- The bridge table handles the many-to-many relationship between products and categories.
- Missing brand information is preserved rather than guessed.

## Business questions supported

1. What is the average review rating per product category per month?
2. How do average review ratings change by brand and month?

The model also supports product-level review counts and rating analysis.
