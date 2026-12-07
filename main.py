"""Doc Reader: extract transactions from Bank of America / Chase PDF statements to CSV.

Double-click the app (or run with no arguments) to pick PDFs in a file dialog.
Pass PDF paths as arguments to run without the GUI:  DocReader statement.pdf [...]
The CSV is written next to each PDF as <name>_extracted.csv.
"""
import datetime
import sys
import tempfile
import traceback
from pathlib import Path

# The PDF/pandas libraries are imported lazily (in _parsers / detect_bank), so that if one
# of them fails to load, the error is logged and shown instead of the app silently quitting.

LOG_FILE = (Path.home() / "Library" / "Logs" if sys.platform == "darwin"
            else Path(tempfile.gettempdir())) / "DocReader.log"


class UnrecognizedStatement(ValueError):
    pass


def _parsers():
    from bofa_parse import extract_bofa
    from chase_parse import extract_chase
    return {"Bank of America": extract_bofa, "Chase": extract_chase}


def log_error(context: str) -> str:
    """Append the current exception to the log file; return a short message for the user."""
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a") as f:
            f.write(f"\n--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S} {context}\n")
            f.write(traceback.format_exc())
    except OSError:
        pass
    return f"{context}: {sys.exc_info()[1]}\n\nDetails were written to {LOG_FILE}"


def detect_bank(path: Path) -> str:
    import pymupdf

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
    df = _parsers()[bank](str(path))
    out = path.with_name(path.stem + "_extracted.csv")
    df.to_csv(out, index=False)
    return f"{path.name} ({bank}): {len(df)} transactions -> {out.name}"


def convert_all(paths: list[Path]) -> tuple[list[str], list[str]]:
    done, failed = [], []
    for p in paths:
        try:
            done.append(convert(p))
        except UnrecognizedStatement as e:
            failed.append(str(e))
        except Exception as e:  # report every file, don't stop at the first bad one
            log_error(f"Failed on {p}")
            failed.append(f"{p.name}: {e} (details in {LOG_FILE})")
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


def show_fatal(message: str) -> None:
    """Best-effort error dialog for a windowed app that has no console."""
    print(message, file=sys.stderr)
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Doc Reader", message)
        root.destroy()
    except Exception:
        pass  # Tk itself is broken: the log file is all we have


def main() -> int:
    # macOS may pass a "-psn_..." process serial number argument to GUI apps; ignore it
    args = [a for a in sys.argv[1:] if not a.startswith("-psn_")]
    try:
        _parsers()  # load pandas / PyMuPDF up front so a broken install is reported clearly
        return run_cli(args) if args else run_gui()
    except Exception:
        show_fatal(log_error("Doc Reader failed"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
