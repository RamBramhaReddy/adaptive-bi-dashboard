"""
model_builder.py
Take datasets + detected relationships -> merge lookup tables into fact
table(s), producing one analysis-ready DataFrame per fact table.
"""
import pandas as pd
from relationship_engine import classify_tables, find_relationships


def build_model(datasets: dict, min_confidence: float = 0.8, explicit_relationships: list = None) -> tuple:
    """
    Returns (merged_fact_dict, column_sources_dict)
    merged_fact_dict: {fact_table_name: merged_DataFrame}
    column_sources_dict: {fact_table_name: {column_name: source_table_name}}
    """
    roles = classify_tables(datasets)
    if explicit_relationships is not None:
        rels = explicit_relationships
    else:
        rels = find_relationships(datasets)
        
    # Allow any table to be analyzed as the base table, 
    # instead of strictly filtering by 'fact' role.
    fact_names = list(datasets.keys())

    merged = {}
    column_sources = {}
    for fact_name in fact_names:
        df = datasets[fact_name].copy()
        original_row_count = len(df)
        
        # Keep track of column source tables
        fact_sources = {col: fact_name for col in df.columns}
        
        # Keep track of which tables we've joined, and what suffix was applied
        # mapping: original_table_name -> suffix_used_in_df
        joined_tables = {fact_name: ""} 
        
        # Iteratively join tables until no more can be joined (snowflake flattening)
        while True:
            added_this_iteration = 0
            for rel in rels:
                if rel["confidence"] < min_confidence:
                    continue
                
                left_tbl = rel["left"]
                right_tbl = rel["right"]
                
                # If we have the left side, but haven't joined the right side yet
                if left_tbl in joined_tables and right_tbl not in joined_tables:
                    # For explicit SQL relationships, we can join even if right_tbl is a 'fact'
                    if explicit_relationships is None and roles.get(right_tbl) != "lookup":
                        continue
                        
                    lookup_df = datasets[right_tbl]
                    
                    # Determine the actual column name in our current flattened df
                    suffix = joined_tables[left_tbl]
                    actual_left_col = rel["left_col"] + suffix
                    
                    # Fallback if suffix renaming made it exactly match another col and lose suffix? 
                    # Usually pandas suffixing only happens on collisions.
                    if actual_left_col not in df.columns:
                        if rel["left_col"] in df.columns:
                            actual_left_col = rel["left_col"]
                        else:
                            continue # Column got dropped or completely renamed, skip join
                    
                    # Suffix for the new table
                    new_suffix = f"_{right_tbl}"
                    
                    # Only bring in columns we don't already have, except the join key
                    merge_cols = [rel["right_col"]] + [
                        c for c in lookup_df.columns if c != rel["right_col"]
                    ]
                    
                    try:
                        pre_merge_cols = set(df.columns)
                        df = df.merge(
                            lookup_df[merge_cols],
                            left_on=actual_left_col,
                            right_on=rel["right_col"],
                            how="left",
                            suffixes=("", new_suffix),
                        )
                        # Any column in df that was not in pre_merge_cols is a new column from lookup_df
                        for col in df.columns:
                            if col not in pre_merge_cols:
                                fact_sources[col] = right_tbl
                                
                        joined_tables[right_tbl] = new_suffix
                        added_this_iteration += 1
                    except Exception as e:
                        print(f"Failed to join {right_tbl} onto {fact_name}: {e}")

            if added_this_iteration == 0:
                break # No more tables can be joined

        # Sanity check: if row count blew up, join was bad (many-to-many Cartesian explosion)
        if len(df) > original_row_count * 1.5:
            print(f"[WARNING] Merged table '{fact_name}' has {len(df)} rows, "
                  f"which is significantly larger than original {original_row_count} rows. "
                  f"Possible bad join/missing unique keys.")

        merged[fact_name] = df
        column_sources[fact_name] = fact_sources

    return merged, column_sources


def describe_model(datasets: dict, explicit_relationships: list = None) -> dict:
    """Human-readable summary for UI: roles + detected relationships."""
    roles = classify_tables(datasets)
    if explicit_relationships is not None:
        rels = explicit_relationships
    else:
        rels = find_relationships(datasets)
    return {"roles": roles, "relationships": rels}

