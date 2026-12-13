from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from flask import Flask, render_template, request

from visualization import build_visualization_data, quality_score

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
Path(app.config["UPLOAD_FOLDER"]).mkdir(exist_ok=True)


def load_sample_data() -> pd.DataFrame:
    sample_path = Path(__file__).parent / "sample_data.csv"
    if sample_path.exists():
        return pd.read_csv(sample_path)
    return pd.DataFrame(
        {
            "customer_id": [101, 102, 103, 101, 104],
            "age": [29, np.nan, 34, 29, 51],
            "income": [45000, 52000, 81000, 45000, 43000],
            "city": ["New York", "London", "Paris", "New York", "Tokyo"],
            "email": ["alice@example.com", "bob@example.com", "", "alice@example.com", "charlie@example.com"],
            "score": [88, 90, 95, 88, 72],
        }
    )


def compute_quality_score(df: pd.DataFrame) -> int:
    return quality_score(df)


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    standardized = df.copy()

    for column in standardized.columns:
        if pd.api.types.is_object_dtype(standardized[column]) or pd.api.types.is_string_dtype(standardized[column]):
            standardized[column] = standardized[column].map(
                lambda value: value.strip() if isinstance(value, str) else value
            )

    if "email" in standardized.columns:
        standardized["email"] = standardized["email"].map(
            lambda value: re.sub(r"\s+", "", value.lower()) if isinstance(value, str) else value
        )

    if "city" in standardized.columns:
        standardized["city"] = standardized["city"].map(
            lambda value: value.title() if isinstance(value, str) else value
        )

    if "status" in standardized.columns:
        standardized["status"] = standardized["status"].map(
            lambda value: value.capitalize() if isinstance(value, str) else value
        )

    return standardized


def remove_outliers(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    numeric_cols = cleaned.select_dtypes(include=[np.number]).columns.tolist()

    if not numeric_cols:
        return cleaned

    mask = pd.Series(True, index=cleaned.index)
    for column in numeric_cols:
        values = cleaned[column].replace([np.inf, -np.inf], np.nan)
        finite_values = values.dropna()
        if finite_values.empty:
            continue
        q1 = finite_values.quantile(0.25)
        q3 = finite_values.quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        mask &= values.isna() | values.between(lower_bound, upper_bound, inclusive="both")

    cleaned = cleaned.loc[mask].reset_index(drop=True)
    return cleaned


def clean_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    original_df = df.copy(deep=True)
    missing_before = int(original_df.isna().sum().sum())
    before_rows = len(original_df)
    duplicates_before = int(original_df.duplicated().sum())

    cleaned = original_df.drop_duplicates().reset_index(drop=True)
    rows_after_deduplication = len(cleaned)
    missing_after_deduplication = int(cleaned.isna().sum().sum())
    numeric_columns = cleaned.select_dtypes(include=[np.number]).columns.tolist()

    if numeric_columns:
        for column in numeric_columns:
            cleaned[column] = cleaned[column].replace([np.inf, -np.inf], np.nan)
            median = cleaned[column].median()
            if pd.notna(median):
                cleaned[column] = cleaned[column].fillna(median)

    object_columns = cleaned.select_dtypes(include=["object", "string", "category"]).columns.tolist()
    for column in object_columns:
        mode = cleaned[column].mode(dropna=True)
        if not mode.empty:
            cleaned[column] = cleaned[column].fillna(mode.iloc[0])

    missing_after_imputation = int(cleaned.isna().sum().sum())
    cleaned = standardize_columns(cleaned)
    cleaned = remove_outliers(cleaned)
    cleaned = cleaned.reset_index(drop=True)

    missing_after = int(cleaned.isna().sum().sum())
    after_rows = len(cleaned)
    outlier_rows_removed = int(rows_after_deduplication - len(cleaned))

    summary = {
        "before_rows": before_rows,
        "after_rows": after_rows,
        "duplicates_removed": duplicates_before,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "missing_handled": max(0, missing_after_deduplication - missing_after_imputation),
        "outlier_rows_removed": outlier_rows_removed,
        "quality_score": compute_quality_score(cleaned),
        "columns": list(cleaned.columns),
        "cleaned_preview": cleaned.head(10).to_dict(orient="records"),
    }

    return cleaned, summary


@app.route("/")
def index():
    sample_df = load_sample_data()
    cleaned_df, summary = clean_dataset(sample_df)
    return render_template(
        "index.html",
        summary=summary,
        preview=summary["cleaned_preview"],
        visualization=build_visualization_data(
            sample_df,
            cleaned_df,
            summary["missing_handled"],
            summary["outlier_rows_removed"],
        ),
    )


@app.route("/process", methods=["POST"])
def process_data():
    uploaded_file = request.files.get("file")

    if uploaded_file and uploaded_file.filename:
        try:
            data = pd.read_csv(uploaded_file)
        except (pd.errors.ParserError, UnicodeDecodeError, ValueError):
            empty_df = pd.DataFrame()
            _, summary = clean_dataset(empty_df)
            return render_template(
                "index.html",
                summary=summary,
                preview=[],
                visualization=None,
                error="Upload failed. Please add a valid CSV file.",
            ), 400
    else:
        data = load_sample_data()

    original_df = data.copy(deep=True)
    cleaned_df, summary = clean_dataset(original_df)
    return render_template(
        "index.html",
        summary=summary,
        preview=summary["cleaned_preview"],
        visualization=build_visualization_data(
            original_df,
            cleaned_df,
            summary["missing_handled"],
            summary["outlier_rows_removed"],
        ),
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
