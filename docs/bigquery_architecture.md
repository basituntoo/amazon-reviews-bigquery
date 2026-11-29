
# BigQuery Data Warehouse Architecture

## Project overview

This project implements an Amazon Reviews Data Warehouse using Google BigQuery and the Bronze-Silver-Gold architecture.

## Data flow

```mermaid
flowchart TD
    A["Amazon Reviews CSV"] --> B["bronze.raw_reviews"]
    C["Product Metadata CSV"] --> D["bronze.raw_product_metadata"]

    subgraph Bronze
        B
        D
    end

    B --> E["silver.silver_reviews"]
    D --> F["silver.silver_products"]
    D --> G["silver.silver_product_categories"]

    subgraph Silver
        E
        F
        G
    end

    E --> H["gold.fact_reviews"]
    F --> I["gold.dim_product"]
    G --> J["gold.bridge_product_category"]
    F --> J
    J --> K["gold.dim_category"]
    H --> L["gold.dim_date"]

    subgraph Gold
        H
        I
        J
        K
        L
    end

    H --> M["Business Analytics"]
    I --> M
    J --> M
    K --> M
    L --> M
```

## Layer responsibilities

### Bronze
Stores the original source data with minimal changes.

### Silver
Cleans and standardises reviews, products and category relationships.

### Gold
Implements a Kimball dimensional model with fact, dimension and bridge tables.

## Business analytics

- Average review rating by category and month.
- Average review rating by brand and month.
