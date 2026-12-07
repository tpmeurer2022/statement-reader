# PyInstaller spec for Doc Reader.
# Build:  uv run --no-default-groups --group build pyinstaller --noconfirm --clean DocReader.spec
# On macOS this produces dist/DocReader.app; elsewhere dist/DocReader/ (useful as a smoke test).
import sys
import tomllib

version = tomllib.load(open("pyproject.toml", "rb"))["project"]["version"]

# Experiment-only libraries: never bundle them, even if they are installed locally.
EXCLUDES = ["matplotlib", "cv2", "tabula", "pypdf_table_extraction", "camelot",
            "pypdfium2", "tesserocr", "jpype", "experiments"]

a = Analysis(
    ["main.py"],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DocReader",
    console=False,          # GUI app: no terminal window
    argv_emulation=False,
    target_arch="x86_64" if sys.platform == "darwin" else None,  # Intel Mac build
)

coll = COLLECT(exe, a.binaries, a.datas, name="DocReader")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="DocReader.app",
        bundle_identifier="local.docreader",
        version=version,
        info_plist={
            "CFBundleDisplayName": "Doc Reader",
            "CFBundleShortVersionString": version,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",  # keep in sync with MACOSX_DEPLOYMENT_TARGET in the workflow
        },
    )
