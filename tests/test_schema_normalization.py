import unittest

from scripts.bronze.load_bronze_bigquery import normalize_bigquery_type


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


if __name__ == "__main__":
    unittest.main()
