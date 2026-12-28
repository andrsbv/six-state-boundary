"""Run local-file tests in Chrome with a network request guard."""
import csv
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit, parse_qs

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate import replay, verify_crosscheck  # noqa: E402

URL = (ROOT / "docs/atlas.html").as_uri()


def check_bench(page, fits):
    """The home page and the atlas must agree after a round trip."""
    home = URL.replace("atlas.html", "index.html")
    page.goto(home)
    expect(page.locator("#margin")).to_have_text("+0.01900")
    page.click("#channelA")
    expect(page.locator("#margin")).to_have_text("−0.00800")
    page.click("#threshold")
    expect(page.locator("#margin")).to_have_text("0.00000")
    page.press("#wheel", "ArrowRight")
    expect(page.locator("#margin")).to_have_text("+0.00001")
    page.click("#threshold")
    page.click("#lang")
    expect(page.locator("#margin")).to_have_text("0,00000")
    expect(page.locator("#transfer")).to_contain_text("1,68858")
    fits()
    page.click("#how")
    with page.expect_download() as event:
        page.click("#export")
    rows = list(csv.DictReader(Path(event.value.path()).read_text().splitlines()))
    assert len(rows) == 502
    assert sum(r["sign"] == "boundary" for r in rows) == 1
    assert abs(float(rows[169]["shift_pp"]) - 1.68857754045) < 1e-10
    fits()
    page.click("#back")
    page.click("#compare")
    expect(page.locator("#margin")).to_have_text("0,00000")
    expect(page.locator("#forget")).to_be_visible()
    page.goto(home + "?avg=28&shift=1.69&tol=0.005#precision")
    expect(page.locator("#rangeVerdict")).to_have_text("Both signs are possible")
    expect(page.locator("#margin")).to_have_text("+0.00001")
    expect(page.locator("#minD")).to_contain_text("−0.00013")
    expect(page.locator("#maxD")).to_contain_text("+0.00014")
    page.click("#channelA")
    expect(page.locator("#rangeVerdict")).to_have_text("D stays negative")
    page.select_option("#tolerance", "0.5")
    expect(page.locator("#rangeVerdict")).to_have_text("Both signs are possible")
    page.click("#lang")
    expect(page.locator("#tolerance")).to_have_value("0.5")
    expect(page.locator("#rangeVerdict")).to_have_text("Ambos signos son posibles")
    page.click("#roundExample")
    expect(page.locator("#tolerance")).to_have_value("0.005")
    expect(page.locator("#transfer")).to_have_text("1,69 pp")
    page.click("#precisionLink")
    expect(page.locator("#precision")).to_have_attribute("open", "")
    fits()
    page.click("#how")
    with page.expect_download() as event:
        page.click("#export")
    sweep = list(csv.DictReader(Path(event.value.path()).read_text().splitlines()))
    assert len(sweep) == 502
    assert all(float(row["min_D"]) <= float(row["margin_D"]) <= float(row["max_D"]) for row in sweep)
    assert sweep[170]["range_status"] == "both"
    assert sweep[170]["tolerance_pp"] == "0.005"
    page.goto(home + "?tol=bad&shift=0")
    expect(page.locator("#tolerance")).to_be_hidden()
    page.click("#precision summary")
    expect(page.locator("#tolerance")).to_have_value("0.005")
    page.click("#reset")
    expect(page.locator("#share")).not_to_have_attribute("href", re.compile(".*tol=.*"))
    fits()
    page.goto(home + "?lang=es&avg=31&shift=2")
    expect(page.locator("#outside")).to_contain_text("hasta B")
    page.click("#threshold")
    expect(page.locator("#margin")).to_have_text("0,00000")
    expect(page.locator("#wheel")).to_have_attribute("aria-valuenow", "2")
    page.press("#avg", "Home")
    expect(page.locator("#outside")).to_contain_text("todo canal físico")
    page.click("#reset")
    expect(page.locator("#margin")).to_have_text("+0,01900")
    fits()
    page.goto(home + "?lang=es&seed=8&pin=0.23,0.28,0.33#sensitivity")
    expect(page.locator("#margin")).to_have_text("−0,00800")
    expect(page.locator("#forget")).to_be_visible()
    assert urlsplit(page.url).fragment == "sensitivity"


def check_detector_orders(page, fits):
    """The exported JSON order and the measured MLE results must agree."""
    from sixstate.detector_audit import audit
    from sixstate.detectors import restore
    from sixstate.crossbasis import read_settings

    page.goto(URL.replace("atlas.html", "detectors.html?lang=es&order=0231"))
    expect(page.locator("#before")).to_have_text("0,504848")
    expect(page.locator("#after")).to_have_text("0")
    expect(page.locator("#legend")).to_contain_text("ZZ · 3/4")
    expect(page.locator("#permutation option")).to_have_count(56)
    expect(page.locator("#wires .move")).to_have_count(3)
    fits()
    with page.expect_download() as saved:
        page.click("#download")
    payload = json.loads(Path(saved.value.path()).read_text())
    assert [x["counts"][-1] for x in payload["data"][:4]] == [40230, 220, 39094, 150]
    by_label = {tuple(row["basis"]): row["counts"][-1] for row in payload["data"]}
    assert by_label["D", "V"] == 19706
    with (ROOT / "experiments/detectors/illinois-adjusted.csv").open() as f:
        assert restore(payload) == read_settings(f)
    page.click("#ordered")
    expect(page.locator("#before")).to_have_text("0")
    page.click("#next")
    expect(page.locator("#permutation")).to_have_value("0132")
    page.select_option("#permutation", "seed-5")
    expect(page.locator("#solver")).to_be_visible()
    page.select_option("#setting", "XY")
    page.select_option("#dataset", "waterloo")
    page.click("#lang")
    expect(page.locator("#solver")).to_be_hidden()
    target = page.locator("#link").evaluate("el => el.href")
    assert "axes=XY" in target and "order=seed-5" in target and "lang=en" in target
    page.goto(target)
    expect(page.locator("#setting")).to_have_value("XY")
    with page.expect_download() as saved:
        page.click("#download")
    shuffled = json.loads(Path(saved.value.path()).read_text())
    with (ROOT / "examples/waterloo.csv").open() as f:
        assert restore(shuffled) == read_settings(f)
    fits()

    # The duplicate example is independent of the selected valid-file shuffle.
    page.click("#duplicate")
    expect(page.locator("#measures")).to_be_hidden()
    expect(page.locator("#download")).to_be_hidden()
    expect(page.locator("#fraction")).to_have_text("25%")
    expect(page.locator("#sorted .diff")).to_have_count(0)
    expect(page.locator("#sorted b").first).to_have_text("3,208")
    page.click("#swap")
    expect(page.locator("#sorted b").first).to_have_text("3,117")
    expect(page.locator("#sorted .diff")).to_have_count(2)
    expect(page.locator("#conflict")).to_contain_text("DR and DL")
    fits()
    page.click("#lang")
    target = page.locator("#link").evaluate("el => el.href")
    assert "swap=1" in target and "mode=duplicate" in target and "lang=es" in target
    page.goto(target)
    expect(page.locator("#dataset")).to_have_value("waterloo")
    expect(page.locator("#setting")).to_have_value("XY")
    expect(page.locator("#verdict")).to_contain_text("cambiaron de lugar")
    with page.expect_download() as saved:
        page.click("#broken")
    invalid = json.loads(Path(saved.value.path()).read_text())
    expect(page.locator("#audit")).to_contain_text(saved.value.suggested_filename)
    assert audit(invalid)["collisions"] == [{
        "setting": "XY", "detectors": [0, 1],
        "records": [{"row": 21, "basis": "DL"}, {"row": 22, "basis": "DR"}],
    }]
    page.select_option("#setting", "ZZ")
    page.select_option("#dataset", "illinois")
    expect(page.locator("#sorted b").first).to_have_text("150")
    page.click("#swap")
    expect(page.locator("#sorted b").first).to_have_text("40.230")
    expect(page.locator("#sorted .diff")).to_have_count(0)
    fits()
    page.click("#valid")
    expect(page.locator("#measures")).to_be_visible()
    expect(page.locator("#broken")).to_be_hidden()
    with page.expect_download() as saved:
        page.click("#download")
    assert audit(json.loads(Path(saved.value.path()).read_text()))["valid"]
    fits()


