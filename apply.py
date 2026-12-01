# apply.py — Shyft's second half: a person's decisions become real changes.
#
#   python3 apply.py              use the newest decisions*.json in your Downloads folder
#   python3 apply.py PATH         use that decisions file
#   python3 apply.py undo         put back everything the applies to the newest review changed
#
# It works ONLY on copies: the newest review's own folder, demo/<run id>/, which a --review run
# fills with copies of the made-up screenshots (S28). The test sets are never touched.
# Renames and moves only. Nothing is ever deleted or overwritten. Every change is
# checked and written to a receipt. S28 (0.4): this is the terminal way into the same calls
# Ana's app makes (harness/app_calls.py), so there is one way to apply and undo, not two.

import json
import sys
from pathlib import Path

from harness import app_calls, records

sys.stdout.reconfigure(encoding="utf-8")


def newest_download():
    downloads = Path.home() / "Downloads"
    found = sorted(downloads.glob("decisions*.json"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def names():
    """id -> the file's name, for the terminal only. A locked file is never named."""
    try:
        review = json.loads(records.review_to_read().read_text(encoding="utf-8"))
        return {item["id"]: item["file"] if item["state"] != "locked" else "a locked file"
                for item in review["items"]}
    except (AttributeError, OSError, ValueError, KeyError):
        return {}


def show(entries, label):
    known = names()
    for entry in entries:
        print("  " + label + ": " + known.get(entry["id"], "a file") + " - " + entry["note"])


def run_apply(args):
    source = Path(args[0]) if args else newest_download()
    if source is None:
        sys.exit("Stopped, nothing changed: no decisions*.json in your Downloads folder.\n"
                 "On the review page's last screen, click 'Download decisions.json'.")
    print("Decisions: " + str(source))
    try:
        decisions = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sys.exit("Stopped, nothing changed: could not read the decisions file at " + str(source))
    try:
        answer = app_calls.apply_decisions(decisions)
    except app_calls.Refused as problem:
        sys.exit("Stopped, nothing changed: " + str(problem))
    if not answer["recorded"]:
        sys.exit(answer["note"])
    counts = answer["counts"]
    print("Renamed " + str(counts["renamed"]) + " · moved to To Be Deleted " + str(counts["moved"])
          + " · kept " + str(counts["kept"]) + " · not now " + str(counts["skipped"])
          + " · not done " + str(counts["not_done"])
          + (" · already applied " + str(answer["already_applied"]) if answer["already_applied"] else ""))
    show(answer["not_done"], "Not done")
    if answer["stopped"]:
        print("Shyft stopped partway. What it changed is in the receipt.")
    if answer["not_done"]:
        print("To try the ones not done:  python3 apply.py   (it only does what isn't done yet)")
    if answer["can_undo"]:
        print("To put everything back:    python3 apply.py undo")


def run_undo():
    try:
        answer = app_calls.undo_last()
    except app_calls.Refused as problem:
        sys.exit("Stopped, nothing changed: " + str(problem))
    if answer["nothing_to_undo"]:
        print("Nothing to undo: nothing applied to the newest review is waiting to be put back.")
        return
    print("Put back " + str(answer["put_back"]) + ".")
    show(answer["left_alone"], "Left alone")
    show(answer["not_yet"], "Not put back yet")
    if answer["can_undo"]:
        print("To try those again:  python3 apply.py undo")


def main():
    args = sys.argv[1:]
    if args and args[0] == "undo":
        run_undo()
    else:
        run_apply(args)


if __name__ == "__main__":
    main()
