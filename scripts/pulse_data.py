"""Pack checked CSV rows, matched pairs and the fair threshold bound for file://."""
import json

from parity_data import ROOT, load, units
from experiments import pulse

DEST = ROOT / "docs" / "pulse-data.js"


def bundle():
    rows = load(pulse.OUTPUT, ("rotation_mdeg", "phase_udeg"))
    xy, cap = map(units, pulse.references())

    def pack(row):
        fair, lo, hi = (units(row[k]) for k in ("fair_lo", "balanced_lo", "policy_hi"))
        status = "beats_separable" if lo > cap else "xy_better" if hi < xy else "unresolved"
        if (not 0 < fair <= lo <= hi or status != row["comparison"]
                or (xy, cap) != (units(row["xy_lo"]), units(row["separable_hi"]))):
            raise ValueError("Inconsistent pulse bounds or comparator")
        return dict(fair=fair, lo=lo, hi=hi, ppm=int(row["pulse_ppm"]),
                    cut=int(row["first_b"]), fairCut=int(row["fair_first_b"]))

    grid = [[pack(rows.pop((d, g))) for d in pulse.ROTATIONS] for g in pulse.PHASES]
    if rows:
        raise ValueError("Unmapped pulse rows")
    matches = []
    for g in range(0, 3001, 500):
        item = pulse.matched(g)
        matches.append(dict(phase=g, rotation=pack(item["rotation"]),
                            tilt=pack(item["phase"]), error=list(map(units, item["infidelity"]))))
    data = dict(xy=xy, cap=cap, rotations=pulse.ROTATIONS, phases=pulse.PHASES,
                fairHi=units(pulse.up(pulse.fair_threshold_upper())), matches=matches)
    def compact(obj):
        return json.dumps(obj, separators=(",", ":"))

    lines = ",\n".join("  "+compact(r) for r in grid)
    return ("// Built by scripts/assets.py. Probabilities in units of 1e-12.\n"
            "const PULSE = "+compact(data)[:-1]+',\"grid\":[\n'+lines+'\n]};\n')
