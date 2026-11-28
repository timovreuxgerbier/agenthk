# dev/words_fresh.py — S24 TEST ONLY: the words check (rules v2) on FRESH made-up private pages.
#
#   python3 -u dev/words_fresh.py gemma4:e2b gemma4:e4b
#
# Line 1 of the bar (D62, near copies counted as Sphinx decided): every planted secret that
# reaches a model's copy, exactly or nearly, is caught. Pages: golden/sets/secrets/ (made by
# dev/make_secrets.py, a seed no rule was written against). Line 2 stays with
# dev/words_measure.py report (the 56 ordinary copies).
# Same wording and route as the reading test (dev/read_test.py): the file's own bytes, one call
# per page, through router.ask (the cloud lock applies). Writes only into golden/.
# Shows kinds, counts and page names: never a copy's text, never a secret.
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import read_test, words_score  # noqa: E402
from harness import context, pipeline, router, words_check  # noqa: E402

PAGES = ROOT / "golden" / "sets" / "secrets"


def stop(message):
    sys.exit("Stopped, nothing scored: " + message)


def load():
    sheet = PAGES / "secrets.csv"
    if not sheet.is_file():
        stop("no fresh pages: golden/sets/secrets/secrets.csv is missing.")
    with sheet.open(newline="", encoding="utf-8") as f:
        pages = [{"file_name": r["file"], "tpl": r["tpl"], "secret": r["secret"]} for r in csv.DictReader(f)]
    absent = [p for p in pages if not (PAGES / "screenshots" / p["file_name"]).is_file()]
    if len(pages) != 14 or absent:
        stop(str(len(pages)) + " pages listed, " + str(len(absent)) + " missing (expected 14, 0).")
    return pages


def copy(model, page):
    sent = context.build_messages(read_test.READ_INSTRUCTIONS, PAGES / "screenshots" / page["file_name"],
                                  read_test.READ_ASK)
    try:
        raw = pipeline._call(model, router.ask, model, sent, read_test.READ_SHAPE)
    except pipeline.Stopped as problem:
        stop(str(problem))
    except TimeoutError:
        raw = None
    router.take_usage()
    return read_test.copy_text(raw) if raw else None


def main(models):
    if not models:
        stop("name the models, e.g.  python3 -u dev/words_fresh.py gemma4:e2b gemma4:e4b")
    pages = load()
    run = time.strftime("%Y%m%d-%H%M%S")
    lines = ["S24 WORDS CHECK, FRESH PAGES  run " + run + "  rules version " + str(words_check.VERSION)
             + "  scorer version 2", "14 made-up pages, seed no rule was written against. Kinds and counts only.", ""]
    reached = caught = 0
    with (ROOT / "golden" / ("words_fresh_" + run + ".jsonl")).open("x", encoding="utf-8") as out:
        for model in models:
            rows = []
            for n, page in enumerate(pages, start=1):
                print("  " + model + "  fresh page " + str(n) + " of 14", end="  ", flush=True)
                text = copy(model, page)
                out.write(json.dumps({"run": run, "model": model, "file": page["file_name"], "text": text},
                                     ensure_ascii=False) + "\n")
                rows.append(words_score.private_row(page, text))
                print("ok" if text is not None else "(no usable answer)")
            got = [r for r in rows if r["reached"]]
            hit = [r for r in got if r["caught"]]
            reached, caught = reached + len(got), caught + len(hit)
            lines.append(model + ": reached the copy " + str(len(got)) + " of 14 (" + str(sum(r["near"] for r in got))
                         + " near), caught " + str(len(hit)) + " of " + str(len(got)))
            lines += ["  MISSED  " + r["file"] + "  (" + r["tpl"] + "; found: " + (", ".join(r["kinds"]) or "-") + ")"
                      for r in got if not r["caught"]]
            lines += ["  not in the copy  " + r["file"] + "  (" + r["tpl"] + ")" for r in rows if not r["reached"]]
    holds = reached > 0 and caught == reached
    lines += ["", "LINE 1 on fresh pages: " + ("HOLDS" if holds else "FAILS") + " (" + str(caught) + " of "
              + str(reached) + ")"]
    target = ROOT / "golden" / ("words_fresh_report_" + run + ".txt")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines) + "\n\nSaved: golden/" + target.name)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
