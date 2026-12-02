-- Build Gold Review Details
-- Source: silver.silver_reviews
--
-- Grain: One row per customer review.
--
-- Design:
-- Stores descriptive review information separately
-- from the numerical fact table.

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.review_details`
AS

SELECT
    source_review_id,
    reviewer_id,
    review_text,
    summary

FROM
    `amazon-reviews-data-warehouse.silver.silver_reviews`;
