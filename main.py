import pypdf_table_extraction
import pandas as pd
import matplotlib.pyplot as plt
from bofa_parse import extract_bofa
import tkinter as tk
from tkinter import filedialog
from pathlib import Path

def main():
    # Hide the empty main Tkinter window
    root = tk.Tk()
    root.withdraw()

    # Open the file selection dialog
    file_path = filedialog.askopenfilename(
        title="Select a file",
        initialdir=".",
        filetypes=(("pdf", "*.pdf"), ("All files", "*.*"))
    )
    if file_path:
        df = extract_bofa(file_path)
        filename = Path(file_path).stem
        outname = filename + "_extracted.csv"
        df.to_csv(outname)
    else:
        print("No file selected")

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

if __name__ == "__main__":
    main()
