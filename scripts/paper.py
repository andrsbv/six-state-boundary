"""Typeset the three-page note from the checked tables. Requires reportlab==4.4.9."""
import argparse
import csv
from io import BytesIO
from math import log
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/"docs/basis-checks.pdf"
GIT = "https://github.com/andrsbv/six-state-boundary"
LIVE = "https://andrsbv.github.io/six-state-boundary/crossbasis.html"
PLAN = GIT+"/blob/71f05102dbc7f568b9bdb644c7a68d81f5127058/docs/basis-plan.md"
SOURCES = ("waterloo", "toronto")
PAIRS = ("XY", "XZ", "YX", "YZ", "ZX", "ZY")
INK, BLUE, RUST, GREY, LINE, PALE = map(HexColor, (
    "#132f33", "#00636c", "#a33916", "#456163", "#b3c5c2", "#eaf2ef"))
W, H = A4
A, B = 48, W-48
SANS, BOLD, SERIF, IT, MONO = "Helvetica", "Helvetica-Bold", "Times-Roman", "Times-Italic", "Courier"


def rows(name):
    with (ROOT/"experiments/cross-basis"/(name+".csv")).open() as f:
        return list(csv.DictReader(f))


bands = {(r["source"], r["pair"], int(r["family"])): r for r in rows("settings")}
decisions = {(r["source"], float(r["k"]), int(r["family"])): r for r in rows("decisions")}
windows = {(r["source"], r["pair"]): r for r in rows("windows")
           if int(r["family"]) == 9 and float(r["k"]) == 1}


def txt(x, y, s, font=SANS, size=10, color=INK, align="left"):
    c.setFillColor(color)
    c.setFont(font, size)
    width = c.stringWidth(s, font, size)
    x -= {"left": 0, "center": width/2, "right": width}[align]
    assert x >= A-1 and x+width <= B+1, (x, s)
    c.drawString(x, H-y, s)


def rule(x, y, x2, y2=None, color=LINE, width=.55):
    c.setLineWidth(width)
    c.setStrokeColor(color)
    c.line(x, H-y, x2, H-(y if y2 is None else y2))


def rect(y, height):
    c.setFillColor(PALE)
    c.rect(A, H-y-height, B-A, height, fill=1, stroke=0)


def prose(y, end, s, *, x=A, w=B-A, font=SERIF, size=12, leading=16, color=INK):
    p = Paragraph(s, ParagraphStyle("p", fontName=font, fontSize=size, leading=leading,
                                    textColor=color, splitLongWords=0))
    _, h = p.wrap(w, end-y)
    assert h <= end-y, (y, end, h, s[:50])
    p.drawOn(c, x, H-y-h)


def link(x, y, s, url, size=9):
    txt(x, y, s, SANS, size, BLUE)
    w = c.stringWidth(s, SANS, size)
    rule(x, y+2, x+w, color=BLUE, width=.4)
    c.linkURL(url, (x, H-y-3, x+w, H-y+size), relative=0, thickness=0)


def header(i, section):
    c.bookmarkPage(str(i))
    c.addOutlineEntry(section, str(i))
    txt(A, 40, "SIX-STATE BOUNDARY     /     RESEARCH NOTE     01", BOLD, 9, BLUE)
    txt(B, 40, section.upper(), BOLD, 9, GREY, "right")
    rule(A, 52, B, color=INK, width=1)
    rule(A, 788, B)
    link(A, 806, "andrsbv / six-state-boundary", GIT+"/tree/bd1ac12c0e3103d62d385190e4969e6af7dc3fc4")
    txt((A+B)/2, 806, "Independent analysis  ·  Not peer reviewed", SANS, 8.6, GREY, "center")
    txt(B, 806, f"{i:02}   /   03", MONO, 9, INK, "right")


def interval(row):
    return f'{float(row["odds_low"]):.4f} – {float(row["odds_high"]):.4f}'


def dtext(d):
    return f'[{float(d["d_min"]):+.5f}, {float(d["d_max"]):+.5f}]'


