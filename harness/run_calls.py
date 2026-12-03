# harness/run_calls.py — Lane: Sphinx. S33 (D96): the one call the app asks when a run has ended.
#
#   run_result(run_id)   {"state", "why", "cap", "done", "planned"}. Never raises.
#
# Same rules as the note's calls (docs/note_contract.md): it answers at once, calls no model, and
# gives back fixed words, counts and plain words for a person: never a path, never a file name.
# It answers from Shyft's own record of the run (harness/run_ending.py), not from anything the run
# printed: a model's words can print a line, but they cannot write this record.
# Nothing on record is "none", never "finished": the run crashed, was stopped from outside, is
# still going, or never started. Contract: docs/run_contract.md.

import json

from harness import run_ending

NONE = "none"
# Words for a person. PLACEHOLDER: Raaghavi's to rewrite. No code reads them.
WHY_CAP = "Shyft stopped at its {limit} after {done} of {planned} screenshots."
WHY_NONE = "Shyft has no record of how this run ended, so it does not count as finished."


def _whole(record):
    """True for a record with every field, and only an ending and a cap Shyft knows."""
    if set(record) != set(run_ending.FIELDS) or record["ended"] not in run_ending.EXIT:
        return False
    caps = tuple(run_ending.LIMIT) if record["ended"] == run_ending.CAP else (None,)
    counts = all(type(record[key]) is int and record[key] >= 0 for key in ("done", "planned"))
    return counts and isinstance(record["why"], str) and record["cap"] in caps


def _on_record(run_id):
    """The newest line that names this run, when it is a whole record. Otherwise None: a later
    line that can't be used never falls back to an older one."""
    try:
        text = run_ending.runs_file().read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    found = None
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("run_id") == run_id:
            found = record if _whole(record) else None
    return found


def run_result(run_id):
    """How the run with this id ended, from Shyft's record of it.
    state: "finished", "stopped_by_cap", "stopped_by_error" or "none" (nothing on record).
    why:   words for a person. Empty when finished. For a problem, the problem's own words.
    cap:   "calls" or "time" when a cap stopped it, otherwise None.
    done, planned: screenshots it got through, of how many. Say "all" only when they are equal."""
    record = _on_record(run_id) if isinstance(run_id, str) and run_id else None
    if record is None:
        return {"state": NONE, "why": WHY_NONE, "cap": None, "done": 0, "planned": 0}
    why = record["why"]
    if record["ended"] == run_ending.CAP:
        why = WHY_CAP.format(limit=run_ending.LIMIT[record["cap"]], done=record["done"],
                             planned=record["planned"])
    return {"state": record["ended"], "why": why, "cap": record["cap"], "done": record["done"],
            "planned": record["planned"]}
