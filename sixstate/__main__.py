"""Command line interface. Probabilities are fractions, never percentages."""
import argparse
import csv
import json
import sys

from . import __version__, assess, channel, envelope, replay, projected, sensitivity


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
        elif a.file == "-":
            result = replay(sys.stdin, method=a.method)
        else:
            with open(a.file, encoding="utf-8-sig", newline="") as stream:
                result = replay(stream, method=a.method)
    except (ValueError, csv.Error, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
