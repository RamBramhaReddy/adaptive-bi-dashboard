"""
model_builder.py
Take datasets + detected relationships -> merge lookup tables into fact
table(s), producing one analysis-ready DataFrame per fact table.
"""
import pandas as pd
from relationship_engine import classify_tables, find_relationships


def build_model(datasets: dict, min_confidence: float = 0.8) -> dict:
    """
    Returns {fact_table_name: merged_DataFrame}
    Only merges relationships with confidence >= min_confidence to avoid
    false-positive joins.
    """
    roles = classify_tables(datasets)
    rels = find_relationships(datasets)
    fact_names = [n for n, r in roles.items() if r == "fact"]

    merged = {}
    for fact_name in fact_names:
        df = datasets[fact_name].copy()
        applied = set()
        for rel in rels:
            if rel["left"] != fact_name or rel["confidence"] < min_confidence:
                continue
            if roles.get(rel["right"]) != "lookup":
                continue
            if rel["left_col"] in applied:
                continue

            lookup_df = datasets[rel["right"]]
            # avoid column collisions: suffix lookup's other cols if needed
            merge_cols = [rel["right_col"]] + [
                c for c in lookup_df.columns if c != rel["right_col"]
            ]
            df = df.merge(
                lookup_df[merge_cols],
                left_on=rel["left_col"],
                right_on=rel["right_col"],
                how="left",
                suffixes=("", f"_{rel['right']}"),
            )
            applied.add(rel["left_col"])

        merged[fact_name] = df

    return merged


def describe_model(datasets: dict) -> dict:
    """Human-readable summary for UI: roles + detected relationships."""
    roles = classify_tables(datasets)
    rels = find_relationships(datasets)
    return {"roles": roles, "relationships": rels}
