
-- Verify Bronze layer row counts

SELECT
    'raw_reviews' AS table_name,
    COUNT(*) AS total_rows
FROM `amazon-reviews-data-warehouse.bronze.raw_reviews`

UNION ALL

SELECT
    'raw_product_metadata' AS table_name,
    COUNT(*) AS total_rows
FROM `amazon-reviews-data-warehouse.bronze.raw_product_metadata`;


-- Verify product metadata uniqueness

SELECT
    COUNT(*) AS total_products,
    COUNT(DISTINCT asin) AS unique_products
FROM `amazon-reviews-data-warehouse.bronze.raw_product_metadata`;
