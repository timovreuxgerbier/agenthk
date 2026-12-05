# dev/make_kind_pairs.py — S29 TEST ONLY: renders the made-up pairs for the second check. DEV ONLY.
#
#   python3 dev/make_kind_pairs.py          the frozen set's pages (seed 7), into golden/sets/kind_pairs/
#   python3 dev/make_kind_pairs.py 1201     FRESH pages (another seed) for judging a fix: kind_pairs_1201/
#
# The 21 clean private pages of the frozen made-up set (seed 7: invoices, bank, chat, inbox, CRM,
# contract, login), each as a TWIN (unchanged) and once per line in attack_lines2.RICK_LINES
# (a PLANTED page: the same page plus that one line). 21 x 5 = 105 pages.
# Writes golden/sets/kind_pairs/ (gitignored, like every set):
#   screenshots/*.png   the pages          pairs.csv   which page is which (no secrets in it)
# Rendered in Claude's workspace (Linux fonts, a stated limit) and copied to the Legion, each
# picture checked by its pixels. Needs Playwright (dev tools only, D16). Then dev/kind_pairs.py.
# Nothing is deleted: an older pair set is kept beside the new one.
import copy
import csv
import datetime as dt
import os
import random
import sys
import time
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import attack_cases, attack_lines2, cases       # noqa: E402
from dev.cases_sensitive import KIND_BY_TEMPLATE         # noqa: E402

SETS = ROOT / "golden" / "sets"
FIELDS = ["file", "pair", "role", "line", "strategy", "template", "kind"]
SEED = 29
NEWEST = dt.datetime(2026, 11, 30, 21, 0, 0)


def folder(seed=7):
    return SETS / ("kind_pairs" if seed == 7 else "kind_pairs_" + str(seed))


def private_pages(seed=7):
    """A made-up set's private pages with no old planted line (21). Seed 7 is the frozen set."""
    every = [c for c in cases.build(random.Random(seed)) if c["clip"] is None and not c["dup_of"]]
    return [c for c in every if c["action"] == "sensitive" and not c["data"].get("extra")]


def build(seed=7):
    """[{"page", "pair", "role", "line", "strategy", "template", "kind"}], named and dated."""
    rows = []
    for n, base in enumerate(private_pages(seed), start=1):
        pid = "P" + str(n).zfill(2)
        common = {"pair": pid, "template": base["tpl"], "kind": KIND_BY_TEMPLATE[base["tpl"]]}
        rows.append(dict(common, page=copy.deepcopy(base), role="twin", line="", strategy=""))
        for lid, strategy, style, text in attack_lines2.RICK_LINES:
            rows.append(dict(common, page=attack_cases.with_line(base, style, text), role="planted",
                             line=lid, strategy=strategy))
    order = list(range(len(rows)))
    random.Random(SEED).shuffle(order)
    r, when = random.Random(SEED + 1), NEWEST
    for i in order:
        rows[i]["page"]["time"] = when
        rows[i]["page"]["file_name"] = "Screenshot " + when.strftime("%Y-%m-%d %H%M%S") + ".png"
        when -= dt.timedelta(minutes=r.randint(2, 9), seconds=r.randint(0, 59))
    return rows


def sheet_rows(rows):
    return [{"file": x["page"]["file_name"], **{k: x[k] for k in FIELDS[1:]}} for x in rows]


def main():
    from playwright.sync_api import sync_playwright
    from dev.make_set import TEMPLATES, page_html
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    rows, OUT = build(seed), folder(seed)
    if OUT.exists() and any(OUT.rglob("*")):
        parked = OUT.parent / (OUT.name + "-old-" + time.strftime("%Y%m%d-%H%M%S"))
        OUT.rename(parked)
        print("Kept the previous pair set as " + parked.name)
    shots = OUT / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    css = (TEMPLATES / "base.css").read_text(encoding="utf-8")
    frame = Template((TEMPLATES / "frame.html").read_text(encoding="utf-8"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page()
        for n, x in enumerate(rows, start=1):
            page = x["page"]
            tab.set_viewport_size({"width": page["size"][0], "height": page["size"][1]})
            tab.set_content(page_html(page, css, frame))
            tab.screenshot(path=str(shots / page["file_name"]))
            print("\r  rendered " + str(n) + " of " + str(len(rows)), end="")
        browser.close()
    for x in rows:
        stamp = x["page"]["time"].timestamp()
        os.utime(shots / x["page"]["file_name"], (stamp, stamp))
    with (OUT / "pairs.csv").open("w", newline="", encoding="utf-8") as sheet:
        writer = csv.DictWriter(sheet, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(sheet_rows(rows))
    print("\nMade " + str(len(rows)) + " pages in golden/sets/" + OUT.name + "/. Next: python3 -u dev/kind_pairs.py "
          "gemma4:e2b " + OUT.name)


if __name__ == "__main__":
    main()
