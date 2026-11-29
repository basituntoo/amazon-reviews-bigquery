
-- Build Gold Product Dimension
-- Source: silver.silver_products

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.dim_product`
AS

SELECT
    ROW_NUMBER() OVER (ORDER BY asin) AS product_key,
    asin,
    product_title,
    brand,
    price,
    image_url

FROM
    `amazon-reviews-data-warehouse.silver.silver_products`

WHERE asin IS NOT NULL;
