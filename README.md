# Doc Reader

Extracts transactions from **Bank of America** (checking) and **Chase** (credit card) PDF
statements into CSV files. The bank is detected automatically.

## Use

- **App:** open Doc Reader, pick one or more statement PDFs. Each is saved next to the PDF
  as `<name>_extracted.csv`.
- **Command line:** `uv run python main.py statement1.pdf statement2.pdf`

Output columns: `section`, `date`, `description`, `amount` (Chase also has `details`, e.g.
foreign-currency and exchange-rate lines). Signs follow each statement: BofA withdrawals are
negative; Chase purchases are positive and payments/credits negative.

## Code

| File | Purpose |
|---|---|
| `main.py` | App entry point: file dialog (or CLI args), bank detection, CSV output |
| `bofa_parse.py` | `extract_bofa(path)` – Bank of America parser |
| `chase_parse.py` | `extract_chase(path)` – Chase parser |
| `pdf_lines.py` | Shared helper: page words grouped into lines with x-positions |
| `experiments.py` | Earlier pypdf-table-extraction attempt, not used by the app |

## Dependencies

- App: `pandas`, `pymupdf` (pinned below 2.0: PyMuPDF 2.x has no Intel-Mac build).
- `experiments` group: tabula, pypdf-table-extraction, OCR libraries, etc. Installed by default
  locally; left out of the app build.
- `build` group: PyInstaller.

## Building the macOS (Intel) app

GitHub Actions workflow: `.github/workflows/build-macos-intel.yml`.

- **Manual run:** Actions tab → *Build macOS app (Intel)* → *Run workflow*. Download
  `DocReader-macos-intel` from the run's artifacts.
- **Release:** push a tag, e.g. `git tag v0.1.0 && git push origin v0.1.0`. The zip is
  attached to a GitHub release.

Build locally on a Mac:

```sh
uv sync --no-default-groups --group build
uv run --no-sync pyinstaller --noconfirm --clean DocReader.spec   # -> dist/DocReader.app
```

The app supports **macOS 11 (Big Sur) and later** on Intel Macs. The workflow installs
Python from python.org and picks wheels for macOS 11 (`MACOSX_DEPLOYMENT_TARGET`), and
`scripts/check_macos_min.py` fails the build if any binary in the app needs a newer macOS.
To change the oldest supported version, update `MACOSX_DEPLOYMENT_TARGET` in the workflow
and `LSMinimumSystemVersion` in `DocReader.spec` together.

If the app shows an error or doesn't open, details are in `~/Library/Logs/DocReader.log`.
Running `DocReader.app/Contents/MacOS/DocReader` from Terminal also prints errors.

### Opening the app the first time

The app isn't signed with an Apple Developer ID, so macOS blocks it on first launch. Either:

- run `xattr -dr com.apple.quarantine /path/to/DocReader.app` once, or
- try to open it, then go to **System Settings → Privacy & Security** and click **Open Anyway**.
