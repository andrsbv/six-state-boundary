"""Replay a complete conditional report, optionally against external observations."""
import json
from math import isclose, isfinite

from .crossbasis import crosscheck, _validate

MAX_CHARS = 65536


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON field")
        out[key] = value
    return out


def _invalid(_):
    raise ValueError("nonfinite JSON number")


def _compare(expected, actual, path="report"):
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.keys() != actual.keys():
            raise ValueError(f"fields differ at {path}")
        for key, value in expected.items():
            _compare(value, actual[key], f"{path}.{key}")
        return
    if (isinstance(expected, (tuple, list)) and isinstance(actual, list)
            and len(expected) == len(actual)):
        for i, (v, w) in enumerate(zip(expected, actual)):
            _compare(v, w, f"{path}[{i}]")
        return
    if type(expected) is float and type(actual) in (int, float):
        # Accept only rounding differences in derived floating results.
        if (abs(actual) < 1e100 and isfinite(actual)
                and isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-12)):
            return
    elif type(expected) is type(actual) and expected == actual:
        return
    raise ValueError(f"mismatch at {path}")


def verify_crosscheck(stream, *, table=None, frame=None, family=None, k=None):
    """Check internal consistency. Supply trusted counts and choices separately."""
    data = stream.read(MAX_CHARS+1)
    if len(data) > MAX_CHARS:
        raise ValueError("report exceeds 65536 characters")
    try:
        record = json.loads(data, object_pairs_hook=_unique, parse_constant=_invalid)
    except RecursionError as error:
        raise ValueError("invalid JSON nesting") from error
    if not isinstance(record, dict) or not isinstance(record.get("settings"), dict):
        raise ValueError("expected a crosscheck JSON object with settings")
    counts = {}
    for setting, row in record["settings"].items():
        if not isinstance(row, dict) or not isinstance(row.get("counts"), list):
            raise ValueError("expected four counts per setting")
        counts[setting] = tuple(row["counts"])
    _validate(counts)
    if table is not None:
        _validate(table)
        if {s: tuple(v) for s, v in table.items()} != counts:
            raise ValueError("counts or settings differ from the external CSV")
    for key, choice in (("frame", frame), ("family", family), ("k", k)):
        if choice is not None and record.get(key) != choice:
            raise ValueError(f"unexpected {key}")
    if not isinstance(record.get("frame"), str):
        raise ValueError("expected a reference frame")
    expected = crosscheck(counts, frame=record["frame"], family=record.get("family"),
                          k=record.get("k"))
    if record.get("schema") == "sixstate.crossbasis.v1" and record.get("version") == "0.5.0":
        expected.update(schema="sixstate.crossbasis.v1", version="0.5.0")
        expected.pop("sensitivity")
    elif record.get("version") == "0.6.0":
        # Require legacy reports to agree with the corrected integer windows.
        expected["version"] = "0.6.0"
    _compare(expected, record)
    return {"consistent": True, "external_counts_checked": table is not None,
            "frame": expected["frame"], "family": expected["family"], "k": expected["k"],
            "decision": expected["decision"], "settings_checked": len(counts)}
