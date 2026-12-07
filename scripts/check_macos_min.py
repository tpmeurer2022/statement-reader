"""Fail if any binary inside a macOS app bundle requires a newer macOS than the target.

Usage: python scripts/check_macos_min.py dist/DocReader.app 11.0

A binary built for a newer macOS (e.g. a wheel tagged macosx_14_0) crashes or fails to
import on older systems, and a windowed app then just "does nothing" when opened.
Uses `otool -l` (Xcode command line tools) to read each Mach-O file's minimum OS version.
"""
import re
import subprocess
import sys
from pathlib import Path

MACHO_MAGICS = {
    bytes.fromhex(m) for m in
    ("feedface", "cefaedfe", "feedfacf", "cffaedfe", "cafebabe", "bebafeca")
}
# LC_BUILD_VERSION -> "minos 11.0"; older LC_VERSION_MIN_MACOSX -> "version 10.9"
MINOS = re.compile(r"cmd LC_BUILD_VERSION.*?\n\s*platform \d+\n\s*minos (\d+(?:\.\d+)*)", re.S)
VERMIN = re.compile(r"cmd LC_VERSION_MIN_MACOSX.*?\n\s*version (\d+(?:\.\d+)*)", re.S)


def as_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def min_os(path: Path) -> str | None:
    out = subprocess.run(["otool", "-l", str(path)], capture_output=True, text=True).stdout
    found = MINOS.findall(out) + VERMIN.findall(out)
    return max(found, key=as_tuple) if found else None


def main() -> int:
    bundle, target = Path(sys.argv[1]), sys.argv[2]
    checked, too_new = 0, []
    for f in sorted(p for p in bundle.rglob("*") if p.is_file() and not p.is_symlink()):
        with f.open("rb") as fh:
            if fh.read(4) not in MACHO_MAGICS:
                continue
        checked += 1
        v = min_os(f)
        if v and as_tuple(v) > as_tuple(target):
            too_new.append((v, f.relative_to(bundle)))
    print(f"Checked {checked} Mach-O files against macOS {target}")
    for v, f in too_new:
        print(f"  needs macOS {v}: {f}")
    return 1 if too_new else 0


if __name__ == "__main__":
    sys.exit(main())
