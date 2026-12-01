# harness/undo.py — Lane: Sphinx. Undo an applied run, from its receipt.
# Puts every renamed or moved file back where it was, newest step first.
# Never overwrites: if something else now has a file's old name, that file is
# left where it is and the undo says so.
# S28 (D82): when the computer will not let Shyft move one file back, undo carries on with the
# rest and says so in plain words (D76, for undo). The receipt is marked undone only when
# nothing is waiting on the person, so undo can be asked again; a second time it tries only
# what is still out of place, and never calls "left alone" a file it put back itself.

import os
from pathlib import Path

from harness import ids, receipt

MOVED_SINCE = "it was moved or changed after the run"
NAME_TAKEN = "another file now has its old name"
NOT_YET = ("Your computer would not let Shyft move it (it may be open in another app). "
           "Close it, then undo again.")
CHECK = "Shyft moved it back but could not confirm it. Check it by hand."
NO_CHANGES = "That run changed no files, so there was nothing to put back."
ALL_BACK = "Everything that run changed was already put back."


def changed(record):
    """The steps of a receipt that changed a file."""
    return [step for step in record["steps"] if step["outcome"] in ("renamed", "moved")]


def _one_step(step):
    """Put one file back. Returns (result, note): restored, already, left_alone, check or not_yet."""
    now_at, back_to = Path(step["to_path"]), Path(step["from_path"])
    try:
        if not now_at.exists():
            if back_to.exists() and ids.file_hash(back_to) == step["hash"]:
                return "already", ""                 # put back earlier: nothing to do or say
            return "left_alone", MOVED_SINCE
        if ids.file_hash(now_at) != step["hash"]:
            return "left_alone", MOVED_SINCE
        if back_to.exists():
            return "left_alone", NAME_TAKEN
        os.rename(now_at, back_to)
        if back_to.exists() and not now_at.exists():
            return "restored", ""
        return "check", CHECK
    except OSError:                                  # in use, no permission ...: ask again later
        return "not_yet", NOT_YET


def undo_one(path, record):
    """Undo one receipt. Returns (plain lines, results): one result per changed step, as
    {"id", "result", "note"}. Marks the receipt undone unless a file is waiting on the person."""
    lines, results = [], []
    for step in reversed(changed(record)):
        result, note = _one_step(step)
        shown = step["from_name"] if step["state"] != "locked" else "a locked file"
        results.append({"id": step["id"], "result": result, "note": note})
        if result == "restored":
            lines.append("Put back: " + shown)
        elif result == "left_alone":
            lines.append("Left alone: " + shown + " (" + note + ").")
        elif result == "check":
            lines.append("Check by hand: " + shown)
        elif result == "not_yet":
            lines.append("Not put back yet: " + shown + ". " + note)
    if not any(r["result"] == "not_yet" for r in results):
        kept = [{"id": r["id"], "result": "restored" if r["result"] == "already" else r["result"]}
                for r in results]
        receipt.mark_undone(path, record, kept)
    return lines, results


def undo_last(folder):
    """Undo the newest receipt about folder that has not been undone.
    Returns (list of plain-language lines, receipt path) or (None, None) if nothing to undo."""
    path, record = receipt.latest_open(folder)
    if record is None:
        return None, None
    lines, results = undo_one(path, record)
    if not lines:
        lines.append(ALL_BACK if results else NO_CHANGES)
    return lines, path
