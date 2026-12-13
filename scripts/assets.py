"""Attach content hashes to static asset URLs without a build dependency."""
import argparse
import hashlib
from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[1] / "docs"


def refresh(filename, assets, check):
    page = DOCS / filename
    original = source = page.read_text(encoding="utf-8")
    for name in assets:
        digest = hashlib.sha256((DOCS / name).read_bytes()).hexdigest()[:12]
        pattern = r'((?:src|href)="' + re.escape(name) + r')(?:\?v=[a-f0-9]+)?"'
        source, hits = re.subn(pattern, r'\1?v=' + digest + '"', source)
        if hits != 1:
            raise SystemExit(f"Expected one reference to {name}, found {hits}")
    if check and source != original:
        raise SystemExit("Refresh the asset versions with python scripts/assets.py")
    if not check:
        page.write_text(source, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    refresh("index.html", ("model.js", "app.js", "style.css"), check)
    refresh("coincidences.html", ("optics.js", "audit.js", "optics.css"), check)


if __name__ == "__main__":
    main()
