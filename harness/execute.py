# harness/execute.py — Lane: Sphinx. The step after review: a person's decisions
# become real changes, one file at a time, each checked and recorded.
#
# Rules (contract v0.2, D18, "nothing deletes"):
# - Only what a person decided happens. No entry or "skip" = nothing.
# - The id is the safety check: if the file's bytes or place changed since review,
#   its id no longer matches and the step is refused.
# - Locked files are never renamed and never get keep_text. They may only be kept
#   as they are or moved to "To Be Deleted".
# - Nothing is overwritten and nothing is deleted. "To Be Deleted" is a folder.
# - Every change is checked afterwards (result check) and goes in the receipt.
# - S40 (D112): for Nook's door, To Be Deleted is in Nook, next to it (bin_folder). A kept file's
#   fingerprint is in its step too, so it is not offered again; a rename keeps the name asked for.

import os

from harness import ids, naming, receipt

BIN = "To Be Deleted"
KEEP = ("keep_image", "keep_text")
# What a person reads in the receipt. No computer words; the error's own name is saved beside it.
REFUSED = ("your computer would not let Shyft open or change this file (it may be open in "
           "another app). Nothing about it changed. Close it, then try again.")
STOPPED = "Shyft stopped before it finished this one. Nothing about it changed."


class Refused(Exception):
    """The whole decisions file is refused; nothing was changed."""


def free_path(folder, stem, suffix):
    """A path in folder that does not exist yet: stem.png, stem-2.png, stem-3.png ..."""
    candidate = folder / (stem + suffix)
    number = 2
    while candidate.exists():
        candidate = folder / (stem + "-" + str(number) + suffix)
        number += 1
    return candidate


def check_files(review, decisions):
    if review.get("contract") != "0.2" or decisions.get("contract") != "0.2":
        raise Refused("This needs review contract 0.2 on both sides.")
    if review.get("run_id") != decisions.get("run_id"):
        raise Refused("These decisions are for run " + str(decisions.get("run_id"))
                      + ", but the review on disk is for run " + str(review.get("run_id")) + ".")


def plan(item, decision):
    """What should happen: ('skip'|'keep'|'rename'|'move'|'refuse', new stem, note)."""
    action = decision.get("action")
    if decision.get("decision") == "skip" or not action:
        return "skip", None, ""
    if action == "to_be_deleted":
        return "move", None, ""
    if action not in KEEP:
        return "refuse", None, "unknown action " + str(action)
    if item["state"] == "locked":
        if action == "keep_text":
            return "refuse", None, "a locked file is never read for its text"
        return "keep", None, "locked, left untouched"
    note = "text not saved yet (later version)" if action == "keep_text" else ""
    if item["state"] != "open":
        return "keep", None, note
    stem = naming.clean_name(decision.get("new_name"))
    if not stem:
        return "keep", None, note
    return "rename", stem, note


def refused(step, problem):
    """D76: the computer refused this one file. Plain words for the person; the run goes on."""
    step.update(outcome="not_done", note=REFUSED, error=type(problem).__name__,
                to_name=None, to_path=None, hash=None)
    return step


def do_one(folder, root, item, decision, steps, bin_folder=None):
    """Carry out one decision. Its receipt step goes into `steps` FIRST and is filled in as
    things happen, so a stop at any point still leaves a true record (D75)."""
    source = folder / item["file"]
    step = {"id": item["id"], "state": item["state"], "kind": item.get("kind"),
            "file_date": item.get("file_date"), "decision": decision.get("decision"),
            "action": decision.get("action"), "from_name": item["file"], "to_name": None,
            "from_path": str(source), "to_path": None, "hash": None, "note": STOPPED,
            "outcome": "not_done",
            "reason": item.get("reason") if item["state"] == "open" else None}   # Pip's words
    steps.append(step)
    what, stem, note = plan(item, decision)
    if what in ("skip", "refuse"):
        step.update(outcome="skipped" if what == "skip" else "not_done", note=note)
        return step
    try:
        if not source.exists() or ids.stable_id(source, root) != item["id"]:
            step["note"] = "the file is missing or changed since review"
            return step
        before = ids.file_hash(source)
        if what == "keep":
            step.update(outcome="kept", note=note, hash=before)
            return step
        if what == "move":
            bin_folder = bin_folder or folder / BIN
            bin_folder.mkdir(exist_ok=True)
            target = free_path(bin_folder, source.stem, source.suffix)
        else:
            step["asked"] = stem                    # S40: the name asked for, before any "-2"
            target = free_path(folder, stem, source.suffix)
        step.update(to_name=target.name, to_path=str(target), hash=before, note=note,
                    outcome="moved" if what == "move" else "renamed")   # written down, then done
        os.rename(source, target)
    except OSError as problem:                  # in use, no permission ...: nothing changed
        return refused(step, problem)
    if not (target.exists() and not source.exists() and ids.file_hash(target) == before):
        step.update(outcome="not_done",
                    note="the result check failed after the change; see the file by hand")
    return step


def apply(folder, root, review, decisions, models=None, bin_folder=None):
    """Apply a decisions file to folder. Returns (receipt .txt path, steps).
    bin_folder: where To Be Deleted is (S40: Nook's, for the door). None: inside folder, as before."""
    check_files(review, decisions)
    items = {item["id"]: item for item in review["items"]}
    unknown = [d.get("id") for d in decisions["decisions"] if d.get("id") not in items]
    if unknown:
        raise Refused(str(len(unknown)) + " decision(s) are for items not in this review.")
    steps, seen = [], set()
    try:
        for decision in decisions["decisions"]:
            if decision["id"] in seen:
                continue
            seen.add(decision["id"])
            do_one(folder, root, items[decision["id"]], decision, steps, bin_folder)
    finally:   # D57: if an error stops the run, the receipt of what happened is still written, so undo works
        record = {"receipt": "1", "made": receipt.now(), "run_id": review["run_id"],
                  "folder": str(folder), "models": models or review.get("models"),
                  "steps": steps, "undone": None}
        saved = receipt.save(folder, record)
    return saved, steps
