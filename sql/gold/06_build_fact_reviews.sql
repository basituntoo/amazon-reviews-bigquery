-- Build Gold Fact Reviews
-- Sources:
--   silver.silver_reviews
--   gold.dim_product
--   gold.dim_date
--
-- Grain: One row per customer review.
--
-- Design:
-- Contains numerical measures and dimension keys only.
-- Descriptive review information is stored in review_details.

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.fact_reviews`
AS

SELECT
    r.source_review_id,
    p.product_key,
    d.date_key,
    r.rating,
    r.helpful_votes,
    r.total_votes

FROM
    `amazon-reviews-data-warehouse.silver.silver_reviews` AS r

INNER JOIN
    `amazon-reviews-data-warehouse.gold.dim_product` AS p
    ON r.asin = p.asin

INNER JOIN
    `amazon-reviews-data-warehouse.gold.dim_date` AS d
    ON r.review_date = d.full_date;
