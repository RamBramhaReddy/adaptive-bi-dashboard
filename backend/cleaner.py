"""
cleaner.py
Auto-clean datasets before profiling/modeling. Runs safe, reversible fixes
only — never silently drops data without reporting it.
Returns (cleaned_df, report) so the UI can show what happened.
"""
import pandas as pd
import numpy as np


def auto_clean(df: pd.DataFrame, name: str = "") -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    report = {"dataset": name, "actions": [], "warnings": []}

    # 1. Strip whitespace, normalize column names
    orig_cols = list(df.columns)
    df.columns = [str(c).strip() for c in df.columns]
    if list(df.columns) != orig_cols:
        report["actions"].append("Trimmed whitespace in column names")

    # 2. Drop fully empty rows/columns
    n_before = len(df)
    df = df.dropna(how="all")
    if len(df) < n_before:
        report["actions"].append(f"Dropped {n_before - len(df)} fully empty rows")

    empty_cols = [c for c in df.columns if df[c].isna().all()]
    if empty_cols:
        df = df.drop(columns=empty_cols)
        report["actions"].append(f"Dropped empty columns: {empty_cols}")

    # 3. Drop exact duplicate rows
    n_before = len(df)
    df = df.drop_duplicates()
    if len(df) < n_before:
        report["actions"].append(f"Removed {n_before - len(df)} duplicate rows")

    # 4. Per-column cleanup
    for col in df.columns:
        s = df[col]

        if s.dtype == object:
            # strip whitespace in string cells
            stripped = s.astype(str).str.strip()
            if not stripped.equals(s.astype(str)):
                df[col] = stripped.where(s.notna(), s)
                report["actions"].append(f"Trimmed whitespace in '{col}'")

            # try numeric coercion (handles "1,200" style numbers, stray $ etc.)
            cleaned_numeric = pd.to_numeric(
                s.astype(str).str.replace(",", "").str.replace("$", "").str.replace("%", ""),
                errors="coerce",
            )
            non_null = s.notna().sum()
            if non_null > 0 and cleaned_numeric.notna().sum() / non_null > 0.9:
                df[col] = cleaned_numeric
                report["actions"].append(f"Converted '{col}' to numeric")
                continue

            # try date coercion
            parsed_date = pd.to_datetime(s, errors="coerce", format="mixed")
            if non_null > 0 and parsed_date.notna().sum() / non_null > 0.9:
                df[col] = parsed_date
                report["actions"].append(f"Converted '{col}' to datetime")
                continue

            # normalize inconsistent casing/spacing in categorical text
            # (e.g. "north america", "North America ", "NORTH AMERICA")
            nunique_raw = df[col].nunique(dropna=True)
            normalized = df[col].astype(str).str.strip().str.title()
            nunique_norm = normalized.nunique(dropna=True)
            if 0 < nunique_norm < nunique_raw:
                df[col] = normalized.where(df[col].notna(), df[col])
                report["actions"].append(
                    f"Normalized casing in '{col}' ({nunique_raw} -> {nunique_norm} unique values)"
                )

        # 5. Missing value report (no silent auto-fill for numeric — flag only)
        null_count = df[col].isna().sum()
        null_pct = df[col].isna().mean()
        if null_count > 0:
            pct_str = f"{null_pct:.0%}" if null_pct >= 0.01 else "<1%"
            report["warnings"].append(f"'{col}' has {null_count} missing values ({pct_str})")

    # 6. Outlier flags (IQR method) for numeric measure-looking columns — report only
    for col in df.select_dtypes(include=[np.number]).columns:
        q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        n_out = ((df[col] < lower) | (df[col] > upper)).sum()
        if n_out > 0:
            report["warnings"].append(f"'{col}' has {n_out} potential outliers (IQR method)")

    # 7. Add universal fallback metric
    if "Record Count" not in df.columns:
        df["Record Count"] = 1

    return df, report


def clean_all(datasets: dict) -> tuple[dict, list]:
    """Clean every dataset in the dict. Returns (cleaned_datasets, reports_list)."""
    cleaned = {}
    reports = []
    for name, df in datasets.items():
        cdf, rep = auto_clean(df, name)
        cleaned[name] = cdf
        reports.append(rep)
    return cleaned, reports
