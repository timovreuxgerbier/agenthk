# harness/record_count.py — Lane: Sphinx. S40 (D113, build B): the trust ladder's engine, step one.
# Shyft counts its own record in one folder, from its receipts and its trace. Nothing else.
#
# Rules (S40 bars B1 to B3):
# - Only screenshots that were applied count (renamed, moved or kept), from receipts that were not
#   undone, one count per screenshot (its newest step). "Not now" and not done never count.
# - What Rick proposed is rebuilt from the trace (review_items.proposed), never taken from the
#   screen's "approve" label.
#   reviewed       every applied decision, locked ones included
#   as_proposed    the same action as Rick, and the same name (or no rename when he proposed none)
#   changed        any other applied decision on a screenshot Shyft proposed for
#   locked         locked by Zippy: Rick proposed nothing, so neither of the two above
#   deletes_*      Shyft proposed To Be Deleted (Rick or the copy check); kept = she kept it anyway
#   unmatched      an applied step whose trace line can't be found
# - Never opens a screenshot, never calls a model. A broken receipt or trace: None, not a crash.
# - Counts only: no names, no words from a screenshot.

from pathlib import Path

from harness import naming, receipt, review_items, trace

KEYS = ("reviewed", "as_proposed", "changed", "locked", "deletes_proposed", "deletes_kept", "unmatched")
APPLIED = ("renamed", "moved", "kept")
NO_COUNT = "Shyft couldn't count its record this time (a receipt or the trace can't be read)."


def _final(step):
    """(action, name asked for) of what she decided, as it happened."""
    if step["outcome"] == "moved":
        return "to_be_deleted", None
    if step["outcome"] == "renamed":
        return step.get("action"), step.get("asked") or Path(step["to_name"]).stem
    return step.get("action"), None


def _as_proposed(step, rick):
    action, name = _final(step)
    if rick["action"] == "to_be_deleted" or action == "to_be_deleted":
        return action == rick["action"]
    wanted = naming.clean_name(rick.get("new_name")) or None
    return action == rick["action"] and name == wanted


def applied(folder):
    """S41: (run id, step, trace line or None) for every screenshot applied in this folder, from receipts
    not undone, its newest step only. The ONE reading B (the record) and C (harness/memory.py) share, so
    they can never disagree. Raises on a broken receipt or trace: each caller says what that means."""
    latest = {}
    for _, record in receipt.all_records(folder):
        if not record.get("undone"):
            for step in record["steps"]:
                if step.get("outcome") in APPLIED:
                    latest[step["id"]] = (record.get("run_id"), step)
    rows = {(row.get("run_id"), row.get("file")): row for row in trace.read_all()}
    return [(run_id, step, rows.get((run_id, step.get("from_name")))) for run_id, step in latest.values()]


def count(folder):
    """The record for one folder, as a dict of KEYS. None when a receipt or the trace can't be read."""
    try:
        found = applied(folder)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    counts = dict.fromkeys(KEYS, 0)
    for _, step, row in found:
        counts["reviewed"] += 1
        if step.get("state") == "locked":
            counts["locked"] += 1
            continue
        if row is None:
            counts["unmatched"] += 1
            continue
        rick = review_items.proposed(row)
        counts["as_proposed" if _as_proposed(step, rick) else "changed"] += 1
        if rick["action"] == "to_be_deleted":
            counts["deletes_proposed"] += 1
            counts["deletes_kept"] += _final(step)[0] != "to_be_deleted"
    return counts


def changes(folder):
    """S41 tripwire: of the decisions she changed, how many changed the action, how many only the name.
    {"names", "actions"}, or None when a receipt or the trace can't be read. Counts only."""
    try:
        found = applied(folder)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    split = {"names": 0, "actions": 0}
    for _, step, row in found:
        if step.get("state") != "locked" and row is not None:
            rick = review_items.proposed(row)
            if not _as_proposed(step, rick):
                split["actions" if _final(step)[0] != rick["action"] else "names"] += 1
    return split


def words(counts):
    """One plain line for a person."""
    if counts is None:
        return NO_COUNT
    return ("Your record with Shyft here: " + str(counts["reviewed"]) + " decision(s), "
            + str(counts["as_proposed"]) + " as Rick proposed, " + str(counts["changed"]) + " changed, "
            + str(counts["locked"]) + " locked by Zippy. Shyft proposed To Be Deleted "
            + str(counts["deletes_proposed"]) + " time(s); you kept " + str(counts["deletes_kept"]) + ".")


def after_apply(folder):
    """Count, print one line, return the counts (None if they couldn't be counted). Never raises."""
    try:
        counts = count(folder)
    except Exception:                       # noqa: BLE001 (a count must never break an apply)
        counts = None
    print(words(counts))
    return counts


def split_words(split):
    """One plain line for the split (python3 -m harness.home_cli record)."""
    if split is None:
        return NO_COUNT
    return ("Of the decisions you changed: " + str(split["names"]) + " name(s) only, "
            + str(split["actions"]) + " action(s) (keep or To Be Deleted).")
