"""Run local-file tests in Chrome with a network request guard."""
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate import replay  # noqa: E402

URL = (ROOT / "docs/index.html").as_uri()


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

    page.goto(URL)
    expect(page.locator("#margin")).to_have_text("−0.00800")
    expect(page.locator("#estimate")).to_have_text("+0.02557")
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
    page.close()
    print("Offline interaction and CSV replay OK at", width)


if __name__ == "__main__":
    with sync_playwright() as pw:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        browser = pw.chromium.launch(executable_path=chrome)
        for width in (1366, 820, 390, 320):
            check(browser, width)
        browser.close()
