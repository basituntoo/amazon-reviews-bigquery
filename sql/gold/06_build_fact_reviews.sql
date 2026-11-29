
-- Build Gold Fact Reviews
-- Sources: silver.silver_reviews,
--          gold.dim_product,
--          gold.dim_date
--
-- Grain: One row per customer review

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.fact_reviews`
AS

SELECT

    r.source_review_id,

    p.product_key,

    d.date_key,

    r.reviewer_id,

    r.rating,

    r.helpful_votes,

    r.total_votes,

    r.review_text,

    r.summary

FROM
    `amazon-reviews-data-warehouse.silver.silver_reviews` AS r

INNER JOIN
    `amazon-reviews-data-warehouse.gold.dim_product` AS p
    ON r.asin = p.asin

INNER JOIN
    `amazon-reviews-data-warehouse.gold.dim_date` AS d
    ON r.review_date = d.full_date;
