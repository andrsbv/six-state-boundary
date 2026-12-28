"""Attach content hashes to static asset URLs without a build dependency."""
import argparse
import hashlib
from pathlib import Path
import re

import basis_data
import detector_data
import parity_data
import pulse_data
import residual_data

DOCS = Path(__file__).resolve().parents[1] / "docs"


def refresh(filename, assets, check):
    page = DOCS / filename
    original = source = page.read_text(encoding="utf-8")
    common = () if filename == "index.html" else ("instruments.css", "instruments.js")
    for name in (*assets, "type.css", *common):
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
    for data in (basis_data, parity_data, pulse_data, detector_data, residual_data):
        expected = data.bundle()
        if check and data.DEST.read_text(encoding="ascii") != expected:
            raise SystemExit(f"Refresh {data.DEST.name} with python scripts/assets.py")
        if not check:
            data.DEST.write_text(expected, encoding="ascii")
    refresh("weights.html", ("basis.css", "weights.css", "residual-data.js", "weights.js"), check)
    refresh("pooling.html", ("basis.css", "pooling.css", "residual-data.js", "pooling.js"), check)
    refresh("residuals.html", ("basis.css", "residuals.css", "residual-data.js", "residuals.js"), check)
    refresh("detectors.html", ("basis.css", "detectors.css", "detector-data.js", "detectors.js"), check)
    refresh("pulse.html", ("basis.css", "pulse.css", "pulse-data.js", "pulse.js"), check)
    refresh("axis.html", ("basis.css", "axis.css", "parity-data.js", "axis-test.js", "axis.js"), check)
    refresh("parity.html", ("basis.css", "parity.css", "parity-data.js", "parity.js"), check)
    refresh("crossbasis.html", ("basis.css", "marginals.css", "basis-data.js", "conditional.js", "resolution.js", "basis.js"), check)
    refresh("index.html", ("model.js", "bench-model.js", "bench.js", "bench.css"), check)
    refresh("atlas.html", ("model.js", "app.js", "style.css"), check)
    refresh("coincidences.html", ("optics.js", "audit.js", "optics.css"), check)


if __name__ == "__main__":
    main()
