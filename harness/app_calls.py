# harness/app_calls.py — Lane: Sphinx. S28 (stage 0.4): the four calls Ana's app makes.
#
#   review_picture(item_id, show_locked=False)   one picture: (bytes, "png" or "jpg"), or None
#   apply_decisions(decisions)                   the person's decisions become changes
#   can_undo()                                   True when there is something to put back
#   undo_last()                                  put back everything this review's applies changed
#
# The caller never names a folder or a file: everything is about the NEWEST review and its folder:
# that run's copies, or (S40, D112) Nook's door, found through Nook, never through a path in review.json.
# What comes back holds ids, counts and plain words: no paths, and no file names but one: D106 (Dec 4),
# each renamed one's new name for Done. Apply also returns "record": Shyft's own counts (D113). No model call.
# - D80: while there is something to undo, apply only does what is not done yet; when nothing
#   is left it is refused (ALREADY). Undo puts back every receipt of this review in one go.
# - D82: a stop partway comes back as an answer, with the files never reached. Refused (nothing
#   changed) stays an exception; an unreadable review or receipt refuses too.
# - LOCK: one apply or undo at a time (a double click). Quit must take it first, so the program
#   never ends in the middle of a change (the receipt is written last).

import json
import threading

from harness import door, execute, ids, receipt, record_count, records, review_write, undo

LOCK = threading.RLock()
Refused = execute.Refused
ALREADY = "Already applied. Undo first to change your mind."
NO_REVIEW = "There is no review yet. Run Shyft first."
BAD_REVIEW = "Shyft could not read the review, so nothing changed. Run Shyft again."
NO_COPIES = "This review's screenshots are not where Shyft keeps them, so nothing changed. Run Shyft again."
BAD_RECEIPT = "One of Shyft's receipts can't be read, so Shyft won't change anything until it is looked at."
BAD_DECISIONS = "Shyft could not read these decisions, so nothing changed."
NOT_REACHED = "Shyft stopped before it got to this one. Nothing about it changed."
NO_RECEIPT = "Shyft stopped and could not write down what it changed. Some files may have changed. Look at them by hand before doing anything else."
PNG, JPG = b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"


def _review():
    """(review, its folder: the run's copies or Nook's door) for the newest review, or Refused."""
    path = records.review_to_read()
    if path is None:
        raise Refused(NO_REVIEW)
    try:
        review = json.loads(path.read_text(encoding="utf-8"))
        folder = door.review_folder(review)
    except (OSError, ValueError, AttributeError, review_write.Problem):
        raise Refused(BAD_REVIEW)
    if not folder.is_dir():
        raise Refused(NO_COPIES)
    return review, folder


def _receipts(review, folder):
    """(every receipt path about the folder, this review's receipts not yet undone, oldest first)."""
    try:
        found = receipt.all_records(folder)
    except (OSError, ValueError, KeyError):
        raise Refused(BAD_RECEIPT)
    return ({path for path, _ in found},
            [(path, record) for path, record in found
             if not record.get("undone") and record.get("run_id") == review.get("run_id")])


def can_undo():
    try:
        review, folder = _review()
        return any(undo.changed(record) for _, record in _receipts(review, folder)[1])
    except Refused:
        return False


def review_picture(item_id, show_locked=False):
    """(bytes, "png" or "jpg") for one item of the newest review, or None: not in the review,
    changed since the review, not a picture, or locked and not asked for with show_locked=True."""
    try:
        review, folder = _review()
        for item in review.get("items", []):
            if item.get("id") == item_id:
                if item.get("state") == "locked" and show_locked is not True:
                    return None
                path = folder / str(item.get("file"))
                if not path.is_file() or ids.stable_id(path, folder) != item_id:
                    return None
                data = path.read_bytes()
                kind = "png" if data.startswith(PNG) else "jpg" if data.startswith(JPG) else None
                return (data, kind) if kind else None
    except (Refused, OSError, ValueError):
        pass
    return None


def apply_decisions(decisions):
    """Returns {"stopped", "recorded", "run_id", "counts", "renamed", "already_applied", "not_done", "can_undo"}.
    not_done: [{"id", "note"}], the ones Apply can still be asked to do. Raises Refused: nothing changed."""
    with LOCK:
        review, folder = _review()
        asked = decisions.get("decisions") if isinstance(decisions, dict) else None
        if not isinstance(asked, list) or not all(isinstance(one, dict) for one in asked):
            raise Refused(BAD_DECISIONS)
        execute.check_files(review, decisions)
        before, opened = _receipts(review, folder)
        todo = asked
        if any(undo.changed(record) for _, record in opened):
            settled = {step["id"] for _, record in opened for step in record["steps"]
                       if step["outcome"] != "not_done"}
            todo = [one for one in asked if one.get("id") not in settled]
            if not todo:
                raise Refused(ALREADY)
        stopped = False
        try:
            execute.apply(folder, folder, review, dict(decisions, decisions=todo), bin_folder=door.review_bin(review))
        except Refused:
            raise
        except Exception:                      # D82: a stop is an answer; the receipt says what happened
            stopped = True
        new = [record for path, record in receipt.all_records(folder) if path not in before]
        if not new:
            return {"stopped": True, "recorded": False, "run_id": review["run_id"], "note": NO_RECEIPT,
                    "counts": {}, "already_applied": len(asked) - len(todo), "not_done": [],
                    "can_undo": can_undo()}
        steps = new[-1]["steps"]
        outcomes = [step["outcome"] for step in steps]
        counts = {name: outcomes.count(name) for name in ("renamed", "moved", "kept", "skipped")}
        not_done = [{"id": step["id"], "note": step["note"][:1].upper() + step["note"][1:]}
                    for step in steps if step["outcome"] == "not_done"]
        for missed in dict.fromkeys(one["id"] for one in todo):         # asked for, never reached
            if missed not in {step["id"] for step in steps}:
                not_done.append({"id": missed, "note": NOT_REACHED})
        counts["not_done"] = len(not_done)
        renamed = [{"id": s["id"], "note": "Now called " + s["to_name"]} for s in steps if s["outcome"] == "renamed"]
        return {"stopped": stopped, "recorded": True, "run_id": review["run_id"], "counts": counts, "renamed": renamed,
                "already_applied": len(asked) - len(todo), "not_done": not_done, "can_undo": can_undo(), "record": record_count.after_apply(folder)}


def undo_last():
    """Returns {"nothing_to_undo", "put_back", "left_alone", "not_yet", "can_undo"}.
    left_alone and not_yet: [{"id", "note"}]. While not_yet has entries, undo can be asked again."""
    with LOCK:
        review, folder = _review()
        todo = [(path, record) for path, record in reversed(_receipts(review, folder)[1])
                if undo.changed(record)]
        answer = {"nothing_to_undo": not todo, "put_back": 0, "left_alone": [], "not_yet": []}
        for path, record in todo:
            for one in undo.undo_one(path, record)[1]:
                if one["result"] == "restored":
                    answer["put_back"] += 1
                elif one["result"] != "already":
                    answer["not_yet" if one["result"] == "not_yet" else "left_alone"].append(
                        {"id": one["id"], "note": one["note"][0].upper() + one["note"][1:]})
        answer["can_undo"] = can_undo()
        return answer
