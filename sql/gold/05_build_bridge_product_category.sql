
-- Build Gold Product-Category Bridge
-- Sources: silver.silver_product_categories,
--          gold.dim_product,
--          gold.dim_category

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.bridge_product_category`
AS

SELECT DISTINCT

    p.product_key,
    c.category_key

FROM
    `amazon-reviews-data-warehouse.silver.silver_product_categories` AS sc

INNER JOIN
    `amazon-reviews-data-warehouse.gold.dim_product` AS p
    ON sc.asin = p.asin

INNER JOIN
    `amazon-reviews-data-warehouse.gold.dim_category` AS c
    ON sc.category_path = c.category_path;
