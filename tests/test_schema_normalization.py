import unittest

from scripts.bronze.load_bronze_bigquery import (
    FILES,
    build_metadata_merge_sql,
    build_review_merge_sql,
    normalize_bigquery_type,
    review_fingerprint,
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
    def test_review_fingerprint_uses_composite_key_not_generated_index(self):
        expression = review_fingerprint("R")
        self.assertIn("R.reviewerID", expression)
        self.assertIn("R.asin", expression)
        self.assertIn("R.unixReviewTime", expression)
        self.assertNotIn("int64_field_0", expression)
        self.assertNotIn("R.reviewText", expression)

    def test_review_merge_deduplicates_and_updates_changed_attributes(self):
        sql = build_review_merge_sql("test-project")
        self.assertIn("raw_reviews", sql)
        self.assertIn("PARTITION BY _row_hash", sql)
        self.assertIn("WHEN MATCHED AND", sql)
        self.assertIn("THEN UPDATE SET", sql)
        self.assertIn("WHEN NOT MATCHED THEN", sql)
        self.assertNotIn("int64_field_0 = S.int64_field_0", sql)

    def test_metadata_merge_uses_asin_and_updates_changed_attributes(self):
        sql = build_metadata_merge_sql("test-project")
        self.assertIn("raw_product_metadata", sql)
        self.assertIn("PARTITION BY asin", sql)
        self.assertIn("ON T.asin = S.asin", sql)
        self.assertIn("THEN UPDATE SET", sql)
        self.assertIn("WHEN NOT MATCHED THEN", sql)

    def test_source_row_counts_are_baselines_not_fixed_load_limits(self):
        self.assertEqual([item["baseline_rows"] for item in FILES], [278677, 23033])
        self.assertNotIn("expected_rows", FILES[0])

    def test_review_key_requires_timestamp(self):
        self.assertEqual(
            FILES[0]["key_columns"],
            ["reviewerID", "asin", "unixReviewTime"],
        )


if __name__ == "__main__":
    unittest.main()
