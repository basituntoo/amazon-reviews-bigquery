
-- Build cleaned Silver products table
-- Source: Bronze raw_product_metadata

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.silver.silver_products`
AS

SELECT
    metadataid,
    asin,
    salesrank,
    imurl AS image_url,
    title AS product_title,
    description,
    price,
    related,
    brand

FROM
    `amazon-reviews-data-warehouse.bronze.raw_product_metadata`

WHERE asin IS NOT NULL;