def overview():
    header(1, "Findings")
    txt(A, 98, "What the other six settings reveal", SERIF, 32)
    txt(A, 122, "Andrés Bohórquez    /    13 December 2026    /    Software 0.5.0", SANS, 10.5, GREY)
    prose(149, 232, "Three matched measurements give a positive six-state margin for one published "
          "tomography table and a negative margin for another. A Bell-diagonal model also makes a "
          "prediction about the measurements in different bases. At K = 1 and the planned 1% error budget per "
          "source, <b>neither sign survives all available controls</b>. The evidence in Waterloo is "
          "sensitive to how many comparisons share that budget.", size=13, leading=16.5)
    rule(A, 248, B)
    txt(A, 270, "01    /    Conditional odds intervals for measurements in different bases", BOLD, 11)
    for j, source in enumerate(SOURCES):
        left = A+258*j
        right = left+240
        start, end = left+26, left+151

        def pos(v):
            return (start+end)/2 + log(v)*(end-start)/(2*log(2.25))

        txt(left, 304, source.title(), SERIF, 19)
        d = decisions[source, 1, 9]
        n = sum(1 for pair in PAIRS if bands[source, pair, 9]["total"])
        txt(right, 304, f'{len(d["conflicts"].split())} of {n} flagged', BOLD, 9, RUST, "right")
        for v in (.5, 1, 2):
            rule(pos(v), 329, pos(v), 488, GREY if v == 1 else LINE, .85 if v == 1 else .35)
            txt(pos(v), 324, str(v), SANS, 8.5, GREY, "center")
        for i, pair in enumerate(PAIRS):
            y = 343+26*i
            r = bands[source, pair, 9]
            col = RUST if pair in d["conflicts"].split() else BLUE
            txt(left, y+3, pair, BOLD, 9)
            if not r["total"]:
                txt(right, y+3, "Excluded", IT, 10, GREY, "right")
                continue
            lo, hi = (pos(float(r[k])) for k in ("odds_low", "odds_high"))
            rule(lo, y, hi, color=col, width=2.2)
            for x in (lo, hi):
                rule(x, y-3.4, x, y+3.4, col, 1)
            txt(right, y+3, interval(r), MONO, 8.9, col, "right")
        rule(left, 500, right)
        txt(left, 520, "Matched D", BOLD, 9)
        txt(right, 520, dtext(d), MONO, 10, INK, "right")
    prose(537, 585, "Equal-tail conditional intervals with nine slots per source, shown on a common "
          "log scale. Rust marks intervals excluding one. Waterloo YZ starts at 1.0036. Toronto YZ has "
          "an ambiguous label in the available text [2]. Each matched margin uses only XX, YY and ZZ.",
          font=SANS, size=9.6, leading=13.5, color=GREY)
    rule(A, 597, B)
    txt(A, 625, "Why retain the controls?", SERIF, 19)
    prose(638, 720, "With aligned Pauli axes the ideal mismatched outcomes are independent and "
          "uniform [3]. Gains that multiply by row and column leave their odds ratio equal to one. "
          "Checking that prediction uses counts that a matched-only analysis discards. A conflict "
          "could reflect state preparation, response, alignment or the sampling model. These data "
          "alone cannot separate those explanations.")
    link(A, 753, "Explore the interactive figure", LIVE, 10)
    link(A+165, 753, "Read the analysis plan", PLAN, 10)
    link(A+309, 753, "Download the tables", GIT+"/tree/bd1ac12c0e3103d62d385190e4969e6af7dc3fc4/experiments/cross-basis", 10)
    c.showPage()


def methods():
    header(2, "Methods")
    txt(A, 96, "A test that cancels row and column gains", SERIF, 27)
    txt(A, 134, "01    /    Fix the inputs and the reference state", BOLD, 11)
    prose(147, 229, "Use the 36 four-fold counts in Lavoie et al. [1] for photons B and D, with "
          "the Phi-minus reference. They total 116,942. Use 32 two-photon counts in Adamson [2] "
          "with the Phi-plus reference, totaling 1,237,087. Reverse the second Y analyzer’s column "
          "order in [2]. The YZ row repeats LH. We omit the full block. "
          "Some printed frequencies disagree with normalized counts. We use the integer column.")
    txt(A, 255, "02    /    Condition on the margins of a single table", BOLD, 11)
    prose(268, 341, "Assume a stationary Bell-diagonal state with trusted axes. Given the total n in one "
          "setting, use multinomial sampling with probabilities proportional to ideal probabilities "
          "times positive cell gains. Write T for the observed odds parameter, the product of the "
          "diagonal probabilities divided by the product of the off-diagonal probabilities.")
    rect(344, 50)
    prose(352, 371, "P(X = x | r, s, n, T) is proportional to C(r, x) C(n - r, s - x) T<super>x</super>", x=A+12, font=IT, size=13.3)
    txt(A+12, 383, "X = first cell.  r and s = first row and column totals.  C(a, b) = binomial coefficient.", SANS, 9.2, GREY)
    prose(408, 496, "The support runs from max(0, r + s - n) to min(r, s). Invert each inclusive tail "
          "of Fisher’s noncentral hypergeometric law [4] at 0.01/(2m). The primary family reserves "
          "m = 9 positions per source, including missing settings. Conditional coverage and a union "
          "bound give at least 99% simultaneous coverage under the model in exact arithmetic. "
          "No cross-source selection guarantee follows.")
    txt(A, 516, "03    /    Project matched intervals, then inspect controls", BOLD, 11)
    prose(530, 610, "Let K bound the gain cross-product ratio and its reciprocal separately in every "
          "setting. K = 1 means the gains factor. For matched axes put the correct parity on the "
          "diagonal. The ideal odds are ((1 - q)/q)<super>2</super> for error probability q. "
          "For each interval [L, U], intersect the following range with [0, 1/2] and impose the "
          "three Pauli triangle inequalities.")
    rect(610, 51)
    prose(617, 635, "1 / [1 + (U K)<super>1/2</super>]  ≤  q  ≤  1 / [1 + (L / K)<super>1/2</super>]", x=A+12, font=IT, size=13)
    prose(638, 657, "D = max over cyclic (i, j, k) of   (1 - q<sub>j</sub> - q<sub>k</sub>)² - q<sub>i</sub> (1 - q<sub>i</sub>)", x=A+12, font=IT, size=13)
    prose(675, 761, "Bound D over all remaining triples. A positive D concerns asymptotic key distillation "
          "in the preprint model [3]. A joint sign requires a strict matched sign and every control "
          "interval to meet [1/K, K]. A conflict or impossible projection takes priority. Missing "
          "or uninformative settings otherwise leave the result incomplete. Passing the checks "
          "cannot validate unobserved assumptions.")
    c.showPage()


