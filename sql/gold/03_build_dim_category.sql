
-- Build Gold Category Dimension
-- Source: silver.silver_product_categories

CREATE OR REPLACE TABLE
`amazon-reviews-data-warehouse.gold.dim_category`
AS

SELECT
    ROW_NUMBER() OVER (
        ORDER BY category_path
    ) AS category_key,

    category_path,
    category_level_1,
    category_level_2,
    category_level_3,
    category_level_4,
    category_level_5,
    category_level_6,
    category_level_7

FROM (
    SELECT DISTINCT
        category_path,
        category_level_1,
        category_level_2,
        category_level_3,
        category_level_4,
        category_level_5,
        category_level_6,
        category_level_7

    FROM
        `amazon-reviews-data-warehouse.silver.silver_product_categories`

    WHERE category_path IS NOT NULL
);
