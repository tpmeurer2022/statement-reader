import re
import sys

import pandas as pd
import pymupdf

from pdf_lines import page_lines

DATE = re.compile(r"^\d{2}/\d{2}$")
AMOUNT = re.compile(r"^-?[\d,]+\.\d{2}$")
PERIOD = re.compile(r"(\d{2}/\d{2}/\d{2})\s*-\s*(\d{2}/\d{2}/\d{2})")
SECTIONS = {"PAYMENTS AND OTHER CREDITS", "PURCHASE", "PURCHASES", "CASH ADVANCES",
            "BALANCE TRANSFERS", "FEES CHARGED", "INTEREST CHARGED"}
END_MARKERS = ("Totals Year-to-Date", "INTEREST CHARGES")
HEADER_WORDS = {"Date of", "Transaction", "Merchant Name or Transaction Description", "$ Amount"}

# x-positions (points) splitting the date / description / amount columns
DATE_MAX_X = 80
AMOUNT_MIN_X = 400
FOOTER_Y = 975  # page number / barcode line


def _statement_period(doc):
    for page in doc:
        m = PERIOD.search(page.get_text())
        if m:
            return [pd.to_datetime(d, format="%m/%d/%y") for d in m.groups()]
    raise ValueError("Could not find the Opening/Closing Date on the statement")


def _with_year(mmdd: str, closing: pd.Timestamp) -> pd.Timestamp:
    month, day = map(int, mmdd.split("/"))
    # a December transaction on a statement that closes in January belongs to the prior year
    year = closing.year - 1 if month > closing.month else closing.year
    return pd.Timestamp(year=year, month=month, day=day)


def extract_chase(path: str) -> pd.DataFrame:
    doc = pymupdf.open(path)
    _opening, closing = _statement_period(doc)

    rows, section, in_activity = [], None, False
    for page in doc:
        for y, words in page_lines(page):
            text = " ".join(t for _, t in words)
            if "ACCOUNT ACTIVITY" in text:
                in_activity = True
                continue
            if not in_activity:
                continue
            if any(m in text for m in END_MARKERS):
                in_activity = False
                break
            if y >= FOOTER_Y or text in HEADER_WORDS:
                continue
            if text in SECTIONS:
                section = text.title()
                continue

            first_x, first = words[0]
            last_x, last = words[-1]
            if first_x < DATE_MAX_X and DATE.match(first) and last_x > AMOUNT_MIN_X and AMOUNT.match(last):
                rows.append({
                    "section": section,
                    "date": _with_year(first, closing),
                    "description": " ".join(t for _, t in words[1:-1]),
                    "amount": float(last.replace(",", "")),
                    "details": "",
                })
            elif rows and last_x < AMOUNT_MIN_X:
                # foreign currency / exchange rate / extra info line under the previous transaction
                rows[-1]["details"] = (rows[-1]["details"] + " " + text).strip()

    return pd.DataFrame(rows, columns=["section", "date", "description", "amount", "details"])


if __name__ == "__main__":
    df = extract_chase(sys.argv[1])
    pd.set_option("display.width", 200, "display.max_colwidth", 60, "display.max_rows", 20)
    print(df)
    print(df.groupby("section")["amount"].sum().round(2))
