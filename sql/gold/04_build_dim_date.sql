
-- Build Gold Date Dimension
-- Source: silver.silver_reviews

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.dim_date`
AS

SELECT DISTINCT

    CAST(
        FORMAT_DATE('%Y%m%d', review_date)
        AS INT64
    ) AS date_key,

    review_date AS full_date,

    EXTRACT(DAY FROM review_date) AS day,

    EXTRACT(MONTH FROM review_date) AS month,

    FORMAT_DATE('%B', review_date) AS month_name,

    EXTRACT(QUARTER FROM review_date) AS quarter,

    EXTRACT(YEAR FROM review_date) AS year

FROM
    `amazon-reviews-data-warehouse.silver.silver_reviews`

WHERE review_date IS NOT NULL;
