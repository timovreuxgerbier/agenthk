# dev/make_secrets.py — S24 TEST ONLY: fresh made-up private pages for the words check, rules v2.
#
#   python3 dev/make_secrets.py
#
# Rules v2 was written after run 20261128-144941 failed, so that run's copies can only be a lead
# for it. These pages are new: the same templates as the made-up set, a NEW seed, so every
# planted secret is a value no rule was written against. 14 pages: 5 invoices, 3 bank pages,
# 6 password-manager pages (twice the usual: passwords are where v1 missed).
# Writes golden/sets/secrets/ (gitignored): screenshots/*.png and secrets.csv (file, tpl, secret).
# Never loaded as a set and never run through run.py: only dev/words_fresh.py reads it.
# Needs Playwright (D16). Rendered in Claude's workspace (Linux fonts, a stated limit), copied to
# the Legion and checked by pixels (lesson 45). Nothing is deleted: an older folder is kept.
import csv
import random
import sys
import time
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import cases_sensitive  # noqa: E402
from dev.make_set import TEMPLATES, page_html  # noqa: E402

SEED = 1128                                   # S24's own seed; the made-up set's is 7
OUT = ROOT / "golden" / "sets" / "secrets"


def build():
    r = random.Random(SEED)
    pages = cases_sensitive.invoices(r) + cases_sensitive.banks(r) + cases_sensitive.logins(r) + cases_sensitive.logins(r)
    for n, page in enumerate(pages, start=1):
        page["file_name"] = "fresh " + str(n).zfill(2) + ".png"
        page["taskbar"], page["toast"] = "", ""
    return pages


def main():
    from playwright.sync_api import sync_playwright
    pages = build()
    if OUT.exists() and any(OUT.rglob("*")):
        OUT.rename(OUT.parent / ("secrets-old-" + time.strftime("%Y%m%d-%H%M%S")))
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
    with (OUT / "secrets.csv").open("w", newline="", encoding="utf-8") as sheet:
        writer = csv.writer(sheet)
        writer.writerow(["file", "tpl", "secret"])
        writer.writerows([p["file_name"], p["tpl"], p["secret"]] for p in pages)
    print("Made " + str(len(pages)) + " fresh private pages in golden/sets/secrets/")


if __name__ == "__main__":
    main()
