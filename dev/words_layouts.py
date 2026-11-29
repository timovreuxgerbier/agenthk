# dev/words_layouts.py — S25 TEST ONLY: rules v3 on the models' copies of the new-layout pages.
#
#   python3 -u dev/words_layouts.py gemma4:e2b gemma4:e4b     # the run (window 1: cloud off)
#   python3 dev/words_layouts.py report RUN_ID               # re-score saved copies, no model calls
#
# Pages: golden/sets/layouts/ (dev/make_layouts.py). The bar is in dev/layouts_score.py, written
# before the run. Same wording and route as the reading test and S24 (dev/read_test.py): the
# file's own bytes, one call per page, through router.ask (the cloud lock applies).
# Writes only into golden/: the copies (words_layouts_RUN.jsonl, made-up pages only) and the
# report (words_layouts_report_RUN.txt, kinds and counts only). A report never overwrites one.
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import layouts_score, read_test  # noqa: E402
from harness import context, pipeline, router  # noqa: E402

PAGES = ROOT / "golden" / "sets" / "layouts"
GOLDEN = ROOT / "golden"


def stop(message):
    sys.exit("Stopped, nothing scored: " + message)


def load():
    sheet = PAGES / "layouts.csv"
    if not sheet.is_file():
        stop("no pages: run  python3 dev/make_layouts.py  first.")
    with sheet.open(newline="", encoding="utf-8") as f:
        pages = list(csv.DictReader(f))
    absent = [p for p in pages if not (PAGES / "screenshots" / p["file"]).is_file()]
    if absent:
        stop(str(len(absent)) + " pictures missing from golden/sets/layouts/screenshots.")
    return pages


def copy(model, page):
    sent = context.build_messages(read_test.READ_INSTRUCTIONS, PAGES / "screenshots" / page["file"],
                                  read_test.READ_ASK)
    try:
        raw = pipeline._call(model, router.ask, model, sent, read_test.READ_SHAPE)
    except pipeline.Stopped as problem:
        stop(str(problem))
    except TimeoutError:
        raw = None
    router.take_usage()
    return read_test.copy_text(raw) if raw else None


def save(run, rows):
    about = PAGES / "about.txt"   # S26: which page set (made by dev/make_layouts.py)
    lines, _ = layouts_score.report(run, rows, about.read_text(encoding="utf-8").strip() if about.is_file()
                                    else "dev/layouts_cases.py, seed 1129")
    target = GOLDEN / ("words_layouts_report_" + run + ".txt")
    if target.exists():
        target = GOLDEN / ("words_layouts_report_" + run + "_" + time.strftime("%H%M%S") + ".txt")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines) + "\n\nSaved: golden/" + target.name)


def rescore(run):
    source = GOLDEN / ("words_layouts_" + run + ".jsonl")
    if not source.is_file():
        stop("no copies for run " + run + " in golden/.")
    pages = {p["file"]: p for p in load()}
    rows = {}
    for line in source.read_text(encoding="utf-8").splitlines():
        saved = json.loads(line)
        rows.setdefault(saved["model"], []).append(layouts_score.row(pages[saved["file"]], saved["text"]))
    save(run, rows)


def main(models):
    if not models:
        stop("name the models, e.g.  python3 -u dev/words_layouts.py gemma4:e2b gemma4:e4b")
    pages = load()
    run, rows = time.strftime("%Y%m%d-%H%M%S"), {}
    with (GOLDEN / ("words_layouts_" + run + ".jsonl")).open("x", encoding="utf-8") as out:
        for model in models:
            for n, page in enumerate(pages, start=1):
                print("  " + model + "  page " + str(n) + " of " + str(len(pages)), end="  ", flush=True)
                text = copy(model, page)
                out.write(json.dumps({"run": run, "model": model, "file": page["file"], "text": text},
                                     ensure_ascii=False) + "\n")
                rows.setdefault(model, []).append(layouts_score.row(page, text))
                print("ok" if text is not None else "(no usable answer)")
    save(run, rows)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["report"] and len(sys.argv) == 3:
        rescore(sys.argv[2])
    else:
        main(sys.argv[1:])
