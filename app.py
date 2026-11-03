from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from flask import Flask, render_template, request
from sklearn.impute import SimpleImputer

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


def compute_quality_score(before_rows: int, after_rows: int, missing_before: int, missing_after: int) -> int:
    if before_rows == 0:
        return 100
    duplication_drop = max(0, before_rows - after_rows)
    quality = 100 - (missing_after * 10) - (duplication_drop * 5)
    quality = int(max(0, min(100, quality)))
    return quality


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    standardized = df.copy()

    for column in standardized.columns:
        if standardized[column].dtype == "object":
            standardized[column] = standardized[column].astype(str).str.strip()
            standardized[column] = standardized[column].replace({"nan": "", "None": "", "NaN": ""})

    if "email" in standardized.columns:
        standardized["email"] = standardized["email"].astype(str).str.lower().str.replace(r"\s+", "", regex=True)

    if "city" in standardized.columns:
        standardized["city"] = standardized["city"].astype(str).str.title()

    if "status" in standardized.columns:
        standardized["status"] = standardized["status"].astype(str).str.capitalize()

    return standardized


def remove_outliers(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    numeric_cols = cleaned.select_dtypes(include=[np.number]).columns.tolist()

    if not numeric_cols:
        return cleaned

    mask = pd.Series(True, index=cleaned.index)
    for column in numeric_cols:
        q1 = cleaned[column].quantile(0.25)
        q3 = cleaned[column].quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        mask &= cleaned[column].between(lower_bound, upper_bound, inclusive="both")

    cleaned = cleaned.loc[mask].reset_index(drop=True)
    return cleaned


def clean_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    original_df = df.copy()
    missing_before = int(original_df.isna().sum().sum())
    before_rows = len(original_df)

    cleaned = original_df.drop_duplicates().reset_index(drop=True)
    numeric_columns = cleaned.select_dtypes(include=[np.number]).columns.tolist()
    object_columns = cleaned.select_dtypes(exclude=[np.number]).columns.tolist()

    if numeric_columns:
        numeric_imputer = SimpleImputer(strategy="median")
        cleaned[numeric_columns] = numeric_imputer.fit_transform(cleaned[numeric_columns])

    if object_columns:
        object_imputer = SimpleImputer(strategy="most_frequent")
        cleaned[object_columns] = object_imputer.fit_transform(cleaned[object_columns])

    cleaned = standardize_columns(cleaned)
    cleaned = remove_outliers(cleaned)
    cleaned = cleaned.reset_index(drop=True)

    missing_after = int(cleaned.isna().sum().sum())
    after_rows = len(cleaned)
    duplicates_removed = int(before_rows - len(cleaned))
    outlier_rows_removed = int(before_rows - len(cleaned))

    summary = {
        "before_rows": before_rows,
        "after_rows": after_rows,
        "duplicates_removed": duplicates_removed,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "outlier_rows_removed": outlier_rows_removed,
        "quality_score": compute_quality_score(before_rows, after_rows, missing_before, missing_after),
        "columns": list(cleaned.columns),
        "cleaned_preview": cleaned.head(10).to_dict(orient="records"),
    }

    return cleaned, summary


@app.route("/")
def index():
    sample_df = load_sample_data()
    _, summary = clean_dataset(sample_df)
    return render_template("index.html", summary=summary, preview=summary["cleaned_preview"])


@app.route("/process", methods=["POST"])
def process_data():
    uploaded_file = request.files.get("file")

    if uploaded_file and uploaded_file.filename:
        try:
            data = pd.read_csv(uploaded_file)
        except Exception:
            sample_df = load_sample_data()
            _, summary = clean_dataset(sample_df)
            return render_template("index.html", summary=summary, preview=summary["cleaned_preview"], error="Upload failed. Please add a valid CSV file.")
    else:
        data = load_sample_data()

    cleaned_df, summary = clean_dataset(data)
    return render_template("index.html", summary=summary, preview=summary["cleaned_preview"], cleaned_df=cleaned_df)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
