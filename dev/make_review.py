# dev/make_review.py — make the review of a run that has ALREADY happened. DEV ONLY.
#
#   python3 dev/make_review.py                   the latest run in the trace
#   python3 dev/make_review.py 20261116-182753   that run
#   python3 dev/make_review.py 20261116-182753 12   that run, first 12 screenshots
#
# Since S28 (stage 0.4) a run writes its own review:  python3 run.py MODEL 5 --review
# This tool is for a run made WITHOUT that word. It calls the same writer
# (harness/review_write.py), so the review, the ids and the copies (demo/<run id>/) are the
# same as a --review run's, and apply.py and the app's calls work on them.
# It also writes ui/review_data.js, so the page shows a real run when opened by double-click.
# SAFETY: refuses unless the synthetic set is loaded. Real screenshots never go on a page.
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from harness import records, review_write, trace  # noqa: E402

OUT = ROOT / "ui" / "review_data.js"


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else trace.latest_run()[0]
    count = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if run_id is None:
        sys.exit("Stopped, nothing written: there is no trace yet.")
    try:
        review = review_write.write(run_id, count)
    except review_write.Problem as problem:
        sys.exit("Stopped, nothing written: " + str(problem) + ".")
    # The page shows the image only for open items, and for locked ones only after "Show me".
    previews = {i["id"]: {"img": "../demo/" + run_id + "/" + i["file"], "label": i["file"]}
                for i in review["items"]}
    models = str(review["models"]["zippy"]) + " / " + str(review["models"]["pip"])
    OUT.write_text(
        "// review_data.js — WRITTEN BY dev/make_review.py. Do not edit by hand.\n"
        "// Real answers from run " + run_id + " (Zippy / Pip: " + models + "), synthetic screenshots.\n"
        "var REVIEW_SOURCE = \"Real run · synthetic screenshots\";\n"
        "var SAMPLE_REVIEW = " + json.dumps(review, indent=1, ensure_ascii=False) + ";\n"
        "var SAMPLE_PREVIEWS = " + json.dumps(previews, indent=1, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    counts = review["counts"]
    print("Wrote ui/review_data.js from run", run_id + ":", counts["total"], "items,",
          counts["open"], "open,", counts["locked"], "locked,", counts["copies"], "copies.")
    print("Copies in demo/" + run_id + "/. review.json is in " + records.where_words("demo/") + ".")
    print("Open ui/index.html in your browser (double-click it).")


if __name__ == "__main__":
    main()
