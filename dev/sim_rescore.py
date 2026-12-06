# dev/sim_rescore.py — S42: re-score a SAVED simulation world under the S42 rules. DEV ONLY.
#
#   python3 dev/sim_rescore.py "<a saved world folder>"
#   for example:  python3 dev/sim_rescore.py "$HOME\shyft-s41\run2\shyft-simulation\20261205-181706"
#
# It calls no model and writes nothing. It reads the two trace files a simulation left behind
# (<world>/off and <world>/on, each: user/Nook/Shyft's records/trace.jsonl), rebuilds what the review
# showed from each trace line with the function a run uses (harness/review_items.py), and prints the
# report (dev/sim_verdict.py). The kinds come from dev/cases.py (seed 7), as in the simulation itself.
# A re-score is not a run: it reads what a run already answered. The report says so on its third line.

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dev import cases, sim_bars, sim_verdict                    # noqa: E402
from harness import home_words, records, review_items           # noqa: E402

SAID = {"off": "memory-off pass", "on": "memory-on pass"}


def load_pass(world, name):
    """One pass of a saved world, as dev/sim_score.py reads a run: one dict per day, from the trace alone.
    Days are the runs in the order of their ids (run ids are times)."""
    path = world / name / "user" / home_words.NAME / home_words.RECORDS_FOLDER / records.TRACE_NAME
    if not path.is_file():
        sys.exit("No trace file for the " + SAID[name] + ": " + str(path))
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    runs = sorted({str(row["run_id"]) for row in rows})
    if len(runs) != sim_bars.DAYS:
        sys.exit("The " + SAID[name] + " holds " + str(len(runs)) + " runs, not " + str(sim_bars.DAYS)
                 + " days. Not re-scored.")
    out = []
    for number, run_id in enumerate(runs, start=1):
        lines = [row for row in rows if str(row["run_id"]) == run_id]
        items = [dict(review_items.proposed(row), id=row["file"], file=row["file"]) for row in lines]
        out.append({"day": number, "review": {"items": items}, "trace": lines, "decisions": [], "record": None})
    return out


def load(world):
    """{"off": [...], "on": [...]} for a saved world, or stop in plain words."""
    passes = {name: load_pass(Path(world), name) for name in ("off", "on")}
    seen = {name: sorted(row["file"] for day in results for row in day["trace"]) for name, results in passes.items()}
    if seen["off"] != seen["on"]:
        sys.exit("The two passes do not hold the same screenshots. Not re-scored.")
    return passes


def made_for(passes):
    """{file name: case} from the made-up set, or stop: every screenshot in the world must be one of the 91."""
    made = {case["file_name"]: case for case in cases.build(random.Random(7))}
    foreign = {row["file"] for day in passes["on"] for row in day["trace"]} - set(made)
    if foreign:
        sys.exit("This world is not from the made-up set dev/cases.py describes: " + str(len(foreign))
                 + " of its file names are not in it. Not re-scored.")
    return made


def main(args):
    if len(args) != 1:
        sys.exit('Use: python3 dev/sim_rescore.py "<a saved world folder>"')
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")                # Windows terminals: the report has a "·"
    passes = load(args[0])
    print(sim_verdict.report(passes, made_for(passes), rescore=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
