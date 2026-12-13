from __future__ import annotations

import io
import json
import re
import unittest

import numpy as np
import pandas as pd

from app import app, clean_dataset
from visualization import build_visualization_data


class VisualizationTests(unittest.TestCase):
    def test_comparison_uses_actual_frames_and_preserves_original(self) -> None:
        original = pd.DataFrame(
            {
                "measure": [1.0, 2.0, 2.0, 4.0, np.nan],
                "status": [" active ", "PENDING", "PENDING", "active", "pending"],
                "empty": [None, None, None, None, None],
            }
        )
        snapshot = original.copy(deep=True)

        cleaned, summary = clean_dataset(original)
        comparison = build_visualization_data(
            original, cleaned, summary["missing_handled"], summary["outlier_rows_removed"]
        )

        pd.testing.assert_frame_equal(original, snapshot)
        self.assertEqual(summary["duplicates_removed"], 1)
        self.assertEqual(summary["outlier_rows_removed"], 1)
        self.assertEqual(set(cleaned["status"]), {"Active", "Pending"})
        self.assertEqual(comparison["missing"]["total_before"], 6)
        self.assertEqual(comparison["missing"]["total_after"], 3)
        self.assertEqual(comparison["missing"]["handled"], 1)
        self.assertEqual(comparison["duplicates"]["before"], 1)
        self.assertEqual(comparison["duplicates"]["after"], 1)
        self.assertEqual(sum(comparison["numerical"]["measure"]["histogram"]["before"]), 4)
        self.assertEqual(sum(comparison["numerical"]["measure"]["histogram"]["after"]), 3)

    def test_empty_columns_and_constant_values_are_supported(self) -> None:
        original = pd.DataFrame(
            {"constant": [7, 7, 7], "empty": [None, None, None], "label": ["x", "y", "x"]}
        )

        cleaned, summary = clean_dataset(original)
        comparison = build_visualization_data(
            original, cleaned, summary["missing_handled"], summary["outlier_rows_removed"]
        )

        self.assertEqual(cleaned.columns.tolist(), original.columns.tolist())
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(int(cleaned["empty"].isna().sum()), 2)
        self.assertEqual(comparison["correlation"]["columns"], ["constant"])
        self.assertEqual(comparison["missing"]["handled"], 0)
        self.assertEqual(comparison["missing"]["reduction_pct"], 33.33)

    def test_categorical_only_and_issue_free_datasets_are_supported(self) -> None:
        original = pd.DataFrame({"status": ["active", "pending", "inactive"]})
        cleaned, summary = clean_dataset(original)
        comparison = build_visualization_data(
            original, cleaned, summary["missing_handled"], summary["outlier_rows_removed"]
        )

        self.assertEqual(set(cleaned["status"]), {"Active", "Pending", "Inactive"})
        self.assertEqual(comparison["numeric_columns"], [])
        self.assertEqual(comparison["categories"]["status"]["before"]["total_categories"], 3)
        self.assertEqual(comparison["missing"]["total_before"], 0)
        self.assertEqual(comparison["duplicates"]["removed"], 0)

    def test_empty_cleaned_result_and_invalid_csv_are_reported(self) -> None:
        rows = 10
        columns = {
            f"feature_{index}": [100 if row == index else 0 for row in range(rows)]
            for index in range(rows)
        }
        original = pd.DataFrame(columns)
        cleaned, summary = clean_dataset(original)
        comparison = build_visualization_data(
            original, cleaned, summary["missing_handled"], summary["outlier_rows_removed"]
        )
        self.assertTrue(cleaned.empty)
        self.assertEqual(comparison["structure"]["rows_after"], 0)

        app.config["TESTING"] = True
        response = app.test_client().post(
            "/process",
            data={"file": (io.BytesIO(b'a,b\n"broken'), "invalid.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"valid CSV", response.data)

    def test_upload_comparisons_are_scoped_to_each_request(self) -> None:
        app.config["TESTING"] = True
        client = app.test_client()

        first = client.post(
            "/process",
            data={"file": (io.BytesIO(b"value,label\n1,A\n,B\n"), "first.csv")},
            content_type="multipart/form-data",
        )
        second = client.post(
            "/process",
            data={"file": (io.BytesIO(b"value,label\n5,Z\n6,Y\n"), "second.csv")},
            content_type="multipart/form-data",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        first_json = re.search(
            r'id="visualization-data" type="application/json">(.*?)</script>',
            first.get_data(as_text=True),
        )
        second_json = re.search(
            r'id="visualization-data" type="application/json">(.*?)</script>',
            second.get_data(as_text=True),
        )
        self.assertIsNotNone(first_json)
        self.assertIsNotNone(second_json)
        first_data = json.loads(first_json.group(1))
        second_data = json.loads(second_json.group(1))
        self.assertEqual(first_data["missing"]["total_before"], 1)
        self.assertEqual(second_data["missing"]["total_before"], 0)
        self.assertEqual(first_data["categories"]["label"]["before"]["labels"], ["A", "B"])
        self.assertEqual(second_data["categories"]["label"]["before"]["labels"], ["Z", "Y"])


if __name__ == "__main__":
    unittest.main()
