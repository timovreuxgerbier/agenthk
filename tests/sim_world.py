# tests/sim_world.py — S42: tiny hand-made days of the learning simulation, in the shape dev/sim_score.py
# reads (the review's items and the trace of each day). Not a test itself. No model, no file on disk
# except where a test asks for a saved world in a temporary folder.

import json

from harness import home_words, records, review_items
from tests.review_world import PIP

CLEAR = {"kind": "none", "confidence": 0.9}


def line(file, first, second=None, reason="A page.", action="keep_image", run_id="D5"):
    """One trace line as a run leaves it: Rick's first look, and his second look when there was one.
    second: the name his second look gave, or (the name the trace kept, his raw answer) when fix B's
    filter dropped words from it (added after the breaks, S42)."""
    row = {"run_id": run_id, "file": file, "gate": CLEAR, "pip_usage": {"tokens_in": 1},
           "raw_output": json.dumps(dict(PIP, action=action, new_name=first, reason=reason)),
           "check_problems": [], "flagged": False, "second_look": None}
    if second is not None:
        kept, raw = second if isinstance(second, tuple) else (second, second)
        row["second_look"] = json.dumps({"new_name": kept, "raw": json.dumps({"new_name": raw})})
    return row


def day(number, lines):
    """One simulated day: what the review showed (built from the trace, as a run builds it) and the trace."""
    items = [dict(review_items.proposed(row), id=row["file"], file=row["file"]) for row in lines]
    return {"day": number, "review": {"items": items}, "trace": lines, "decisions": [], "record": None}


def world(on, off=None):
    """(passes, made) from one tuple per screenshot: (day, kind, Rick's first name, his second name or None).
    off: the memory-off pass's first look for the same screenshots, in the same order. Each is a name, or
    (name, sentence) to give Rick another sentence. Default: the same first look as the memory-on pass."""
    made, days_on, days_off = {}, {}, {}
    for n, (number, kind, first, second) in enumerate(on, start=1):
        file = "Screenshot (" + str(n) + ").png"
        made[file] = {"tpl": kind}
        other = off[n - 1] if off else first
        name, reason = other if isinstance(other, tuple) else (other, "A page.")
        days_on.setdefault(number, []).append(line(file, first, second, run_id="ON-" + str(number)))
        days_off.setdefault(number, []).append(line(file, name, reason=reason, run_id="OFF-" + str(number)))
    return ({"on": [day(d, rows) for d, rows in sorted(days_on.items())],
             "off": [day(d, rows) for d, rows in sorted(days_off.items())]}, made)


def save(folder, passes):
    """Write the passes as a saved simulation world: <folder>/<pass>/user/Nook/Shyft's records/trace.jsonl."""
    for name, results in passes.items():
        place = folder / name / "user" / home_words.NAME / home_words.RECORDS_FOLDER
        place.mkdir(parents=True)
        rows = [row for one in results for row in one["trace"]]
        (place / records.TRACE_NAME).write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


# A late day where the second look did everything right: her word first, every word of Rick's kept.
CLEAN = [(5, "pricing", "honeybook-pricing-plans", "pricing-honeybook-plans"),
         (5, "recipe", "overnight-oats-recipe", "recipe-overnight-oats"),
         (6, "palette", "dark-mode-ui-palette", "palette-dark-mode-ui"),
         (7, "chart", "website-visitors-bar-chart", "stats-website-visitors-bar-chart")]
