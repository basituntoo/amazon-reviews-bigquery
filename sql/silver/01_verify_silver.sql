
-- Verify Silver layer row counts

SELECT
    'silver_reviews' AS table_name,
    COUNT(*) AS total_rows
FROM `amazon-reviews-data-warehouse.silver.silver_reviews`

UNION ALL

SELECT
    'silver_products' AS table_name,
    COUNT(*) AS total_rows
FROM `amazon-reviews-data-warehouse.silver.silver_products`

UNION ALL

SELECT
    'silver_product_categories' AS table_name,
    COUNT(*) AS total_rows
FROM `amazon-reviews-data-warehouse.silver.silver_product_categories`;
