from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

SCATTER_LIMIT = 2000
COLUMN_SELECTOR_LIMIT = 30
CATEGORY_LIMIT = 15
HEATMAP_COLUMN_LIMIT = 30


def _number(value: Any) -> float | None:
    if pd.isna(value):
        return None
    result = float(value)
    return result if np.isfinite(result) else None


def _numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    values = pd.to_numeric(frame[column], errors="coerce")
    return values.replace([np.inf, -np.inf], np.nan).dropna()


def _profile_numeric(frame: pd.DataFrame, column: str) -> dict[str, Any]:
    values = _numeric_series(frame, column)
    if values.empty:
        return {"stats": None, "histogram": None, "box": None}

    q1 = float(values.quantile(0.25))
    median = float(values.median())
    q3 = float(values.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    inlier_values = values[values.between(lower_bound, upper_bound)]
    outliers = values[~values.between(lower_bound, upper_bound)]
    box = {
        "q1": q1,
        "median": median,
        "q3": q3,
        "lowerfence": float(inlier_values.min()) if not inlier_values.empty else q1,
        "upperfence": float(inlier_values.max()) if not inlier_values.empty else q3,
        "outliers": [_number(value) for value in outliers.iloc[:1000]],
        "outliers_limited": len(outliers) > 1000,
    }
    stats = {
        "count": int(values.size),
        "mean": _number(values.mean()),
        "median": median,
        "min": float(values.min()),
        "max": float(values.max()),
        "std": _number(values.std()),
    }
    return {"stats": stats, "box": box}


def _histogram_pair(
    before: pd.Series, after: pd.Series, bins: int = 30
) -> dict[str, Any]:
    values = pd.concat([before, after], ignore_index=True).dropna()
    if values.empty:
        return {"edges": [], "before": [], "after": []}

    low = float(values.min())
    high = float(values.max())
    if low == high:
        padding = max(abs(low) * 0.01, 0.5)
        low -= padding
        high += padding
    edges = np.linspace(low, high, bins + 1)
    before_counts = np.histogram(before.dropna().to_numpy(), bins=edges)[0]
    after_counts = np.histogram(after.dropna().to_numpy(), bins=edges)[0]
    return {
        "edges": [_number(value) for value in edges],
        "before": before_counts.astype(int).tolist(),
        "after": after_counts.astype(int).tolist(),
    }


def _category_counts(frame: pd.DataFrame, column: str) -> dict[str, Any]:
    values = frame[column].dropna()
    counts = values.astype(str).value_counts()
    total_categories = int(counts.size)
    counts = counts.iloc[:CATEGORY_LIMIT]
    return {
        "labels": counts.index.tolist(),
        "counts": counts.astype(int).tolist(),
        "total_categories": total_categories,
        "limited": total_categories > CATEGORY_LIMIT,
    }


def _numeric_columns(frame: pd.DataFrame) -> list[str]:
    return frame.select_dtypes(include=[np.number]).columns.tolist()


def quality_score(frame: pd.DataFrame) -> int:
    """Average cell completeness and non-duplicate row rate, expressed as a percent."""
    if not len(frame) or not frame.shape[1]:
        return 0
    cell_count = frame.shape[0] * frame.shape[1]
    completeness = 100 * (1 - int(frame.isna().sum().sum()) / cell_count)
    unique_rows = 100 * (1 - int(frame.duplicated().sum()) / len(frame))
    return int(round((completeness + unique_rows) / 2))


def _correlation(frame: pd.DataFrame, columns: list[str]) -> list[list[float | None]]:
    if not columns:
        return []
    numeric = frame.loc[:, columns].apply(pd.to_numeric, errors="coerce")
    numeric = numeric.replace([np.inf, -np.inf], np.nan)
    matrix = numeric.corr().to_numpy()
    return [[_number(value) for value in row] for row in matrix]


def _sample_numeric_frame(
    frame: pd.DataFrame, columns: list[str], limit: int = SCATTER_LIMIT
) -> dict[str, list[float | None]]:
    values = frame.loc[:, columns].apply(pd.to_numeric, errors="coerce")
    values = values.replace([np.inf, -np.inf], np.nan)
    if len(values) > limit:
        values = values.sample(limit, random_state=42)
    return {
        str(column): [_number(value) for value in values[column]]
        for column in columns
    }


def build_visualization_data(
    original: pd.DataFrame,
    cleaned: pd.DataFrame,
    missing_handled: int,
    outlier_rows_removed: int,
) -> dict[str, Any]:
    """Build compact chart data from the actual original and cleaned frames."""
    original_columns = original.columns.tolist()
    cleaned_columns = cleaned.columns.tolist()
    common_columns = [column for column in original_columns if column in cleaned_columns]

    missing = []
    for column in common_columns:
        original_count = int(original[column].isna().sum())
        cleaned_count = int(cleaned[column].isna().sum())
        missing.append(
            {
                "column": str(column),
                "before": original_count,
                "after": cleaned_count,
                "before_pct": round(original_count * 100 / len(original), 2) if len(original) else 0,
                "after_pct": round(cleaned_count * 100 / len(cleaned), 2) if len(cleaned) else 0,
            }
        )

    original_numeric = _numeric_columns(original)
    cleaned_numeric = _numeric_columns(cleaned)
    numeric_columns = [
        column for column in common_columns
        if column in original_numeric and column in cleaned_numeric
    ]
    boolean_columns = [
        column for column in common_columns
        if pd.api.types.is_bool_dtype(original[column])
        or pd.api.types.is_bool_dtype(cleaned[column])
    ]
    categorical_columns = [
        column for column in common_columns
        if column not in numeric_columns and column not in boolean_columns
    ]

    numerical = {}
    for column in numeric_columns:
        before_values = _numeric_series(original, column)
        after_values = _numeric_series(cleaned, column)
        before_profile = _profile_numeric(original, column)
        after_profile = _profile_numeric(cleaned, column)
        numerical[str(column)] = {
            "before": before_profile,
            "after": after_profile,
            "histogram": _histogram_pair(before_values, after_values),
        }

    categories = {
        str(column): {
            "before": _category_counts(original, column),
            "after": _category_counts(cleaned, column),
        }
        for column in categorical_columns
    }

    heatmap_columns = numeric_columns[:HEATMAP_COLUMN_LIMIT]
    scatter_numeric_columns = numeric_columns[:COLUMN_SELECTOR_LIMIT]
    scatter_columns = [str(column) for column in scatter_numeric_columns]
    scatter = {
        "before": _sample_numeric_frame(original, scatter_numeric_columns),
        "after": _sample_numeric_frame(cleaned, scatter_numeric_columns),
    }

    original_duplicates = int(original.duplicated().sum())
    cleaned_duplicates = int(cleaned.duplicated().sum())
    missing_before = int(original.isna().sum().sum())
    missing_after = int(cleaned.isna().sum().sum())
    rows_before, columns_before = original.shape
    rows_after, columns_after = cleaned.shape
    return {
        "missing": {
            "columns": missing,
            "total_before": missing_before,
            "total_after": missing_after,
            "handled": missing_handled,
            "reduction_pct": round(
                (missing_before - missing_after) * 100 / missing_before, 2
            ) if missing_before else 0,
        },
        "duplicates": {
            "before": original_duplicates,
            "after": cleaned_duplicates,
            "removed": original_duplicates,
        },
        "quality": {
            "before": quality_score(original),
            "after": quality_score(cleaned),
        },
        "structure": {
            "rows_before": rows_before,
            "rows_after": rows_after,
            "columns_before": columns_before,
            "columns_after": columns_after,
            "numeric_before": len(original_numeric),
            "numeric_after": len(cleaned_numeric),
            "categorical_before": len(
                original.select_dtypes(exclude=[np.number, "bool"]).columns
            ),
            "categorical_after": len(
                cleaned.select_dtypes(exclude=[np.number, "bool"]).columns
            ),
            "boolean_before": len(original.select_dtypes(include=["bool"]).columns),
            "boolean_after": len(cleaned.select_dtypes(include=["bool"]).columns),
            "missing_before": missing_before,
            "missing_after": missing_after,
            "duplicates_before": original_duplicates,
            "duplicates_after": cleaned_duplicates,
        },
        "row_changes": {
            "duplicates_removed": original_duplicates,
            "outlier_rows_removed": outlier_rows_removed,
        },
        "numerical": numerical,
        "categories": categories,
        "numeric_columns": [str(column) for column in numeric_columns],
        "categorical_columns": [str(column) for column in categorical_columns],
        "boolean_columns": [str(column) for column in boolean_columns],
        "correlation": {
            "columns": [str(column) for column in heatmap_columns],
            "before": _correlation(original, heatmap_columns),
            "after": _correlation(cleaned, heatmap_columns),
            "limited": len(numeric_columns) > HEATMAP_COLUMN_LIMIT,
        },
        "scatter": scatter,
        "scatter_columns": scatter_columns,
        "scatter_columns_limited": len(numeric_columns) > COLUMN_SELECTOR_LIMIT,
        "scatter_limited": SCATTER_LIMIT,
        "category_limit": CATEGORY_LIMIT,
    }
