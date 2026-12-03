# harness/run_ending.py — Lane: Sphinx. S33 (D96): how a run ended, as ONE record.
#
# Before S33 a run stopped by a cap printed "Done.", and the app and the tester kit both said
# "finished" (Sophie's test, Dec 2). The cause: the layers above run.py learned how it ended by
# reading its sentences, and run.py handed back 0 whatever happened. A model's words can print a
# sentence too. Now the ending is a record, and everything else is made from it:
#   lines(record, where)    what a person reads at the terminal
#   exit_number(record)     what run.py hands to whoever started it: 0 only for a finished run
#   save(record)            one line in Shyft's records, beside the trace: added to, never rewritten
# The app asks harness/run_calls.run_result(run_id), as it asks note_result for Bloop's note.
# Contract: docs/run_contract.md. The record holds counts and fixed words: no file names.
# A run that never started (no screenshots, a missing instructions file, no made-up set for a
# review, words run.py can't use) has no run id: no record, and run.py hands back NOT_STARTED.

import json
import time

from harness import records

RUNS_NAME = "runs.jsonl"
FINISHED, CAP, ERROR = "finished", "stopped_by_cap", "stopped_by_error"   # "ended": fixed words for code
EXIT = {FINISHED: 0, ERROR: 4, CAP: 5}     # 1 and 2 stay Python's own (a crash, bad usage)
NOT_STARTED = 3
FIELDS = ("run_id", "ended", "cap", "done", "planned", "seconds", "time", "why")
LIMIT = {"calls": "call limit", "time": "time limit"}     # caps.reached()'s word, and how a person reads it

# Words for a person. PLACEHOLDER (Raaghavi's to rewrite), except DONE: the app still reads DONE's
# first two words until it asks run_result instead (tests/test_printed_lines.py). None of the others
# may look like a line code reads (tests/test_run_ending.py checks that, whatever the wording).
DONE = "Done. Total {seconds} seconds. Trace saved in {where}."
SKIPPED = "Shyft got through {done} of {planned} screenshots: {missed} got no answer."
CAPPED = ("Not finished: the {limit} stopped this run after {done} of {planned} screenshots. "
          "Total {seconds} seconds. Trace saved in {where}.")
BROKE = "Not finished: a problem stopped this run after {done} of {planned} screenshots."
NOT_SAVED = "Shyft could not write down how this run ended."


def make(run_id, planned, done, seconds, cap=None, error=None):
    """The record of one run's ending. cap: "calls" or "time". error: the problem's own words."""
    ended = ERROR if error else CAP if cap else FINISHED
    return {"run_id": run_id, "ended": ended, "cap": cap if ended == CAP else None, "done": done,
            "planned": planned, "seconds": round(float(seconds), 1),
            "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "why": error or ""}


def _got_through(run_id):
    """How many screenshots this run finished: its lines in the trace (what a review would hold).
    Counted here, line by line, so one unreadable line in the trace cannot break a run's ending."""
    try:
        text = records.trace_file().read_text(encoding="utf-8")
    except (OSError, ValueError):
        return 0
    count = 0
    for line in text.splitlines():
        try:
            count += json.loads(line).get("run_id") == run_id
        except (ValueError, AttributeError):
            pass
    return count


def of_run(run_id, planned, seconds, limits, capped, error=None):
    """The record for the run that just ended. capped: the run loop said a cap stopped it."""
    return make(run_id, planned, _got_through(run_id), seconds, limits.reached() if capped else None, error)


def lines(record, where):
    """What a person reads at the terminal about the ending. where: where the trace is, in words."""
    facts = dict(record, where=where, missed=record["planned"] - record["done"],
                 limit=LIMIT.get(record["cap"], "limit"))
    if record["ended"] == ERROR:
        return ["  " + record["why"], BROKE.format(**facts)]      # the first line is the one before S33
    if record["ended"] == CAP:
        return [CAPPED.format(**facts)]
    said = [DONE.format(**facts)]
    if record["done"] < record["planned"]:
        said.append(SKIPPED.format(**facts))
    return said


def exit_number(record):
    return EXIT[record["ended"]]


def runs_file():
    """Where a NEW line goes: beside the trace (Shyft's records in the Nook, or where the trace
    is when there is no Nook). harness/records.py decides that place; nothing here builds a path."""
    return records.trace_file().with_name(RUNS_NAME)


def save(record):
    """Add the record as one line. False, and nothing raised, when the computer refuses."""
    try:
        with runs_file().open("a", encoding="utf-8") as log:
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def close(record):
    """The last step of a run: put it on record, then hand back run.py's exit number."""
    if not save(record):
        print(NOT_SAVED)
    return exit_number(record)
