"""Earlier extraction experiments, kept for reference. Not used by the app.

Needs the `experiments` dependency group (installed by default with `uv sync`).
"""
import pandas as pd
import pypdf_table_extraction


def extract_chase(file):
    # Use flavor="lattice" (default) for bordered tables, or flavor="stream" for borderless
    tables = pypdf_table_extraction.read_pdf(file, pages="all", flavor="stream")
    charge_dfs = []

    # Access the first table as a pandas DataFrame
    for t, table in enumerate(tables):
        df = table.df
        if len(df.columns) == 3:
            print(df)
            df["include"] = [is_float(x) for x in df[2]]
            charge_dfs.append(df[df["include"]])
    if len(charge_dfs) > 1:
        charge_df = pd.concat(charge_dfs, ignore_index=True)
    else:
        charge_df = charge_dfs

    return charge_df


def is_float(value: str) -> bool:
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False
