import re
import sys

import pandas as pd
import pymupdf

from pdf_lines import page_lines

DATE = re.compile(r"^\d{2}/\d{2}/\d{2}$")
AMOUNT = re.compile(r"^-?\$?[\d,]+\.\d{2}$")
SECTIONS = ("Deposits and other additions", "Withdrawals and other subtractions")

# x-positions (points) splitting the date / description / amount columns
DATE_MAX_X = 80
AMOUNT_MIN_X = 450


def extract_bofa(path: str) -> pd.DataFrame:
    rows = []
    section = None  # carries over when a section continues onto the next page
    for page in pymupdf.open(path):
        for _y, words in page_lines(page):
            text = " ".join(t for _, t in words)
            heading = next((s for s in SECTIONS if text.startswith(s)), None)  # also "... - continued"
            if heading:
                section = heading
                continue
            if text.startswith("Total "):
                section = None  # end of the section's table
                continue
            if section is None:
                continue

            first_x, first = words[0]
            last_x, last = words[-1]
            if first_x < DATE_MAX_X and DATE.match(first) and last_x > AMOUNT_MIN_X and AMOUNT.match(last):
                rows.append({"section": section, "date": first,
                             "description": " ".join(t for _, t in words[1:-1]),
                             "amount": float(last.replace(",", "").replace("$", ""))})
            elif rows and first_x > DATE_MAX_X and last_x < AMOUNT_MIN_X:
                rows[-1]["description"] += " " + text  # wrapped continuation line

    df = pd.DataFrame(rows, columns=["section", "date", "description", "amount"])
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%y")
    return df


if __name__ == "__main__":
    df = extract_bofa(sys.argv[1])
    pd.set_option("display.width", 200, "display.max_colwidth", 80)
    print(df)
    print(df.groupby("section")["amount"].sum())
