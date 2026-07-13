"""
data_loader.py
Load any number of CSV/XLSX files into a dict {name: DataFrame}.
Works for arbitrary datasets — no hardcoded schema.
"""
import os
import pandas as pd


def load_datasets(folder_or_files) -> dict:
    """
    folder_or_files: either a folder path (loads all .csv/.xlsx/.xls in it)
                      or a list of file paths.
    Returns: {dataset_name: DataFrame}
    """
    if isinstance(folder_or_files, str) and os.path.isdir(folder_or_files):
        paths = [
            os.path.join(folder_or_files, f)
            for f in os.listdir(folder_or_files)
            if f.lower().endswith((".csv", ".xlsx", ".xls"))
        ]
    else:
        paths = folder_or_files

    datasets = {}
    for path in paths:
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            if path.lower().endswith(".csv"):
                df = pd.read_csv(path)
            else:
                df = pd.read_excel(path)
            df.columns = [str(c).strip() for c in df.columns]
            datasets[name] = df
        except Exception as e:  # noqa: BLE001
            print(f"[skip] {name}: {e}")
    return datasets
