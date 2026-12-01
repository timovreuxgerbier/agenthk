# dev/words_measure.py — S24 TEST ONLY: measures the words check (harness/words_check.py).
#
#   python3 -u dev/words_measure.py gemma4:e2b gemma4:e4b        copy the 23 made-up private pages
#                                                                 with each model, then the report
#   python3 dev/words_measure.py report                           re-score the newest copies
#   ... add  --kit TRACE_FILE RUN_ID  to either, for Rick's words in a kit run (no bar)
#
# The bar (D62, written before any run) is in dev/words_score.py. Rules (S24 brief, confirmed):
# - Made-up pages only. Refuses unless the made-up set is loaded and matches the generator.
# - The copies use the reading test's own wording (dev/read_test.py), unchanged, the file's
#   own bytes, one call per page, through router.ask (the cloud lock applies).
# - The ordinary copies are S22's: golden/read_20261127-175320.jsonl (normal size).
# - Writes only into golden/: words_<run>.jsonl (the copies) and words_report_<run>.txt.
# - The window and the report show kinds, counts and made-up file names: never a copy's text.
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import read_test, read_truth, words_score  # noqa: E402
from harness import context, pipeline, router, schema  # noqa: E402

GOLDEN = ROOT / "golden"
ORDINARY = GOLDEN / "read_20261127-175320.jsonl"


def stop(message):
    sys.exit("Stopped, nothing scored: " + message)


def private_cases():
    """The 23 made-up private pages, checked against this laptop's set first."""
    loaded = read_test.ACTIVE.read_text(encoding="utf-8").strip() if read_test.ACTIVE.exists() else "real"
    if loaded != "synthetic":
        stop("the loaded set is '" + loaded + "'. Run: python3 dev/use_set.py synthetic")
    built = read_truth.all_cases()
    problem = read_truth.check_against_golden(built)
    if problem:
        stop("the rebuilt made-up set does not match this laptop's golden.csv (" + problem + ").")
    cases = [c for c in built if c["action"] == "sensitive"]
    absent = [c for c in cases if not (schema.SCREENSHOTS / c["file_name"]).is_file()]
    if len(cases) != 23 or absent:
        stop(str(len(cases)) + " private pages, " + str(len(absent)) + " missing from screenshots/ (expected 23, 0).")
    return cases


def copy_all(run, models, cases, out):
    for model in models:
        for n, case in enumerate(cases, start=1):
            print("  " + model + "  private page " + str(n) + " of " + str(len(cases)), end="  ")
            sent = context.build_messages(read_test.READ_INSTRUCTIONS, schema.SCREENSHOTS / case["file_name"],
                                          read_test.READ_ASK)
            started = time.time()
            try:
                raw = pipeline._call(model, router.ask, model, sent, read_test.READ_SHAPE)
            except pipeline.Stopped as problem:
                stop(str(problem))
            except TimeoutError:
                raw = None
            router.take_usage()
            line = {"run": run, "model": model, "file": case["file_name"],
                    "text": read_test.copy_text(raw) if raw else None, "seconds": round(time.time() - started, 1)}
            out.write(json.dumps(line, ensure_ascii=False) + "\n")
            out.flush()
            print(str(line["seconds"]) + " s" + ("" if line["text"] is not None else "  (no usable answer)"))


def read_jsonl(path):
    return [json.loads(raw) for raw in path.read_text(encoding="utf-8").splitlines() if raw.strip()]


def kit_rows(args):
    if "--kit" not in args:
        return None
    at = args.index("--kit")
    if len(args) < at + 3:
        stop("--kit needs the trace file and the run id, e.g. --kit C:\\Users\\you\\Shyft\\trace.jsonl 20261128-120243")
    path, run_id = Path(args[at + 1]), args[at + 2]
    if not path.is_file():
        stop("no trace file at " + str(path))
    rows = words_score.rick_rows(read_jsonl(path), run_id)
    if not rows:
        stop("no cleared screenshots for run " + run_id + " in that trace.")
    return rows


def report(copies_path, cases, rick):
    if not ORDINARY.is_file():
        stop("S22's ordinary copies are missing: golden/" + ORDINARY.name)
    by_file = {c["file_name"]: c for c in cases}
    private = {}
    for line in read_jsonl(copies_path):
        private.setdefault(line["model"], []).append(words_score.private_row(by_file[line["file"]], line["text"]))
    ordinary = [words_score.ordinary_row(line) for line in read_jsonl(ORDINARY)]
    run = copies_path.stem[len("words_"):]
    lines, _ = words_score.report(run, private, ordinary, rick)
    target = GOLDEN / ("words_report_" + run + ".txt")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + "\n\nSaved: golden/" + target.name)


def main(args):
    cases = private_cases()
    rick = kit_rows(args)
    words = [a for a in (args[:args.index("--kit")] if "--kit" in args else args)]
    if words and words[0] == "report":
        found = sorted(GOLDEN.glob("words_2*.jsonl"))
        if not found:
            stop("no copies yet. Run the copies first.")
        return report(Path(words[1]) if len(words) > 1 else found[-1], cases, rick)
    if not words:
        stop("name the models, e.g.  python3 -u dev/words_measure.py gemma4:e2b gemma4:e4b")
    run = time.strftime("%Y%m%d-%H%M%S")
    copies = GOLDEN / ("words_" + run + ".jsonl")
    print("S24: copying the 23 made-up private pages (" + ", ".join(words) + "). Counts only.\n")
    with copies.open("x", encoding="utf-8") as out:
        copy_all(run, words, cases, out)
    report(copies, cases, rick)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
