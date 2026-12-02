-- Verify Gold dimensional model row counts

SELECT 'dim_product' AS table_name, COUNT(*) AS total_rows
FROM `amazon-reviews-data-warehouse.gold.dim_product`

UNION ALL

SELECT 'dim_category', COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.dim_category`

UNION ALL

SELECT 'dim_date', COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.dim_date`

UNION ALL

SELECT 'bridge_product_category', COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.bridge_product_category`

UNION ALL

SELECT 'fact_reviews', COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.fact_reviews`

UNION ALL

SELECT 'review_details', COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.review_details`;
