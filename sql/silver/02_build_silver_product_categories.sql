
-- Build Silver product-category relationships
-- Handles nested category strings and preserves apostrophes.

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.silver.silver_product_categories`
AS

WITH category_paths AS (
    SELECT
        asin,
        categories,
        category_path
    FROM
        `amazon-reviews-data-warehouse.bronze.raw_product_metadata`,
        UNNEST(
            REGEXP_EXTRACT_ALL(
                categories,
                r'\[[^\[\]]*\]'
            )
        ) AS category_path
),

parsed AS (
    SELECT
        asin,
        category_path,

        ARRAY(
            SELECT
                SUBSTR(token, 2, LENGTH(token) - 2)
            FROM
                UNNEST(
                    REGEXP_EXTRACT_ALL(
                        category_path,
                        r"\x27[^\x27]*\x27|\"[^\"]*\""
                    )
                ) AS token
        ) AS category_levels

    FROM category_paths
)

SELECT
    asin,

    ARRAY_TO_STRING(category_levels, ' > ')
        AS category_path,

    category_levels[SAFE_OFFSET(0)]
        AS category_level_1,

    category_levels[SAFE_OFFSET(1)]
        AS category_level_2,

    category_levels[SAFE_OFFSET(2)]
        AS category_level_3,

    category_levels[SAFE_OFFSET(3)]
        AS category_level_4,

    category_levels[SAFE_OFFSET(4)]
        AS category_level_5,

    category_levels[SAFE_OFFSET(5)]
        AS category_level_6,

    category_levels[SAFE_OFFSET(6)]
        AS category_level_7

FROM parsed
WHERE ARRAY_LENGTH(category_levels) > 0;
