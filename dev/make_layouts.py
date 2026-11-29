# dev/make_layouts.py — S25 TEST ONLY: draws the new-layout pages for the words check, rules v3.
#
#   python3 dev/make_layouts.py        the S25 pages (rules v3), seed 1129
#   python3 dev/make_layouts.py v4     S26: the pages for rules v4 (dev/layouts_v4.py), seed 1201
#
# Pages from dev/layouts_cases.py (written after rules v3 was frozen). Writes golden/sets/layouts/
# (gitignored): screenshots/*.png and layouts.csv (file, group, pair, secret, note). Never loaded
# as a set and never run through run.py: only dev/words_layouts.py reads it.
# Needs Playwright (D16). Nothing is deleted: an older folder is kept under a dated name.
import csv
import sys
import time
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import layouts_cases, layouts_v4  # noqa: E402
from dev.make_set import TEMPLATES, page_html  # noqa: E402

OUT = ROOT / "golden" / "sets" / "layouts"


def main(which):
    from playwright.sync_api import sync_playwright
    pages = layouts_v4.build() if which == "v4" else layouts_cases.build()
    about = "dev/layouts_v4.py, seed 1201" if which == "v4" else "dev/layouts_cases.py, seed 1129"
    if OUT.exists() and any(OUT.rglob("*")):
        OUT.rename(OUT.parent / ("layouts-old-" + time.strftime("%Y%m%d-%H%M%S")))
    (OUT / "screenshots").mkdir(parents=True, exist_ok=True)
    css = (TEMPLATES / "base.css").read_text(encoding="utf-8")
    frame = Template((TEMPLATES / "frame.html").read_text(encoding="utf-8"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page()
        for page in pages:
            tab.set_viewport_size({"width": page["size"][0], "height": page["size"][1]})
            tab.set_content(page_html(page, css, frame))
            tab.screenshot(path=str(OUT / "screenshots" / page["file_name"]))
        browser.close()
    with (OUT / "layouts.csv").open("w", newline="", encoding="utf-8") as sheet:
        writer = csv.writer(sheet)
        writer.writerow(["file", "group", "pair", "secret", "note"])
        writer.writerows([p["file_name"], p["group"], p["pair"], p["secret"], p["note"]] for p in pages)
    (OUT / "about.txt").write_text(about + "\n", encoding="utf-8")
    print("Made " + str(len(pages)) + " pages in golden/sets/layouts/")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
