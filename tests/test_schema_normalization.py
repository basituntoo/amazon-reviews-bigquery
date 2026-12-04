import unittest

from scripts.bronze.load_bronze_bigquery import (
    FILES,
    build_metadata_replace_sql,
    build_review_delta_sql,
    normalize_bigquery_type,
)


class BigQueryTypeNormalizationTests(unittest.TestCase):
    def test_integer_alias_matches_int64(self):
        self.assertEqual(normalize_bigquery_type("INTEGER"), "INT64")
        self.assertEqual(normalize_bigquery_type("INT64"), "INT64")

    def test_float_alias_matches_float64(self):
        self.assertEqual(normalize_bigquery_type("FLOAT"), "FLOAT64")
        self.assertEqual(normalize_bigquery_type("FLOAT64"), "FLOAT64")

    def test_other_aliases_are_normalized(self):
        self.assertEqual(normalize_bigquery_type("BOOLEAN"), "BOOL")
        self.assertEqual(normalize_bigquery_type("RECORD"), "STRUCT")

    def test_type_comparison_is_case_and_whitespace_insensitive(self):
        self.assertEqual(normalize_bigquery_type(" float "), "FLOAT64")
        self.assertEqual(normalize_bigquery_type(" string "), "STRING")


class IncrementalIngestionSqlTests(unittest.TestCase):
    def test_review_delta_selects_only_new_composite_keys(self):
        sql = build_review_delta_sql("test-project")

        self.assertIn(
            "CREATE OR REPLACE TABLE `test-project.bronze._delta_raw_reviews`",
            sql,
        )
        self.assertIn("FROM `test-project.bronze._stg_raw_reviews`", sql)
        self.assertIn("PARTITION BY reviewerID, asin, unixReviewTime", sql)
        self.assertIn("QUALIFY ROW_NUMBER()", sql)
        self.assertIn("WHERE NOT EXISTS", sql)
        self.assertIn("T.reviewerID = S.reviewerID", sql)
        self.assertIn("T.asin = S.asin", sql)
        self.assertIn("T.unixReviewTime = S.unixReviewTime", sql)
        self.assertNotIn(
            "CREATE OR REPLACE TABLE `test-project.bronze.raw_reviews`",
            sql,
        )
        self.assertNotIn("UNION ALL", sql)
        self.assertNotIn("MERGE", sql)

    def test_metadata_ctas_upsert_uses_asin_and_prefers_staging(self):
        sql = build_metadata_replace_sql("test-project")
        self.assertIn("CREATE OR REPLACE TABLE", sql)
        self.assertIn("raw_product_metadata", sql)
        self.assertIn("_stg_raw_product_metadata", sql)
        self.assertIn("PARTITION BY asin", sql)
        self.assertIn("ORDER BY _source_priority DESC, metadataid DESC", sql)
        self.assertIn("UNION ALL", sql)
        self.assertNotIn("MERGE", sql)

    def test_source_row_counts_are_baselines_not_fixed_load_limits(self):
        self.assertEqual(
            [item["baseline_rows"] for item in FILES],
            [278677, 23033],
        )
        self.assertNotIn("expected_rows", FILES[0])

    def test_review_key_requires_timestamp(self):
        self.assertEqual(
            FILES[0]["key_columns"],
            ["reviewerID", "asin", "unixReviewTime"],
        )


if __name__ == "__main__":
    unittest.main()
