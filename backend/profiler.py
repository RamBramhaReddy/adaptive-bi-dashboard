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
            # near-unique numeric with "id"/"code" or geo coordinate hints in name -> id, not measure
            if nunique > n_rows * 0.9 or any(
                k in col.lower() for k in ("id", "code", "zip", "post", "lat", "lng", "lon", "coord", "gps")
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

    sorted_dimensions = _sort_dimensions_hierarchically(df, dimensions)

    return {
        "date_cols": dates,
        "dimension_cols": sorted_dimensions,
        "measure_cols": measures,
        "id_cols": ids,
    }

def _sort_dimensions_hierarchically(df: pd.DataFrame, dimension_cols: list) -> list:
    if len(dimension_cols) <= 1:
        return dimension_cols
        
    scores = {col: 0 for col in dimension_cols}
    sample_df = df.sample(min(len(df), 10000)) if len(df) > 10000 else df
    
    for i, col_A in enumerate(dimension_cols):
        for j, col_B in enumerate(dimension_cols):
            if i == j:
                continue
            
            try:
                grouped = sample_df.groupby(col_B)[col_A].nunique()
                if grouped.mean() <= 1.05:
                    scores[col_A] += 1
            except Exception:
                pass
                
    cardinalities = {col: df[col].nunique(dropna=True) for col in dimension_cols}
    return sorted(dimension_cols, key=lambda c: (-scores[c], cardinalities[c]))
