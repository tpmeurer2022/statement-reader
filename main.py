"""Doc Reader: extract transactions from Bank of America / Chase PDF statements to CSV.

Double-click the app (or run with no arguments) to pick PDFs in a file dialog.
Pass PDF paths as arguments to run without the GUI:  DocReader statement.pdf [...]
The CSV is written next to each PDF as <name>_extracted.csv.
"""
import sys
from pathlib import Path

import pymupdf

from bofa_parse import extract_bofa
from chase_parse import extract_chase

PARSERS = {"Bank of America": extract_bofa, "Chase": extract_chase}


class UnrecognizedStatement(ValueError):
    pass


def detect_bank(path: Path) -> str:
    with pymupdf.open(path) as doc:
        first_page = doc[0].get_text() if doc.page_count else ""
    if "Bank of America, N.A." in first_page:
        return "Bank of America"
    if "Chase Card Services" in first_page:
        return "Chase"
    raise UnrecognizedStatement(f"{path.name}: not a recognized Bank of America or Chase statement")


def convert(path: Path) -> str:
    """Extract one statement to CSV next to it; return a one-line summary."""
    bank = detect_bank(path)
    df = PARSERS[bank](str(path))
    out = path.with_name(path.stem + "_extracted.csv")
    df.to_csv(out, index=False)
    return f"{path.name} ({bank}): {len(df)} transactions -> {out.name}"


def convert_all(paths: list[Path]) -> tuple[list[str], list[str]]:
    done, failed = [], []
    for p in paths:
        try:
            done.append(convert(p))
        except Exception as e:  # report every file, don't stop at the first bad one
            failed.append(f"{p.name}: {e}" if not isinstance(e, UnrecognizedStatement) else str(e))
    return done, failed


def run_cli(args: list[str]) -> int:
    done, failed = convert_all([Path(a) for a in args])
    for line in done:
        print(line)
    for line in failed:
        print("ERROR:", line, file=sys.stderr)
    return 1 if failed else 0


def run_gui() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.withdraw()  # no main window, just the dialogs

    selected = filedialog.askopenfilenames(
        title="Select statement PDFs",
        filetypes=(("PDF files", "*.pdf"), ("All files", "*.*")),
    )
    if not selected:
        return 0

    done, failed = convert_all([Path(p) for p in selected])
    message = "\n".join(done + [""] + ["Failed:"] + failed if failed else done)
    if failed:
        messagebox.showerror("Doc Reader", message.strip())
    else:
        messagebox.showinfo("Doc Reader", message)
    root.destroy()
    return 1 if failed else 0


def main() -> int:
    # macOS may pass a "-psn_..." process serial number argument to GUI apps; ignore it
    args = [a for a in sys.argv[1:] if not a.startswith("-psn_")]
    return run_cli(args) if args else run_gui()


if __name__ == "__main__":
    sys.exit(main())
