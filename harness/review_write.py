# harness/review_write.py — Lane: Sphinx. S28 (stage 0.4): a run writes its own review.json.
#
# Rules (S28 brief, Sphinx):
# - Only a run started with the word --review writes a review (D83). Asked BEFORE any model
#   call: the made-up test set must be loaded. Real screenshots never go into a review.
# - Every such run gets its own folder of copies, demo/<run id>/ (D81). The review, the
#   pictures, apply and undo work on that folder only. Shyft clears nothing: earlier runs'
#   copies stay until a person moves them.
# - The review holds every screenshot that run finished (a line in the trace).
# - review.json is written in one step (a new file, then a swap), so nothing reads half a file.
# Where review.json goes is records.review_file(): unchanged (the home, or demo/ with no home).
# S40 (D112): a run that read Nook's door (harness/door.py) writes its review on the originals
# there: no copies, and the review says "source": "nook", never a path. Only that one folder.

import json
import os
import re
import shutil
import time

from harness import home_words, ids, records, review_items, schema, trace

MADE_UP = "synthetic"
SAVED, NONE = "Review saved: ", "No review: "          # the two printed lines (pinned by a test)
TRIES, WAIT = 5, 0.2                                    # the swap, if another program is reading


class Problem(Exception):
    """No review could be written. The words are for a person."""


def loaded_set():
    path = schema.ROOT / "golden" / "active_set.txt"   # written by dev/use_set.py
    return path.read_text(encoding="utf-8").strip() if path.exists() else "real"


def stop_before(reading=None):
    """True (and one plain line) if this run may not write a review. Called before any model call.
    reading: the folder this run reads. Nook's door may always be reviewed (S40, D112)."""
    if loaded_set() == MADE_UP or (reading is not None and reading != schema.SCREENSHOTS):
        return False
    print(NONE + "the made-up test set is not loaded, and a review is only made from made-up "
          "screenshots. Nothing was looked at.")
    return True


def copies(run_id):
    """The one place that says where a run's copies are. Refuses anything that isn't a plain name."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(run_id or "")):
        raise Problem("this review does not name its run in a way Shyft can use")
    return schema.ROOT / "demo" / str(run_id)


def _copy_in(file, folder):
    """Copy one screenshot into the run's folder (keeping its date). Never overwrites."""
    source, copy = schema.SCREENSHOTS / file, folder / file
    if not source.is_file():
        raise Problem("a screenshot this run looked at is no longer in the screenshots folder")
    if not copy.exists():
        shutil.copy2(source, copy)
    elif ids.file_hash(copy) != ids.file_hash(source):
        raise Problem("this run's copies were changed after they were made")
    return copy


def _original(file, door):
    """S40: the screenshot itself, in Nook's door. Nothing is copied."""
    if not (door / file).is_file():
        raise Problem("a screenshot this run looked at is no longer in " + home_words.DOOR)
    return door / file


def build(run_id, rows, limit=None, door=None):
    """Copy the run's screenshots into its own folder and return the review (contract 0.2).
    door: the run read Nook's door, so the review is made on the originals there (S40)."""
    rows = rows[:limit] if limit else rows
    if not rows:
        raise Problem("that run finished no screenshots")
    folder = door or copies(run_id)
    if door is None:
        wanted = {row["file"] for row in rows}
        if folder.exists() and any(p.name not in wanted for p in folder.iterdir()):
            raise Problem("this run's copies were changed after they were made")
        folder.mkdir(parents=True, exist_ok=True)
    take = (lambda file: _original(file, door)) if door else (lambda file: _copy_in(file, folder))
    items = [review_items.item(row, take(row["file"]), folder) for row in rows]
    states = [i["state"] for i in items]
    source = {"source": "nook"} if door else {}                     # door.SOURCE: never a path
    return {"contract": "0.2", "run_id": run_id, "made": rows[0].get("time"), **source,
            "counts": {"total": len(items), "open": states.count("open"),
                       "locked": states.count("locked"), "copies": states.count("copy")},
            "items": items,
            "models": {"zippy": rows[0].get("zippy_model") or rows[0].get("model"),
                       "pip": rows[0].get("model"), "address": schema.OLLAMA_URL}}


def save(review):
    """Write review.json in one step: the whole new file beside it, then a swap."""
    target = records.review_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    fresh = target.with_name(target.name + ".new")
    fresh.write_text(json.dumps(review, indent=1, ensure_ascii=False), encoding="utf-8")
    for attempt in range(TRIES):
        try:
            os.replace(fresh, target)
            return target
        except OSError:
            time.sleep(WAIT)
    raise Problem("another program was reading the old review, so the new one could not be put "
                  "in its place. Close it and run again")


def write(run_id, limit=None, door=None):
    """Build and save the review for one run. Returns the review. Problem: nothing was saved."""
    if door is None and loaded_set() != MADE_UP:
        raise Problem("the made-up test set is not loaded")
    try:
        review = build(run_id, trace.run(run_id)[1], limit, door)
        save(review)
    except OSError:
        raise Problem("your computer would not let Shyft copy or write a file")
    return review


def after_run(run_id, door=None):
    """The end of a --review run: write the review and print ONE line saying so, or why not."""
    try:
        total = write(run_id, door=door)["counts"]["total"]
        where = (" Shyft works on the originals in " + home_words.DOOR + ".") if door else (
            " This run's copies are in demo/" + str(run_id) + "/.")
        print(SAVED + str(total) + " screenshot(s), in " + records.where_words("demo/") + "." + where)
    except Problem as problem:
        print(NONE + str(problem) + ".")
