
-- Gold layer data quality checks
-- Each check should return zero failures.

-- 1. Check for duplicate reviews
SELECT
    'Duplicate reviews' AS check_name,
    COUNT(*) AS failed_records
FROM (
    SELECT source_review_id
    FROM `amazon-reviews-data-warehouse.gold.fact_reviews`
    GROUP BY source_review_id
    HAVING COUNT(*) > 1
)

UNION ALL

-- 2. Check for invalid ratings
SELECT
    'Invalid ratings',
    COUNTIF(rating IS NULL OR rating < 1 OR rating > 5)
FROM `amazon-reviews-data-warehouse.gold.fact_reviews`

UNION ALL

-- 3. Check for missing or invalid product keys
SELECT
    'Missing product keys',
    COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.fact_reviews` f
LEFT JOIN `amazon-reviews-data-warehouse.gold.dim_product` p
    ON f.product_key = p.product_key
WHERE p.product_key IS NULL

UNION ALL

-- 4. Check for missing or invalid date keys
SELECT
    'Missing date keys',
    COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.fact_reviews` f
LEFT JOIN `amazon-reviews-data-warehouse.gold.dim_date` d
    ON f.date_key = d.date_key
WHERE d.date_key IS NULL

UNION ALL

-- 5. Check for invalid product-category relationships
SELECT
    'Invalid category relationships',
    COUNT(*)
FROM `amazon-reviews-data-warehouse.gold.bridge_product_category` b
LEFT JOIN `amazon-reviews-data-warehouse.gold.dim_product` p
    ON b.product_key = p.product_key
LEFT JOIN `amazon-reviews-data-warehouse.gold.dim_category` c
    ON b.category_key = c.category_key
WHERE p.product_key IS NULL
   OR c.category_key IS NULL;
