
-- Build cleaned Silver reviews table
-- Source: Bronze raw_reviews

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.silver.silver_reviews`
AS

WITH source_data AS (

    SELECT
        int64_field_0,
        reviewerID,
        asin,
        reviewerName,
        helpful,
        reviewText,
        overall,
        summary,
        unixReviewTime,
        reviewTime,

        REGEXP_EXTRACT_ALL(helpful, r'\d+') AS helpful_values

    FROM
        `amazon-reviews-data-warehouse.bronze.raw_reviews`
)

SELECT
    int64_field_0 AS source_review_id,
    reviewerID AS reviewer_id,
    asin,
    reviewerName AS reviewer_name,

    SAFE_CAST(
        helpful_values[SAFE_OFFSET(0)] AS INT64
    ) AS helpful_votes,

    SAFE_CAST(
        helpful_values[SAFE_OFFSET(1)] AS INT64
    ) AS total_votes,

    reviewText AS review_text,
    overall AS rating,
    summary,

    unixReviewTime AS review_unix_timestamp,

    TIMESTAMP_SECONDS(unixReviewTime)
        AS review_timestamp,

    DATE(TIMESTAMP_SECONDS(unixReviewTime))
        AS review_date,

    reviewTime AS source_review_time

FROM source_data;
