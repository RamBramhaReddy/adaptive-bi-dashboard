"""
profiler.py
Classify columns of a merged analysis table so the dashboard builder
knows what to do with each: date axis, dimension (filter/breakdown),
measure (KPI/aggregate), or id (ignore).
"""
import pandas as pd


def profile_columns(df: pd.DataFrame) -> dict:
    n_rows = len(df)
    dates, dimensions, measures, ids = [], [], [], []

    for col in df.columns:
        s = df[col]
        nunique = s.nunique(dropna=True)

        if pd.api.types.is_datetime64_any_dtype(s):
            dates.append(col)
            continue

        if pd.api.types.is_numeric_dtype(s):
            # near-unique numeric with "id"/"code" in name -> id, not measure
            if nunique > n_rows * 0.9 or any(
                k in col.lower() for k in ("id", "code")
            ):
                ids.append(col)
            else:
                measures.append(col)
            continue

        # object/string columns
        if nunique <= max(50, n_rows * 0.3):
            dimensions.append(col)
        else:
            ids.append(col)  # too many unique values -> free text / id-like

    return {
        "date_cols": dates,
        "dimension_cols": dimensions,
        "measure_cols": measures,
        "id_cols": ids,
    }
