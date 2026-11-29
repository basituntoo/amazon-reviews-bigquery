
# Gold Layer — Entity Relationship Diagram

## Overview

The Gold layer follows a dimensional modelling approach based on a star schema, with an additional bridge table to handle the many-to-many relationship between products and categories.

## Entity Relationship Diagram

```mermaid
erDiagram

    DIM_PRODUCT ||--o{ FACT_REVIEWS : has
    DIM_DATE ||--o{ FACT_REVIEWS : records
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
        INT64 source_review_id
        INT64 product_key FK
        INT64 date_key FK
        STRING reviewer_id
        FLOAT64 rating
        INT64 helpful_votes
        INT64 total_votes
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
| `fact_reviews` | Stores one record per customer review |
| `dim_product` | Stores product attributes |
| `dim_date` | Provides calendar attributes for analysis |
| `dim_category` | Stores the product category hierarchy |
| `bridge_product_category` | Connects products to multiple categories |

## Grain

The grain of `fact_reviews` is one row per customer review.

The bridge table contains one row per unique product-category relationship.

## Business questions supported

- What is the average rating per category per month?
- How do brand ratings change over time?
- How many reviews does each product receive?
- Which categories receive the highest or lowest ratings?
