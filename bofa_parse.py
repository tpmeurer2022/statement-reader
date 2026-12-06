import re
import sys

import pandas as pd
import pymupdf

DATE = re.compile(r"^\d{2}/\d{2}/\d{2}$")
AMOUNT = re.compile(r"^-?\$?[\d,]+\.\d{2}$")
SECTIONS = ("Deposits and other additions", "Withdrawals and other subtractions")


def extract_bofa(path: str) -> pd.DataFrame:
    rows = []
    section = None  # carries over when a section continues onto the next page
    for page in pymupdf.open(path):
        # y-position of each section heading on this page
        headings = [(r.y0, s) for s in SECTIONS for r in page.search_for(s)]
        for table in page.find_tables(strategy="lines"):
            above = [h for h in headings if h[0] <= table.bbox[1] + 20]
            if above:
                section = max(above)[1]  # closest heading above the table
            if section is None:
                continue
            for cells in table.extract():
                cells = [(c or "").strip() for c in cells]
                date, amount = cells[0], cells[-1]
                desc = " ".join(c for c in cells[1:-1] if c)
                if DATE.match(date) and AMOUNT.match(amount):
                    rows.append({"section": section, "date": date, "description": desc,
                                 "amount": float(amount.replace(",", "").replace("$", ""))})
                elif desc and rows and not date and not amount:
                    rows[-1]["description"] += " " + desc  # wrapped continuation line
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%y")
    df["description"] = df["description"].str.replace(r"\s+", " ", regex=True)
    return df


if __name__ == "__main__":
    df = extract_bofa(sys.argv[1])
    pd.set_option("display.width", 200, "display.max_colwidth", 80)
    print(df)
    print(df.groupby("section")["amount"].sum())
