"""
relationship_engine.py
Auto-detect relationships between datasets — like Power BI's Model view,
but automatic. Detects fact tables vs lookup/dimension tables, finds join
keys by column-name overlap + value-overlap, ranks candidates.
"""
import pandas as pd


def classify_tables(datasets: dict) -> dict:
    """
    Heuristic: small tables (few rows, few cols, one column near-unique
    with short id-like values) = lookup/dimension tables.
    Large tables with many columns and numeric measures = fact tables.
    Returns {name: "fact" | "lookup"}
    """
    roles = {}
    row_counts = {n: len(df) for n, df in datasets.items()}
    max_rows = max(row_counts.values()) if row_counts else 1

    for name, df in datasets.items():
        n_rows, n_cols = df.shape
        is_small = n_rows < max_rows * 0.1 or n_rows < 50
        has_numeric_measures = sum(
            pd.api.types.is_numeric_dtype(df[c]) for c in df.columns
        ) >= 3
        roles[name] = "lookup" if (is_small and not has_numeric_measures) else "fact"
        
    if "fact" not in roles.values() and roles:
        largest = max(row_counts.keys(), key=lambda k: row_counts[k])
        roles[largest] = "fact"
        
    return roles


def find_relationships(datasets: dict) -> list:
    """
    Find candidate join keys between every pair of tables.
    Match strategy:
      1. Exact column name match (e.g. "Category Code" in both)
      2. Column name match after stripping " Code"/" ID" suffix
         (e.g. fact has "Category Code", lookup has "Category" as PK-ish col)
      3. Value overlap check — candidate key's values in fact table must be
         mostly present in lookup table's corresponding column.
    Returns list of dicts: {left, right, left_col, right_col, confidence}
    """
    names = list(datasets.keys())
    relationships = []

    for i, left in enumerate(names):
        for right in names:
            if left == right:
                continue
            ldf, rdf = datasets[left], datasets[right]

            for lcol in ldf.columns:
                if not _is_key_like(lcol, ldf[lcol], len(ldf)):
                    continue

                # Strategy 1: exact name match in other table
                if lcol in rdf.columns:
                    overlap = _value_overlap(ldf[lcol], rdf[lcol])
                    if overlap > 0.5:
                        relationships.append({
                            "left": left, "right": right,
                            "left_col": lcol, "right_col": lcol,
                            "confidence": round(overlap, 2),
                        })
                    continue

                # Strategy 2: "<Base> Code"/"<Base> ID" in left -> "<Base>" or
                # first column in right (typical lookup table pattern)
                base = _strip_suffix(lcol)
                if base and base != lcol:
                    for rcol in rdf.columns:
                        if _strip_suffix(rcol) == base or rcol == base:
                            overlap = _value_overlap(ldf[lcol], rdf[rcol])
                            if overlap > 0.5:
                                relationships.append({
                                    "left": left, "right": right,
                                    "left_col": lcol, "right_col": rcol,
                                    "confidence": round(overlap, 2),
                                })
                                continue
                                
                # Strategy 3: Pure Value Overlap (Brute Force fallback)
                # If column names don't match at all, check overlap with every key-like column in right table
                for rcol in rdf.columns:
                    if _is_key_like(rcol, rdf[rcol], len(rdf)):
                        overlap = _value_overlap(ldf[lcol], rdf[rcol])
                        # Require a higher confidence threshold for pure data overlap without name match
                        if overlap > 0.6:
                            relationships.append({
                                "left": left, "right": right,
                                "left_col": lcol, "right_col": rcol,
                                "confidence": round(overlap - 0.1, 2), # Penalize slightly so name-matches win ties
                            })

    # de-dup, keep highest confidence per pair of tables (left, right)
    # We only want ONE relationship between any two tables to prevent explosive merges
    best = {}
    for r in relationships:
        # Use a frozenset so (A, B) and (B, A) are treated as the same pair
        key = frozenset([r["left"], r["right"]])
        if key not in best or r["confidence"] > best[key]["confidence"]:
            best[key] = r
    return sorted(best.values(), key=lambda r: -r["confidence"])


_MEASURE_HINTS = ("sales", "cost", "profit", "quantity", "price", "amount",
                   "discount", "revenue", "qty", "total", "age", "income")
_KEY_HINTS = ("id", "code", "key", "name", "category", "region", "country",
              "state", "city", "segment", "department", "product",
              "sub-category", "date")


def _is_key_like(col: str, series: pd.Series, n_rows: int) -> bool:
    """A column is a join-key candidate if it's categorical/id-like,
    not a numeric measure (sales, cost, quantity, etc.)."""
    lc = col.lower()
    if any(h in lc for h in _MEASURE_HINTS):
        return False
    if any(h in lc for h in _KEY_HINTS):
        return True
    if pd.api.types.is_numeric_dtype(series):
        nunique = series.nunique(dropna=True)
        return nunique <= n_rows * 0.3 or nunique > n_rows * 0.9
    nunique = series.nunique(dropna=True)
    return nunique <= max(50, n_rows * 0.5)


def _strip_suffix(col: str) -> str:
    for suffix in (" Code", " ID", " Id", "_code", "_id"):
        if col.endswith(suffix):
            return col[: -len(suffix)]
    return col


def _value_overlap(left_series: pd.Series, right_series: pd.Series) -> float:
    """Fraction of left's unique values found in right's unique values."""
    try:
        lset = set(left_series.dropna().unique())
        rset = set(right_series.dropna().unique())
        if not lset:
            return 0.0
        return len(lset & rset) / len(lset)
    except TypeError:
        return 0.0
