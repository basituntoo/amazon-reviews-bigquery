
-- Average review rating by brand and month

SELECT
    d.year,
    d.month,
    COALESCE(p.brand, 'Unknown') AS brand,
    COUNT(*) AS total_reviews,
    ROUND(AVG(f.rating), 2) AS average_rating

FROM `amazon-reviews-data-warehouse.gold.fact_reviews` f

JOIN `amazon-reviews-data-warehouse.gold.dim_product` p
    ON f.product_key = p.product_key

JOIN `amazon-reviews-data-warehouse.gold.dim_date` d
    ON f.date_key = d.date_key

GROUP BY
    d.year,
    d.month,
    brand

HAVING COUNT(*) >= 10

ORDER BY
    d.year,
    d.month,
    average_rating DESC;