def sensitivity():
    header(3, "Sensitivity and reproduction")
    txt(A, 95, "When does the answer change?", SERIF, 29)
    prose(116, 167, "Relax factorization by changing K while holding the measured counts fixed. "
          "The first K accommodating all observed controls is 1.003618 in Waterloo and 1.855452 "
          "in Toronto. Both thresholds require independent calibration before use.")
    for x, name in zip((A, 122, 166, 355, 449), ("Source", "K", "Matched D", "Conflicts", "Joint result")):
        txt(x, 191, name, BOLD, 9.3, GREY)
    rule(A, 199, B)
    for j, name in enumerate(SOURCES):
        for i, k in enumerate((1, 1.10, 1.25, 1.50, 2)):
            d = decisions[name, k, 9]
            y = 216+17*i+96*j
            if not i:
                txt(A, y, name.title(), BOLD, 10)
            txt(122, y, f"{k:.2f}", MONO, 10)
            txt(166, y, dtext(d), MONO, 10.2)
            txt(355, y, f'{len(d["conflicts"].split())} of {6-j}', SANS, 10)
            txt(449, y, d["joint"].capitalize(), SANS, 10, RUST if d["conflicts"] else INK)
        rule(A, y+9, B)
    txt(A, 423, "Two supplementary checks after seeing the data", SERIF, 18)
    z = bands["waterloo", "YZ", 18]
    prose(438, 501, "<b>Shared budget.</b> With m = 18, the Waterloo YZ interval widens to "
          f"{interval(z)}. The conflict disappears. All five Toronto conflicts persist at K = 1. "
          "Widening intervals cannot establish factorization or resolve missing labels.")
    w = windows["waterloo", "YZ"]
    prose(501, 571, "<b>Distance in table steps.</b> At K = 1 and m = 9, the Waterloo YZ first cell "
          f"is 3560. At fixed row and column totals, its non-rejection range is {w['low_n00']} "
          f"to {w['high_n00']}. The nearest compatible table shifts the four cells by "
          "(-4, +4, +4, -4). The calculation keeps all original observations.")
    txt(A, 584, "Reproduce from the repository", BOLD, 11)
    txt(A, 604, "python -m sixstate crosscheck examples/waterloo.csv --frame phi-", MONO, 9.6)
    txt(A, 619, "python -m sixstate crosscheck examples/toronto.csv --frame phi+ --k 2", MONO, 9.6)
    prose(632, 682, "Python 3.10+ suffices for these commands. The study tests independently recompute "
          "34 conditional intervals and 110 integer windows. Both original studies used tomography. "
          "Neither provides a finite-key trial. The secondary analysis is retrospective.",
          font=SANS, size=9.5, leading=13, color=GREY)
    rule(A, 687, B)
    refs = [
        ("Lavoie et al.  ·  Four-photon coincidences, Table III, p. 9  ·  arXiv:1005.1258",
         "https://arxiv.org/pdf/1005.1258#page=9"),
        ("Adamson  ·  Characterization of Quantum States of Light, Table 2.1, p. 35  ·  Toronto, 2009",
         "https://central.bac-lac.gc.ca/.item?app=Library&id=TC-OTU-24293&oclc_number=1032959836&op=pdf#page=50"),
        ("Mishra and Senthilkumar  ·  Six-state criterion, Corollary 1  ·  arXiv:2612.06566v1",
         "https://arxiv.org/pdf/2612.06566v1#page=3"),
        ("Fisher’s noncentral hypergeometric distribution  ·  Probability mass and support",
         "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nchypergeom_fisher.html"),
    ]
    for i, (label, url) in enumerate(refs):
        txt(A, 706+17*i, f"[{i+1}]", MONO, 9)
        link(A+21, 706+17*i, label, url, 9.2)
    c.showPage()


def render():
    global c
    stream = BytesIO()
    c = Canvas(stream, pagesize=A4, invariant=1, pageCompression=1)
    c.setTitle("What the other six settings reveal")
    c.setSubject("Conditional odds checks in two published photon tomography tables")
    c.setAuthor("Andrés Bohórquez")
    overview()
    methods()
    sensitivity()
    c.save()
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if render() != DEST.read_bytes():
            raise SystemExit("Rebuild the paper with python scripts/paper.py")
    else:
        DEST.write_bytes(render())
