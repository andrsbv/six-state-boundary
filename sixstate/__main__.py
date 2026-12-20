"""Command line interface. Probabilities are fractions, never percentages."""
import argparse
import csv
import json
import sys

from . import __version__, assess, channel, envelope, replay, projected, sensitivity, coincidences
from .crossbasis import crosscheck, read_settings
from .coincidences import PARITY, read_table
from .verification import verify_crosscheck
from .marginals import marginals


def main(argv=None):
    parser = argparse.ArgumentParser(prog="six-state", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="task", required=True)
    sub.add_parser("channel", help="known X Y Z probabilities").add_argument(
        "rates", nargs=3, type=float, metavar="q")
    sub.add_parser("sensitivity", help="nearest D=0 channels with free and fixed mean").add_argument(
        "rates", nargs=3, type=float, metavar="q")
    sub.add_parser("envelope", help="all physical channels at a fixed mean").add_argument(
        "mean", type=float)
    counts = sub.add_parser("counts", help="99% simultaneous intervals")
    for option in ("--totals", "--errors"):
        counts.add_argument(option, nargs=3, type=int, required=True, metavar=("X", "Y", "Z"))
    trace = sub.add_parser("replay", help="recompute decisions from cumulative CSV counts")
    for cmd in (counts, trace):
        cmd.add_argument("--method", choices=("mixture", "projected"), default="mixture",
                         help="choose before sampling; projected requires a fixed equal-count grid")
    trace.add_argument(
        "file", help="CSV filename or - for standard input")
    audit = sub.add_parser("coincidences", help="audit one matched Bell coincidence table")
    audit.add_argument("file", help="basis,n00,n01,n10,n11 CSV filename or - for stdin")
    audit.add_argument("--frame", choices=PARITY, required=True,
                       help="preselected Bell reference, e.g. phi-")
    audit.add_argument("--gamma", type=float, required=True,
                       help="largest allowed within-basis gain ratio [1, 100]")
    local = sub.add_parser("marginals", help="compare local shares across partner settings")
    local.add_argument("file", help="setting,n00,n01,n10,n11 CSV filename or - for stdin")
    cross = sub.add_parser("crosscheck", help="check matched inference against other basis pairs")
    cross.add_argument("file", help="setting,n00,n01,n10,n11 CSV filename or - for stdin")
    cross.add_argument("--frame", choices=PARITY, required=True, help="preselected Bell reference")
    cross.add_argument("--k", type=float, default=1.,
                       help="maximum response cross-product imbalance [1, 100], default 1")
    cross.add_argument("--family", type=int, choices=(9, 18), default=9,
                       help="reserve risk for one or two nine-setting tables")
    verify = sub.add_parser("verify-crosscheck", help="recompute a crosscheck JSON from its counts")
    verify.add_argument("file", help="JSON report or - for stdin")
    verify.add_argument("--input", help="also compare the settings against an independent CSV")
    verify.add_argument("--frame", choices=PARITY, help="require this reference frame")
    verify.add_argument("--family", type=int, choices=(9, 18), help="require this family size")
    verify.add_argument("--k", type=float, help="require this interaction bound")
    a = parser.parse_args(argv)
    try:
        if a.task == "channel":
            result = channel(a.rates)
        elif a.task == "sensitivity":
            result = sensitivity(a.rates)
        elif a.task == "envelope":
            result = envelope(a.mean)
        elif a.task == "counts":
            result = (projected if a.method == "projected" else assess)(a.totals, a.errors)
        else:
            def analyze(stream):
                if a.task == "verify-crosscheck":
                    table = None
                    if a.input:
                        with open(a.input, encoding="utf-8-sig", newline="") as csv_file:
                            table = read_settings(csv_file)
                    return verify_crosscheck(stream, table=table, frame=a.frame,
                                             k=a.k, family=a.family)
                if a.task == "marginals":
                    return marginals(read_settings(stream))
                if a.task == "crosscheck":
                    return crosscheck(read_settings(stream), frame=a.frame, k=a.k, family=a.family)
                if a.task == "coincidences":
                    return coincidences(read_table(stream), frame=a.frame, gamma=a.gamma)
                return replay(stream, method=a.method)

            if a.file == "-":
                result = analyze(sys.stdin)
            else:
                with open(a.file, encoding="utf-8-sig", newline="") as stream:
                    result = analyze(stream)
    except (ValueError, csv.Error, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
