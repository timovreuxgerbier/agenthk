# dev/simulate_learning.py — S41 (C, D116): a simulation of Shyft learning one made-up person. DEV ONLY.
#
#   python3 dev/simulate_learning.py "<the made-up set folder>" gemma4:e2b gemma4:e4b
#   python3 dev/simulate_learning.py "<the made-up set folder>" --stand-in      (no models: a rehearsal)
#
# The set folder holds screenshots/ (the 91) and golden.csv, as dev/make_set.py writes them. It is only
# read. Everything else happens in a made-up world of its own, BESIDE the code folder (shyft-simulation/
# <time>/: Nook is never made inside Shyft's code folder, home.py rule 5), with its own Nook and its own
# door: never your Nook, your records, screenshots/ or demo/. Nothing is deleted.
#
# What it does: the 91, oldest first, in 7 "days" of 13. Each day: the 13 land in the door, Shyft runs
# on them exactly as a door run does (run.py's propose, --review), the made-up person decides every item
# (dev/sim_person.py), and Apply writes real receipts. Two passes over the same days: memory OFF, then
# memory ON from empty. Then dev/sim_score.py counts, checks the bars (dev/sim_bars.py), and writes the
# report. Labelled a simulation: a script is more consistent than a person; the curve is the best case.
# S42: the report ends with the S42 rules (dev/sim_verdict.py): the verdict that counts, read name by name.
# S41's own report is printed first, as S41 wrote it, for the record.

import csv
import io
import json
import os
import random
import shutil
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run                                                      # noqa: E402
from dev import cases, sim_bars, sim_person, sim_score, sim_verdict   # noqa: E402
from harness import app_calls, door, home, memory, records, schema, sync_check, trace   # noqa: E402


def check_set(folder):
    """{file name: case} for the 91, or exit: the set must be the one dev/cases.py (seed 7) describes."""
    made = {c["file_name"]: c for c in cases.build(random.Random(7))}
    shots = folder / "screenshots"
    found = {p.name for p in shots.glob("*.png")} if shots.is_dir() else set()
    if found != set(made):
        sys.exit("This isn't the made-up set dev/cases.py describes: " + str(len(found)) + " files, "
                 + str(len(set(made) - found)) + " missing, " + str(len(found - set(made))) + " extra.")
    with (folder / "golden.csv").open(encoding="utf-8") as sheet:
        wrong = [row["file"] for row in csv.DictReader(sheet) if made[row["file"]]["action"] != row["expected_action"]]
    if wrong:
        sys.exit("golden.csv disagrees with dev/cases.py on " + str(len(wrong)) + " file(s). Stopped.")
    return made


def days(made):
    oldest = sorted(made.values(), key=lambda c: c["time"])
    return [oldest[n:n + sim_bars.PER_DAY] for n in range(0, len(oldest), sim_bars.PER_DAY)]


def world_patches(world, learning):
    user, note = world / "user", world / "hidden" / "home.json"
    user.mkdir(parents=True)
    return [mock.patch.dict(os.environ, {"SHYFT_HOME_NOTE": str(note)}),
            mock.patch.object(schema, "TRACE", world / "no-old-trace.jsonl"),
            mock.patch.object(schema, "SCREENSHOTS", world / "no-screenshots"),
            mock.patch.object(records, "OLD_REVIEW", world / "no-demo" / "review.json"),
            mock.patch.object(schema, "MAX_FILES_PER_RUN", sim_bars.PER_DAY),
            mock.patch.object(schema, "MAX_CALLS_PER_RUN", 3 * sim_bars.PER_DAY + 1),
            mock.patch.object(schema, "MAX_RUN_SECONDS", 3 * 3600),
            mock.patch.object(memory, "LEARNING_ON", learning),
            mock.patch.object(run.where_check, "report", lambda places: None)]


def one_pass(name, out, set_folder, made, rick, zippy):
    """Seven days in a world of its own. Returns one dict per day: the review, her decisions, the trace."""
    world, results = out / name, []
    patches = world_patches(world, name == "on")
    for patch in patches:
        patch.start()
    try:
        log = io.StringIO()
        with redirect_stdout(log):
            made_home, said = home.make(user=world / "user", check=lambda folder: (sync_check.NO_SIGN, None))
            door.make()
        if not made_home or door.folder() is None:
            raise SystemExit("The made-up world's Nook could not be made: " + " ".join(said))
        for number, day in enumerate(days(made), start=1):
            for case in day:
                shutil.copy2(set_folder / "screenshots" / case["file_name"], door.folder() / case["file_name"])
            with redirect_stdout(log):
                ended = run.propose(rick, sim_bars.PER_DAY, zippy_model=zippy, review=True)
            if ended != 0:
                raise SystemExit(name + " pass, day " + str(number) + ": the run did not finish (" + str(ended)
                                 + "). Its lines are in " + str(world / "run_lines.txt"))
            review = json.loads(records.review_to_read().read_text(encoding="utf-8"))
            made_now = []
            for item in review["items"]:
                action, new_name = sim_person.decide(item, made[item["file"]]["tpl"])
                made_now.append({"id": item["id"], "decision": "approve", "action": action, "new_name": new_name})
            with redirect_stdout(log):
                answer = app_calls.apply_decisions({"contract": "0.2", "run_id": review["run_id"], "decisions": made_now})
            results.append({"day": number, "review": review, "decisions": made_now, "record": answer.get("record"),
                            "trace": trace.run(review["run_id"])[1]})
            print("  " + name + " · day " + str(number) + " of " + str(sim_bars.DAYS) + " done")
            time.sleep(1.1)                                     # run ids are times: never two in one second
    finally:
        (world / "run_lines.txt").write_text(log.getvalue(), encoding="utf-8")
        for patch in reversed(patches):
            patch.stop()
    return results


def main(args):
    if len(args) < 2:
        sys.exit("Use: python3 dev/simulate_learning.py <set folder> <rick model> <zippy model>"
                 "   or   <set folder> --stand-in")
    set_folder = Path(args[0])
    made = check_set(set_folder)
    out = ROOT.parent / "shyft-simulation" / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True)
    standing_in = args[1] == "--stand-in"
    rick, zippy = ("stand-in-rick", "stand-in-zippy") if standing_in else (args[1], args[2])
    stand = None
    if standing_in:
        from dev import sim_standins
        stand = sim_standins.patches(made)
        for patch in stand:
            patch.start()
    print("SIMULATION (a made-up person, made-up screenshots). World: " + str(out))
    try:
        passes = {name: one_pass(name, out, set_folder, made, rick, zippy) for name in ("off", "on")}
    finally:
        for patch in reversed(stand or []):
            patch.stop()
    report = sim_score.report(passes, made, rehearsal=standing_in)
    report += "\n" + sim_verdict.report(passes, made, rehearsal=standing_in)   # S42: the verdict that counts
    (out / "report.txt").write_text(report, encoding="utf-8")
    sim_score.write_days(passes, made, out / "days.csv")
    print(report)
    print("Saved: " + str(out / "report.txt") + " and days.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