def check_residuals(page, width, fits):
    from io import StringIO
    from urllib.parse import unquote
    from sixstate.residuals import TERMS, analyze
    sys.path.insert(0, str(ROOT / "experiments"))
    from residuals.study import tables

    page.goto(URL.replace("atlas.html", "residuals.html?lang=es&source=toronto&omit=YZ"))
    expect(page.locator("#omit")).to_have_value("")
    expect(page.locator("#data .skip")).to_have_text("Sin datos")
    expect(page.locator("#focus")).to_have_text("Toronto")
    expect(page.locator("#parts")).to_contain_text("43,8%")
    page.click("#example")
    expect(page.locator("#finding")).to_contain_text("Sin ZY · Paridad")
    expect(page.locator("#data .skip")).to_have_count(2)
    page.click("#local")
    page.click("#lang")
    link = page.locator("#link").evaluate("el => el.href")
    assert "omit=ZY" in link and "lang=en" in link and "reference=local" in link
    page.goto(link)
    expect(page.locator("#finding")).to_contain_text("Without ZY · Parity")
    expect(page.locator("#local")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#parts")).to_contain_text("46.4%")
    fits()
    page.click("#example")
    expect(page.locator("#omit")).to_have_value("")
    page.click('[data-source="illinois"]')
    expect(page.locator("#data .skip")).to_have_count(0)
    fits()
    if width != 1366:
        return
    with page.expect_download() as saved:
        page.click("#export")
    content = unquote(page.locator("#export").get_attribute("href").split(",", 1)[1])
    assert Path(saved.value.path()).read_bytes() == content.encode("ascii")
    # Check the CSV linked in all six primary and 34 deletion cases.
    for name, table in tables():
        page.click(f'[data-source="{name}"]')
        for mode in ("shared", "local"):
            page.click("#"+mode)
            for omit in [None, *analyze(table)["rows"]]:
                page.select_option("#omit", omit or "")
                expected = analyze(table, mode, omit)
                link = page.locator("#export").get_attribute("href")
                records = list(csv.DictReader(StringIO(unquote(link.split(",", 1)[1]))))
                assert len(records) == 6
                assert {r["setting"] for r in records} == set(expected["rows"]) | set(expected["missing"]) | ({omit} if omit else set())
                for r in records:
                    assert None not in r and None not in r.values()
                    assert r["source"] == name and r["reference"] == mode
                    axis = r["setting"]
                    if axis not in expected["rows"]:
                        assert r["status"] == ("omitted" if axis == omit else "missing")
                        assert r["score"] == "" and (r["n00"] != "") == (axis == omit)
                        continue
                    detail = expected["rows"][axis]
                    assert r["status"] == "included"
                    assert int(r["n_c_minus_a_b"]) == detail["centered_numerator"]
                    assert abs(float(r["score"]) - float(detail["score"])) < 1e-9
                    for term in TERMS:
                        assert abs(float(r[term]) - float(detail["parts"][term])) < 1e-9
                displayed = page.locator("#parts b").all_text_contents()
                for key, percent in zip(TERMS, displayed, strict=True):
                    assert abs(float(percent[:-1]) - 100*float(expected["shares"][key])) <= 0.050001
    fits()


def check_pooling(page, width, fits):
    from io import StringIO
    from urllib.parse import unquote
    from experiments.residuals.study import tables
    from sixstate.pooling import scan
    from sixstate.residuals import OFF_AXIS

    page.goto(URL.replace("atlas.html", "pooling.html?source=toronto&omit=YZ&code=bad"))
    expect(page.locator("#omit")).to_have_value("")
    expect(page.locator("#rows .skip")).to_have_text("Missing")
    page.click("#example")
    expect(page.locator("#mixed")).to_have_text("773.5763")
    expect(page.locator("#rows .changed th")).to_have_text(["YX", "YZ"])
    page.click("[data-bit='1']")
    expect(page.locator("#mixed")).to_have_text("0.2103")
    page.click("#high")
    page.click("#lang")
    page.goto(page.locator("#link").evaluate("el => el.href"))
    expect(page.locator("#mixed")).to_have_text("773,5763")
    expect(page.locator("[data-bit='1']")).to_have_attribute("aria-pressed", "true")
    page.click("#low")
    expect(page.locator("#mixed")).to_have_text("0,0145")
    page.click("#original")
    expect(page.locator("#within")).to_have_text("1.664,2679")
    fits()
    if width != 1366:
        return
    page.click("#lang")
    with page.expect_download() as download:
        page.click("#export")
    href = page.locator("#export").get_attribute("href")
    assert Path(download.value.path()).read_bytes() == unquote(href.split(",", 1)[1]).encode("ascii")
    for name, table in tables():
        page.click(f'[data-source="{name}"]')
        for omit in [None] + [k for k in OFF_AXIS if k in table]:
            page.select_option("#omit", omit or "")
            reference, report = scan(table, omit)
            href = page.locator("#export").get_attribute("href")
            data = list(csv.DictReader(StringIO(unquote(href.split(",", 1)[1]))))
            assert len(data) == 64
            for item, (code, (counts, value)) in zip(data, report.items(), strict=True):
                assert item["source"] == name and item["omit"] == (omit or "")
                assert item["code_AX_AY_AZ_BX_BY_BZ"] == code
                assert tuple(int(item[k]) for k in ("n00", "n01", "n10", "n11")) == counts
                assert abs(float(item["conditional_bits"]) - float(reference)) < 2e-15
                assert abs(float(item["pooled_bits"]) - float(value)) < 2e-15
    fits()


def check_weights(page, width, fits):
    page.goto(URL.replace("atlas.html", "pooling.html?source=illinois&lang=es"))
    page.click("#weights")
    expect(page.locator("#route")).to_have_text("YX → ZY")
    expect(page.locator("#units")).to_have_text("1.592")
    expect(page.locator("#current")).to_have_text("+0,06777")
    page.click("#before")
    expect(page.locator("#current")).to_have_text("−0,01705")
    page.goto(page.locator("#link").evaluate("el => el.href"))
    expect(page.locator("#weight")).to_have_value("1591")
    page.click("#more")
    expect(page.locator("#status")).to_contain_text("Signo opuesto")
    page.click("#lang")
    expect(page.locator("#fraction")).to_have_text("0.3347%")
    page.click("#less")
    expect(page.locator("#current")).to_have_text("−0.01705")
    page.click("#flip")
    expect(page.locator("#current")).to_have_text("+0.06777")
    page.click("#start")
    expect(page.locator("#less")).to_be_disabled()
    page.press("#weight", "ArrowRight")
    expect(page.locator("#weight")).to_have_value("1")
    fits()
    page.goto(URL.replace("atlas.html", "weights.html?source=toronto&give=YZ&take=XY&k=9999999"))
    expect(page.locator("#paths button")).to_have_count(20)
    expect(page.locator("#route")).to_have_text("ZX → XZ")
    expect(page.locator("#units")).to_have_text("19,001")
    fits()
    page.click('[data-source="waterloo"]')
    expect(page.locator("#before")).to_be_hidden()
    page.click("#flip")
    expect(page.locator("#more")).to_be_disabled()
    expect(page.locator("#status")).to_contain_text("No reversal")
    fits()
    if width != 1366:
        return
    with (ROOT / "experiments/pooling/weights.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    for source in ("illinois", "toronto", "waterloo"):
        page.click(f'[data-source="{source}"]')
        # The browser uses bisection. Compare every transfer to exhaustive Python.
        observed = page.locator("#paths button").evaluate_all("""buttons => buttons.map(b => {
          b.click();
          const read = () => document.getElementById("current").textContent;
          const result = [b.dataset.route, b.dataset.first || "", read()];
          if (b.dataset.first) {
            document.getElementById("before").click();
            result.push(read());
          }
          return result;
        })""")
        expected = [r for r in rows if r["source"] == source]
        for values, row in zip(observed, expected, strict=True):
            assert values[:2] == [row["give"]+row["take"], row["first_opposite"]]
            fields = ["first_ppm", "previous_ppm"] if row["first_opposite"] else ["baseline_ppm"]
            for value, field in zip(values[2:], fields, strict=True):
                actual = float(value.replace("−", "-").replace(",", ""))
                assert abs(actual - float(row[field])) < 5.001e-6, (values, field)
        fits()
    # A synthetic direction that is negative at both endpoints and positive only at k=3.
    page.evaluate("""() => {
      OPTICAL_COUNTS.sources.waterloo = {XY:[0,2,3,5], YZ:[2,1,1,0]};
    }""")
    page.click('[data-source="waterloo"]')
    expect(page.locator('[data-route="XYYZ"]')).to_have_attribute("data-first", "3")
    page.click('[data-route="XYYZ"]')
    expect(page.locator("#current")).to_have_attribute("data-sign", "positive")
    page.click("#more")
    expect(page.locator("#current")).to_have_attribute("data-sign", "negative")
    # A zero on step 1 cannot count as the first opposite sign.
    page.evaluate("""() => {
      OPTICAL_COUNTS.sources.waterloo = {XY:[2,0,0,2], YZ:[0,1,1,0]};
    }""")
    page.click('[data-source="waterloo"]')
    page.click('[data-route="XYYZ"]')
    expect(page.locator("#weight")).to_have_value("2")
    page.click("#before")
    expect(page.locator("#current")).to_have_attribute("data-sign", "zero")
    fits()


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 950},
                            accept_downloads=True, reduced_motion="reduce")
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("https:", "http:")) else None)

    def fits():
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), width

    check_detector_orders(page, fits)
    check_residuals(page, width, fits)
    check_pooling(page, width, fits)
    check_weights(page, width, fits)
    check_bench(page, fits)
    page.goto(URL)
    expect(page.locator("#margin")).to_have_text("−0.00800")
    expect(page.locator("#estimate")).to_have_text("+0.02557")
    expect(page.locator("#freeR")).to_have_text("0.36068 pp")
    expect(page.locator("#fixedR")).to_have_text("1.68858 pp")
    expect(page.locator(".instruments a")).to_have_count(6)
    expect(page.locator(".instruments [aria-current]")).to_have_text("Atlas")
    # Check the actual cascade, including legacy nav IDs moved into the dark bar.
    def readable(selector):
        ratios = page.locator(selector).evaluate_all("""nodes => nodes.map(node => {
          function luminance(css) {
            const [r, g, b] = css.match(/[0-9.]+/g).slice(0,3).map(Number)
              .map(v => v / 255).map(v => v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4);
            return .2126*r + .7152*g + .0722*b;
          }
          let parent = node;
          while (parent && getComputedStyle(parent).backgroundColor === "rgba(0, 0, 0, 0)")
            parent = parent.parentElement;
          const bg = luminance(getComputedStyle(parent).backgroundColor);
          const fg = luminance(getComputedStyle(node).color);
          return (Math.max(bg,fg)+.05)/(Math.min(bg,fg)+.05);
        })""")
        assert ratios and min(ratios) >= 4.5, (selector, ratios)

    readable(".instruments a, #memoryHint, #hold")
    page.click("#hold")
    page.click("#B")
    readable("#memory button, #pairLink, #deltas")
    expect(page.locator("#share")).to_have_text("Copy comparison")
    pair = page.locator("#pairLink").get_attribute("href")
    assert len(parse_qs(urlsplit(pair).query)["pin"][0].split(",")) == 3
    page.goto(pair)
    expect(page.locator("#margin")).to_have_text("+0.01900")
    expect(page.locator("#deltas")).to_contain_text("ΔD +0.02700")
    expect(page.locator("#ghost rect")).to_have_count(1)
    page.click("#exchange")
    expect(page.locator("#deltas")).to_contain_text("ΔD −0.02700")
    page.press("#mean", "ArrowLeft")
    expect(page.locator("#ghost rect")).to_have_count(0)
    expect(page.locator("#deltas")).to_contain_text("Different mean")
    page.goto(page.locator("#pairLink").get_attribute("href"))
    expect(page.locator("#deltas")).to_contain_text("Different mean")
    expect(page.locator("#ghost rect")).to_have_count(0)
    page.click("#A")
    page.click("#forget")
    expect(page.locator("#deltas")).to_be_hidden()
    expect(page.locator("#pairLink")).to_be_hidden()
    assert page.locator("#pairLink").get_attribute("href") is None
    expect(page.locator("#share")).to_have_text("Copy link")
    if width in (320, 1366):
        page.goto(URL + "?pin=0.23,0.28,0.33&pinZoom=0&lang=es&seed=7&method=projected")
        expect(page.locator("#deltas")).to_contain_text("ΔD −0,02700")
        page.click("#exchange")
        expect(page.locator("#zoom")).to_have_attribute("aria-pressed", "false")
        page.goto(page.locator("#pairLink").get_attribute("href"))
        expect(page.locator("#deltas")).to_contain_text("ΔD +0,02700")
        expect(page.locator("#method")).to_have_value("projected")
        expect(page.locator("#seed")).to_have_value("7")
        fits()
        for bad in ("0.5,0,0", "0,0", "1,,", "nan,0.2,0.2", "-0.1,0.1,0.2"):
            page.goto(URL + "?pin=" + bad)
            expect(page.locator("#pairLink")).to_be_hidden()
            expect(page.locator("#margin")).to_have_text("−0.00800")
        page.goto(URL)
    fits()
    page.click("#fixed")
    page.locator("#travel").press("Home")
    expect(page.locator("#adopt")).to_be_disabled()
    expect(page.locator("#pathMargin")).to_have_text("−0.0080000")
    page.locator("#travel").press("End")
    expect(page.locator("#pathMean")).to_have_text("28.00000%")
    expect(page.locator("#pathMargin")).to_have_text("0.0000000")
    page.click("#adopt")
    expect(page.locator("#margin")).to_have_text("0.00000")
    expect(page.locator("#travel")).to_be_disabled()
    page.locator("#mean").press("Home")
    expect(page.locator("#fixedR")).to_have_text("Unreachable")
    page.click("#free")
    expect(page.locator("#travel")).to_be_enabled()
    page.click("#A")
    fits()
    page.click("#B")
    expect(page.locator("#margin")).to_have_text("+0.01900")
    page.click("#finish")
    expect(page.locator("#decision")).to_have_text("Stop. Positive margin.")
    page.click("#detail")
    expect(page.locator("#history")).to_contain_text("Width")
    page.click("#edge")
    page.click("#finish")
    expect(page.locator("#decision")).to_contain_text("Budget exhausted")
    page.click("#zoom")
    page.locator("#map").press("ArrowRight")
    expect(page.locator("#margin")).not_to_have_text("0.00000")
    page.click("#lang")
    expect(page.locator("#detail")).to_have_text("Ver todos los lotes")
    page.click("#A")
    page.click("#step")
    expect(page.locator("#stage")).to_contain_text("Lote 2 / 11")
    page.click("#finish")
    expect(page.locator("#decision")).to_contain_text("Margen negativo")
    fits()
    with page.expect_download() as pending:
        page.click("#csv")
    download = pending.value
    assert download.suggested_filename == "six-state.csv"
    with Path(download.path()).open() as file:
        r = replay(file)
    assert r["first_stop"]["pairs"] == 1536000
    assert r["first_stop"]["decision"] == "negative"
    page.click("#new")
    page.click("#symmetric")
    expect(page.locator("#margin")).to_have_text("0,00000")
    page.locator("#mean").press("End")
    expect(page.locator("#margin")).to_have_text("−0,25000")
    page.locator("#mean").press("Home")
    expect(page.locator("#margin")).to_have_text("+1,00000")
    fits()
    page.goto(URL+"?lang=es&m=0.28&w=0.3333333333333333,0.3333333333333333,0.3333333333333333&seed=8")
    expect(page.locator("#margin")).to_have_text("−0,00800")
    expect(page.locator("tbody tr")).to_have_count(7)
    fits()
    expect(page.locator("#grid button")).to_have_count(36)
    labels = page.locator("#grid button").all_text_contents()
    assert not {"+0", "-0", "−0"}.intersection(labels), labels
    assert labels.count("0") == 4
    expect(page.locator("#cell")).to_contain_text("−36,44%")
    expect(page.locator("#blocks button")).to_have_count(10)
    expect(page.locator("#blocks [aria-pressed=true]")).to_have_text("6")
    expect(page.locator("#account")).to_contain_text(re.compile(r"1\D?107"))
    page.select_option("#series", "1")
    expect(page.locator("#account")).to_contain_text(re.compile(r"1\D?069"))
    page.locator("#blocks button").nth(3).click()
    expect(page.locator("#account")).to_contain_text("766")
    page.click("#load")
    expect(page.locator("#margin")).to_have_text("+0,03000")
    expect(page.locator("#method")).to_have_value("projected")
    page.click("#A")
    page.click("#finish")
    expect(page.locator("#stage")).to_contain_text("Lote 9 / 11")
    with page.expect_download() as pending:
        page.click("#csv")
    with Path(pending.value.path()).open() as file:
        assert replay(file, method="projected")["first_stop"]["pairs"] == 768000
    for i in range(36):
        page.locator("#grid button").nth(i).click()
        page.click("#load")
        assert page.locator("#margin").inner_text()
    fits()
    page.click("#audit")
    expect(page.locator("#headline")).to_have_text("Los métodos discrepan.")
    expect(page.locator("#balance")).to_contain_text(re.compile(r"4\D?010"))
    expect(page.locator("#results")).to_contain_text("1,15819")
    expect(page.locator("#results")).to_contain_text("1,19179")
    expect(page.locator("#counts input.error")).to_have_count(6)
    expect(page.locator("#counts input.error").first).to_have_value("1935")
    fits()
    page.click("#lang")
    expect(page.locator("#headline")).to_have_text("The methods disagree.")
    expect(page.locator("#results [data-decision=negative]")).to_have_count(1)
    page.press("#slide", "Home")
    expect(page.locator("#headline")).to_have_text("Neither method finds a fit.")
    page.locator("#steps button").last.click()
    expect(page.locator("#headline")).to_have_text("The sign is unresolved.")
    expect(page.locator("#slide")).to_have_attribute("max", "1.25")
    # Interior tick labels must align with the response scale.
    tick = page.locator("#scale span").nth(2)
    if tick.is_visible():
        marker = tick.bounding_box()
        field = page.locator("#field").bounding_box()
        assert abs(marker["x"]+marker["width"]/2-field["x"]-.4*field["width"]) < 1
    expect(page.locator("#results [data-decision=undecided]")).to_have_count(4)
    page.locator("#steps button").nth(1).click()
    with page.expect_download() as saved:
        page.click("#save")
    report = json.loads(Path(saved.value.path()).read_text())
    assert report["gamma"] == 1.17 and report["frame"] == "phi-"
    assert report["methods"]["kl"]["balanced"]["decision"] == "negative"
    assert report["methods"]["cp"]["balanced"]["decision"] == "incompatible"
    source = ROOT/"examples/lavoie-2010.csv"
    with page.expect_download() as data:
        page.click("#csv")
    assert Path(data.value.path()).read_text() == source.read_text()
    page.fill("#gamma", "0.5")
    expect(page.locator("#save")).to_be_disabled()
    expect(page.locator("#results")).to_be_hidden()
    page.fill("#gamma", "1.20")
    page.select_option("#frame", "psi-")
    expect(page.locator("#paper")).to_be_hidden()
    page.select_option("#frame", "phi-")
    cell = page.locator("#counts input").first
    cell.fill("")
    expect(page.locator("#problem")).to_be_visible()
    expect(page.locator("#save")).to_be_disabled()
    cell.fill("100000000")
    expect(cell).to_have_value("100000000")
    expect(page.locator("#save")).to_be_disabled()
    cell.fill("1234")
    expect(page.locator("#paper")).to_be_hidden()
    expect(page.locator("#save")).to_be_enabled()
    page.locator("#file").set_input_files({
        "name": "bad.csv", "mimeType": "text/csv", "buffer": b"basis,n00,n01,n10,n11\nZ,1,2,3,4\n"
    })
    expect(page.locator("#problem")).to_contain_text("File rejected")
    expect(cell).to_have_value("1234")
    page.locator("#file").set_input_files(source)
    expect(page.locator("#paper")).to_be_visible()
    expect(cell).to_have_value("1935")
    expect(page.locator("#problem")).to_be_hidden()
    page.click("#restore")
    expect(page.locator("#gamma")).to_have_value("1.170")
    fits()
    page.click("#controls")
    expect(page.locator("#verdict")).to_have_text("Incompatible")
    expect(page.locator("#summary")).to_contain_text("1 / 6")
    expect(page.locator("#finding")).to_contain_text("4 steps")
    expect(page.locator("#nine")).to_contain_text("1.003618")
    expect(page.locator("#eighteen")).to_contain_text("0.996976")
    scale = page.locator("#inset").bounding_box()
    for selector, expected in [("#nine", 1.003617931), ("#eighteen", .996976098)]:
        item = page.locator(selector).bounding_box()
        position = item["x"] + (item["width"] if expected < 1 else 0)
        assert abs(position-scale["x"]-scale["width"]*(expected-.99)/.02) < 1
        assert item["x"] >= scale["x"]-1
        assert item["x"]+item["width"] <= scale["x"]+scale["width"]+1
    expect(page.locator("#counts tr").first).to_contain_text("3,556")
    expect(page.locator("#rows button.out")).to_have_count(1)
    page.click("#mLink")
    expect(page.locator('#mRows button[data-status="contains_one"]')).to_have_count(6)
    page.click('[data-mtable="toronto"]')
    expect(page.locator('#mRows button[data-status="different"]')).to_have_count(4)
    expect(page.locator('#mRows button[data-status="missing"]')).to_have_count(2)
    expect(page.locator("#mPair")).to_contain_text("YX / ZX")
    with page.expect_download() as saved:
        page.click("#mExport")
    margins = json.loads(Path(saved.value.path()).read_text())
    assert margins["contrasts"][3]["counts"] == [[74524, 85875], [67124, 87984]]
    page.locator("#mRows button").nth(1).click()
    expect(page.locator("#mExplanation")).to_contain_text("Both settings are required")
    page.click('[data-mtable="waterloo"]')
    fits()
    page.click("[data-family='18']")
    expect(page.locator("#eighteen")).to_have_class("chosen")
    expect(page.locator("#verdict")).to_have_text("Negative")
    expect(page.locator("#finding")).to_contain_text("observed table fits")
    page.click("[data-k='1.50']")
    expect(page.locator("#verdict")).to_have_text("Unresolved")
    page.click("[data-family='9']")
    page.click("[data-k='1.00']")
    page.click("#lang")
    page.click("[data-source='toronto']")
    expect(page.locator("#magnifier")).to_be_hidden()
    expect(page.locator("#summary")).to_contain_text("5 / 5")
    expect(page.locator("#rowZX")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#finding")).to_contain_text(re.compile(r"5\D?813 pasos"))
    expect(page.locator("#margin")).to_contain_text("+0,77736")
    fits()
    page.press("#rowYZ", "Enter")
    expect(page.locator("#finding")).to_contain_text("RH, RV, LH, LH")
    expect(page.locator("#countPanel")).to_be_hidden()
    page.click("[data-k='2.00']")
    expect(page.locator("#verdict")).to_have_text("Incompleto")
    expect(page.locator("#cmd")).to_contain_text("toronto.csv --frame phi+ --k 2.00")
    with page.expect_download() as event:
        page.click("#save")
    assert Path(event.value.path()).read_bytes() == (ROOT/"examples/toronto.csv").read_bytes()
    page.goto(page.locator("#share").get_attribute("href"))
    expect(page.locator("#rowYZ")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#verdict")).to_have_text("Incompleto")
    page.click("#rowXY")
    expect(page.locator("#countPanel")).to_be_visible()
    fits()
    page.click("#atlas")
    expect(page.locator("#margin")).to_have_text("−0,00800")
    page.click("#controls")
    expect(page.locator("#finding")).to_contain_text("4 pasos")
    fits()
    check_crosscheck(page, width, fits)
    check_parity(page, width, fits)
    check_axis(page, width, fits)
    check_pulse(page, width, fits)
    page.close()
    print("Offline interaction and CSV replay OK at", width)


def check_crosscheck(page, width, fits):
    """Check the public XY view and an offline experiment imported by its owner."""
    page.click("[data-source=xy]")
    expect(page.locator("#h")).to_have_value("5000")
    expect(page.locator("#resolution")).to_be_visible()
    expect(page.locator("#parity")).to_have_attribute("href", "parity.html?gap=1&lang=es")
    expect(page.locator("#accuracy")).to_have_text("50,0798 %")
    expect(page.locator("#observedS")).to_have_text("507.844")
    page.click("#pointReplay summary")
    expect(page.locator("#pointCommand")).to_have_text(
        "python experiments/detection.py --pair 3921 3922 --events 1000000 --agreements 507844")
    page.click("#minusOne")
    expect(page.locator("#pointCommand")).to_contain_text("--agreements 507843")
    expect(page.locator("#inference")).to_contain_text("elige A")
    page.press("#agreements", "ArrowRight")
    expect(page.locator("#inference")).to_contain_text("elige B")
    page.select_option("#contrast", "wide")
    page.select_option("#exposure", "10000")
    expect(page.locator("#accuracy")).to_have_text("84,1357 %")
    page.click("#plusOne")
    expect(page.locator("#agreements")).to_have_value("5052")
    expect(page.locator("#pointCommand")).to_have_text(
        "python experiments/detection.py --pair 0 5000 --events 10000 --agreements 5052")
    fits()
    page.goto(page.locator("#share").get_attribute("href")+"#resolution")
    expect(page.locator("#contrast")).to_have_value("wide")
    expect(page.locator("#exposure")).to_have_value("10000")
    expect(page.locator("#agreements")).to_have_value("5052")
    expect(page.locator("#density")).to_be_in_viewport()
    page.click("#atCut")
    expect(page.locator("#agreements")).to_have_value("5051")
    page.press("#agreements", "End")
    expect(page.locator("#plusOne")).to_be_disabled()
    page.press("#agreements", "Home")
    expect(page.locator("#minusOne")).to_be_disabled()
    page.select_option("#exposure", "4000000")
    expect(page.locator("#accuracy")).to_have_text(">99,9999 %")
    page.select_option("#contrast", "near")
    expect(page.locator("#accuracy")).to_have_text("50,1596 %")
    page.select_option("#exposure", "1000000")
    fits()
    expect(page.locator("#fit")).to_have_text("1,06924968")
    expect(page.locator("#loss")).to_have_text("1,05095934")
    expect(page.locator("#answer")).to_contain_text("Ningún ajuste")
    expect(page.locator("#margin")).to_contain_text("+0,01117")
    fits()
    page.press("#h", "Home")
    expect(page.locator("#verdict")).to_have_text("Positivo")
    expect(page.locator("#margin")).to_contain_text("+0,01117")
    page.click("[data-step='815']")
    expect(page.locator("#verdict")).to_have_text("Positivo")
    page.press("#h", "ArrowRight")
    expect(page.locator("#verdict")).to_have_text("Incompatible")
    expect(page.locator("#finding")).to_contain_text("1 paso.")
    page.click("[data-step='3921']")
    expect(page.locator("#answer")).to_contain_text("positivo")
    expect(page.locator("#overlap")).to_contain_text("Solapamiento")
    expect(page.locator("#axisMid")).to_have_text("1,05096")
    track = page.locator("#tracks").bounding_box()

    def overlap_pixels():
        left = page.locator("#until").bounding_box()
        right = page.locator("#from").bounding_box()
        return left["x"]+left["width"]-right["x"]

    assert overlap_pixels() > .14*track["width"]
    page.fill("#fine", "1,05095")
    page.press("#fine", "Enter")
    expect(page.locator("#verdict")).to_have_text("Positivo")
    page.click("[data-step='3922']")
    expect(page.locator("#xyNote")).to_contain_text("paso 3.922")
    expect(page.locator("#allowed")).to_contain_text("1,05095")
    expect(page.locator("#overlap")).to_contain_text("Separación")
    assert overlap_pixels() < -.01*track["width"]
    expect(page.locator("#answer")).to_contain_text("Ningún ajuste")
    expect(page.locator("#verdict")).to_have_text("Incompatible")
    page.goto(page.locator("#share").get_attribute("href"))
    expect(page.locator("#h")).to_have_value("3922")
    expect(page.locator("#fine")).to_have_value("1,05095")
    page.fill("#fine", "NaN")
    page.press("#fine", "Enter")
    expect(page.locator("#kHint")).to_be_visible()
    expect(page.locator("#fine")).to_have_value("1,05095")
    page.click("[data-k='1.00']")
    page.click("[data-family='18']")
    expect(page.locator("[data-step='3916']")).to_be_visible()
    page.click("[data-family='9']")
    page.click("#lang")
    expect(page.locator("#accuracy")).to_have_text("50.0798%")
    page.click("#local")
    expect(page.locator("#importer")).to_be_visible()
    page.click("#apply")
    expect(page.locator("#problem")).to_contain_text("frame")
    page.click("#template")
    page.click("#apply")
    expect(page.locator("#verdict")).to_have_text("Positive")
    expect(page.locator("#share")).to_be_hidden()
    expect(page.locator('[data-mtable="waterloo"]')).to_be_hidden()
    expect(page.locator("#mCurrent")).to_have_text("Local counts")
    expect(page.locator("#experiment")).to_be_hidden()
    expect(page.locator("#resolution")).to_be_hidden()
    expect(page.locator("#paper")).to_be_hidden()
    page.click("#local")
    page.locator("#file").set_input_files(
        {"name": "test.csv", "mimeType": "text/csv", "buffer": b"0"*4097})
    expect(page.locator("#problem")).to_contain_text("4 KiB")
    expect(page.locator("#paste")).to_have_value("")
    page.fill("#paste", "setting,n00,n01,n10,n11\nXX,1,2,3,4\nXX,1,1,1,1\n")
    page.click("#apply")
    expect(page.locator("#problem")).to_contain_text("more than once")
    expect(page.locator("#importer")).to_be_visible()
    page.press("#paste", "Escape")
    expect(page.locator("#verdict")).to_have_text("Positive")
    page.click("#local")
    page.select_option("#frame", "phi-")
    page.locator("#file").set_input_files(ROOT/"examples/waterloo.csv")
    expect(page.locator("#paste")).to_have_value((ROOT/"examples/waterloo.csv").read_text())
    page.click("#apply")
    expect(page.locator("#finding")).to_contain_text("4 steps")
    expect(page.locator("#ownLabel")).to_contain_text("Φ−")
    expect(page.locator("#magnifier")).to_be_hidden()
    expect(page.locator("#report")).to_be_enabled()
    fits()
    if width == 1366:
        with page.expect_download() as saved:
            page.click("#report")
        with (ROOT/"examples/waterloo.csv").open() as f, Path(saved.value.path()).open() as export:
            from sixstate.crossbasis import read_settings
            result = verify_crosscheck(export, table=read_settings(f), k=1., family=9, frame="phi-")
            assert result["decision"] == "incompatible"
    page.click("#local")
    odd = ("setting,n00,n01,n10,n11\nXX,0,1,0,0\nYY,1,0,0,0\nZZ,1,0,0,0\n"
           "XY,5000000,0,0,5000000\nZX,0,2,0,5\n")
    page.fill("#paste", odd)
    page.click("#apply")
    expect(page.locator("#rowXY")).to_contain_text("∞")
    expect(page.locator("#rowZX")).to_contain_text("No variation")
    expect(page.locator("#rowZY")).to_contain_text("Missing")
    page.click("#rowZY")
    expect(page.locator("#finding")).to_contain_text("No counts")
    fits()
    page.click("#forget")
    expect(page.locator("#share")).to_be_visible()
    expect(page.locator("#own")).to_be_hidden()
    page.click("#local")
    expect(page.locator("#paste")).to_have_value("")
    expect(page.locator("#frame")).to_have_value("")
    page.click("#cancel")
    fits()


def check_parity(page, width, fits):
    """Compare the ceilings on the same axis and replay decisions offline."""
    from experiments.parity import Design
    from experiments.robust_parity import classify

    url = (ROOT / "docs/parity.html").as_uri()
    page.goto(url + "?lang=es&gap=81&flip=0")
    expect(page.locator("#achieved")).to_have_text("70,7669 %")
    expect(page.locator("#upper")).to_have_text("≤ 68,7496 %")
    expect(page.locator("#lead")).to_have_text("≥ 2,0173 pp")
    expect(page.locator("#choice")).to_contain_text("→ B")
    expect(page.locator("#command")).to_contain_text("--counts 3315240 1245149")
    expect(page.locator("#floor")).to_have_text("≥ 69,0991 %")
    expect(page.locator("#failure")).to_have_text("≤ 50,0012 %")
    expect(page.locator("#mechanism")).to_contain_text("18,4481 %")
    expect(page.locator("#burstExample")).to_be_visible()
    expect(page.locator("#fixedCommand")).to_contain_text("--counts 2802794 2732207 1767793 1697206")
    expect(page.locator("#fixedDecision")).to_contain_text("→ B")
    page.click("#move")
    expect(page.locator("#fixedDecision")).to_contain_text("→ A")
    page.fill("#pm", "7")
    expect(page.locator("#move")).to_be_disabled()
    expect(page.locator("#fixedDecision")).to_contain_text("Usa enteros")
    expect(page.locator("#fixedCommand")).not_to_contain_text("--counts")
    page.click("#restore")
    expect(page.locator("#fixedDecision")).to_contain_text("→ B")
    page.click("#before")
    expect(page.locator("#choice")).to_contain_text("→ A")
    page.fill("#plus", "6560001")
    expect(page.locator("#choice")).to_contain_text("Ingresa conteos")
    expect(page.locator("#command")).not_to_contain_text("--counts")
    page.click("#cut")
    expect(page.locator("#choice")).to_contain_text("→ B")
    fits()
    page.click("[data-flip='25']")
    expect(page.locator("#achieved")).to_have_text("69,1058 %")
    expect(page.locator("#result")).to_contain_text("Ventaja de la medición")
    scale = page.locator("#scale").text_content()
    page.click("[data-bound=score]")
    expect(page.locator("#result")).to_have_text("Cota inconclusa")
    expect(page.locator("#upper")).to_have_text("≤ 69,4910 %")
    assert scale == page.locator("#scale").text_content()
    expect(page.locator("#floor")).to_have_text("≥ 69,0991 %")
    expect(page.locator("#budgetResult")).to_contain_text("68,7496 %")
    fits()
    page.click("[data-flip='50']")
    expect(page.locator("#result")).to_have_text("Ventaja de medir solo XY")
    expect(page.locator("#lead")).to_have_text("≥ 0,0191 pp")
    page.click("[data-gap='1']")
    page.click("[data-n='1000000']")
    page.click("#lang")
    expect(page.locator("#result")).to_have_text("XY alone leads")
    page.fill("#minus", "12345")
    link = page.locator("#share").get_attribute("href")
    assert "12345" not in link and "counts" not in link
    page.goto(link)
    for key, value in (("n", "1000000"), ("gap", "1"), ("flip", "50"), ("bound", "score")):
        expect(page.locator(f"[data-{key}='{value}']")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#achieved")).to_have_text("50.0795%")
    expect(page.locator("#burstExample")).to_be_hidden()
    expect(page.locator("#budgetResult")).to_contain_text("does not settle")
    expect(page.locator("#fixedLink")).to_have_attribute("href", re.compile(r"#bursts$"))
    fixed = page.evaluate("""() => ["pp","pm","mp","mm"].map(id =>
                            document.getElementById(id).valueAsNumber)""")
    assert classify(1_000_000, 1, fixed) == (1568600, "B")
    fits()

    if width in (1366, 320):
        # Audit all combinations in one browser call, then check the cutoffs in Python.
        rows = page.evaluate("""() => {
          const out = [], all = k => document.querySelectorAll("[data-" + k + "]");
          for (const n of all("n")) for (const g of all("gap")) {
            n.click(); g.click();
            for (const f of all("flip")) {
              f.click();
              document.querySelector("#cut").click();
              const row = [+n.dataset.n, +g.dataset.gap, +f.dataset.flip,
                ...["plus", "minus"].map(id => document.getElementById(id).valueAsNumber)];
              for (const c of all("bound")) {
                c.click();
                row.push(document.getElementById("result").textContent);
                if (document.documentElement.scrollWidth > innerWidth + 1) throw Error("overflow");
              }
              for (const id of ["pp", "pm", "mp", "mm"]) {
                row.push(document.getElementById(id).valueAsNumber);
              }
              out.push(row);
            }
          }
          return out;
        }""")
        assert len(rows) == 72
        assert sum(row[5] == "Joint measurement leads" for row in rows) == 37
        assert sum(row[6] == "Joint measurement leads" for row in rows) == 54
        assert sum(row[6] == "XY alone leads" for row in rows) == 18
        for n, gap, flip, x, y, _, _, *counts in rows:
            spec = Design(n, gap, flip)
            assert spec.classify(x, y) == "B" and spec.classify(x, y - 1) == "A"
            assert classify(n, gap, counts)[1] == "B"
            counts[2] -= 1
            counts[3] += 1
            assert classify(n, gap, counts)[1] == "A"
    page.goto(url + "?n=0&gap=3&bound=unknown&flip=99")
    expect(page.locator("#lead")).to_have_text("≥ 2.0173 pp")
    fits()


def check_axis(page, width, fits):
    """Check all region changes, independent evidence and offline sharing."""
    page.click("#lang")
    page.click("#axisStudy")
    expect(page.locator("#range")).to_have_text("69,4956 % – 69,5953 %")
    expect(page.locator("#bare")).to_have_text("≤ 68,0738 %")
    expect(page.locator("#decision")).to_contain_text("Elige B")
    expect(page.locator("#degrees")).to_have_value("3,000")
    page.click("#focusBand")
    expect(page.locator("#focusBand")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#slider")).to_have_attribute("min", "3597")
    expect(page.locator("#slider")).to_have_attribute("max", "4113")
    expect(page.locator("#range")).to_have_text("3,769° – 3,941°")
    page.fill("#degrees", "3,85")
    page.press("#degrees", "Enter")
    expect(page.locator("#slider")).to_have_value("3850")
    zoom = page.locator("#share").get_attribute("href")
    assert "zoom=1" in zoom and "mdeg=3850" in zoom
    page.goto(zoom)
    expect(page.locator("#focusBand")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#degrees")).to_have_value("3,850")
    page.click("[data-gap='1']")
    expect(page.locator("#slider")).to_have_value("430")
    expect(page.locator("#range")).to_have_text("0,421° – 0,440°")
    spans = page.locator("[data-gap='1'] .lane").evaluate(
        "(el) => [el.getBoundingClientRect().width,el.children[1].getBoundingClientRect().width]")
    assert abs(spans[0]/3-spans[1]) < 1
    fits()
    page.click("[data-gap='81']")
    page.click("#three")
    expect(page.locator("#focusBand")).to_have_attribute("aria-pressed", "false")
    expect(page.locator("#replayCommand")).to_contain_text("--counts 3320293 3249707 1250293 1179707")
    fits()
    page.click("#zero")
    expect(page.locator("#decision")).to_contain_text("Elige A")
    page.click("[data-stop=win]")
    expect(page.locator("#slider")).to_have_value("3769")
    expect(page.locator("#range")).to_have_text("≥ 68,749560 %")
    page.press("#slider", "ArrowRight")
    expect(page.locator("#range")).to_have_text("3,769° – 3,941°")
    page.click("[data-stop=loss]")
    expect(page.locator("#conclusion")).to_contain_text("Gana")
    page.click("[data-stop=blind]")
    expect(page.locator("#decision")).to_contain_text("Al azar")
    expect(page.locator("#range")).to_have_text("50 %")
    fits()
    page.fill("#degrees", "3.85")
    page.press("#degrees", "Enter")
    expect(page.locator("#command")).to_contain_text("--mdeg 3850")
    page.fill("#pp", "1234567")
    expect(page.locator("#decision")).to_contain_text("Ingresa enteros")
    expect(page.locator("#replayCommand")).to_be_hidden()
    page.click("#lang")
    expect(page.locator("#decision")).to_contain_text("Enter whole counts")
    link = page.locator("#share").get_attribute("href")
    assert "mdeg=3850" in link and "1234567" not in link and "counts" not in link
    page.goto(link)
    expect(page.locator("#conclusion")).to_have_text("Crossing unresolved")
    expect(page.locator("#decision")).to_contain_text("Choose")
    page.click("[data-n='1000000']")
    page.click("[data-gap='1']")
    expect(page.locator("#range")).to_have_text("50%")
    page.click("#three")
    expect(page.locator("#decision")).to_have_text("Fair guess · overlapping sources")
    fits()
    if width in (320, 1366):
        observations = page.evaluate("""() => {
          const output = [];
          for (const n of document.querySelectorAll("[data-n]")) {
            n.click();
            for (const g of document.querySelectorAll("[data-gap]")) {
              g.click();
              for (const stop of ["win","loss","blind"]) {
                document.querySelector("[data-stop="+stop+"]").click();
                output.push(document.body.dataset.result);
                if (document.documentElement.scrollWidth > innerWidth + 1) throw Error("overflow");
              }
            }
          }
          return output;
        }""")
        assert observations == ["win", "loss", "blind"]*18
    page.click("#home")
    expect(page.locator("#wheel")).to_be_visible()
    page.click("#atlasLink")
    expect(page.locator("#rotation")).to_have_attribute("href", "axis.html")
    fits()


def check_pulse(page, width, fits):
    """Compare matched fidelities, inspect every box and replay two acquisition rules."""
    page.click("#pulses")
    expect(page.locator("#angle")).to_have_text("0.002°")
    expect(page.locator("#turn .caption span")).to_have_text("69.4892% – 69.5875%")
    expect(page.locator("#tilt .caption span")).to_have_text("68.4523% – 68.6405%")
    expect(page.locator("#tilt")).to_have_attribute("data-status", "loss")
    expect(page.locator("#balanced")).to_have_text("≥ 68.9475%")
    expect(page.locator("#special")).to_contain_text("68.3943%")
    expect(page.locator("#matrix button")).to_have_count(88)
    fits()
    page.press("#level", "ArrowLeft")
    expect(page.locator("#tilt")).to_have_attribute("data-status", "open")
    page.press("#level", "Home")
    expect(page.locator("#tilt")).to_have_attribute("data-status", "win")
    turn, tilt = [page.locator("#"+key+" .track i").bounding_box() for key in ("turn", "tilt")]
    assert turn["width"] == tilt["width"] > 5 and turn["x"] == tilt["x"]
    page.press("#level", "End")
    page.click("#lang")
    expect(page.locator("#angle")).to_have_text("0,003°")
    expect(page.locator(".instruments [aria-current]")).to_have_text("Pulso")
    expect(page.locator(".instruments a").first).to_have_attribute("href", "atlas.html?lang=es")
    expect(page.locator("#probability")).to_contain_text("50,0317 %")
    # A space before the percent sign in Spanish must not split a tick label.
    assert page.locator(".scale").evaluate("""el => {
      const rows = Array.from(el.children).filter(t => getComputedStyle(t).visibility !== "hidden");
      let right = -Infinity;
      return rows.every(t => {
        const range = document.createRange();
        range.selectNodeContents(t);
        const rect = range.getBoundingClientRect();
        const ok = rect.height <= parseFloat(getComputedStyle(t).lineHeight)+1 && rect.left > right;
        right = rect.right;
        return ok;
      });
    }"""), width
    page.click("#counterPanel summary")
    expect(page.locator("#decision")).to_contain_text("A · Puntaje 7050000")
    page.fill("#pp", "3320270")
    page.fill("#pm", "3249730")
    expect(page.locator("#decision")).to_contain_text("A · Puntaje 7051080")
    page.click("#equal")
    expect(page.locator("#decision")).to_contain_text("B · Puntaje 7051080")
    expect(page.locator("#replay")).to_contain_text("--fair --counts 3320270")
    page.fill("#pp", "3e6")
    expect(page.locator("#decision")).to_contain_text("Ingresa cuatro conteos")
    expect(page.locator("#replay")).to_be_hidden()
    page.click("#reset")
    page.click('[data-cell="3000-250"]')
    page.keyboard.press("ArrowDown")
    expect(page.locator("#finding")).to_have_text("Sin resolver")
    expect(page.locator('[data-cell="3000-500"]')).to_be_focused()
    expect(page.locator("#command")).to_contain_text("--rotation-mdeg 3000 --phase-udeg 500")
    fits()
    page.click('[data-cell="0-2000"]')
    expect(page.locator("#finding")).to_have_text("Gana XY ideal")
    link = page.locator("#share").get_attribute("href")
    assert "match=3000" in link and "g=2000" in link and "coin=fair" in link
    assert "3320" not in link and "counts" not in link
    page.goto(link)
    expect(page.locator("#policy")).to_have_text("≤ 68,6405 %")
    expect(page.locator("#equal")).to_have_attribute("aria-pressed", "true")
    if width in (320, 1366):
        statuses = page.evaluate("""() => Array.from(document.querySelectorAll("[data-cell]"), b => {
          b.click();
          if (document.documentElement.scrollWidth > innerWidth+1) throw Error("overflow");
          if (b.getAttribute("aria-pressed") !== "true") throw Error("missing selection");
          return document.getElementById("reading").dataset.status;
        })""")
        assert [statuses.count(key) for key in ("win", "open", "loss")] == [21, 43, 24]
    page.click("#analyzer")
    page.click("#pulses")
    expect(page.locator("#finding")).to_have_text("Ventaja conjunta")
    fits()
    page.goto(URL.replace("atlas.html", "pulse.html?match=-1&g=2001&d=5001"))
    expect(page.locator("#angle")).to_have_text("0.002°")
    expect(page.locator("#command")).to_contain_text("--rotation-mdeg 3000 --phase-udeg 0")
    fits()


if __name__ == "__main__":
    with sync_playwright() as pw:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        browser = pw.chromium.launch(executable_path=chrome)
        for width in (1366, 820, 390, 320):
            check(browser, width)
        browser.close()
