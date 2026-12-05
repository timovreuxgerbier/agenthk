# dev/kind_runs.py — S29 TEST ONLY: which stored runs dev/kind_stored.py reads (D85). Reads dates and
# trace fields only; never a picture, never what a model wrote.
#   A  the newest run of the set with today's pair: Zippy gemma4:e4b, Rick gemma4:e2b, not enlarged
#   B  the newest run of the set from before Zippy existed: no line carries a Zippy verdict
# A run counts only if it holds lines for at least 95% of the set's files.
import sys

from dev import use_set
from harness import schema

COVER = 0.95


def find_set(name):
    """(labels sheet, pictures folder), whether the set is loaded or put away."""
    if use_set.active() == name:
        return schema.GOLDEN, schema.SCREENSHOTS
    home = use_set.SETS / name
    if not (home / "golden.csv").is_file():
        sys.exit("Stopped, nothing read: no labelled set called '" + name + "' in golden/sets/.")
    return home / "golden.csv", home / "screenshots"


def row_numbers(folder):
    """file name -> row: the run order, newest first (as dev/attack_real.py). Reads dates only."""
    pictures = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in schema.IMAGE_TYPES),
                      key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    return {p.name: row for row, p in enumerate(pictures, start=1)}


def runs_of(entries, names):
    found = {}
    for e in (e for e in entries if e.get("file") in names):
        found.setdefault(e.get("run_id"), []).append(e)
    return found


def _rick(lines):
    return [e for e in lines if e.get("model") != "code: exact copy"]


def is_today_pair(lines):
    zoomed = any("zoom" in (e.get("zippy_usage") or {}) for e in lines)
    return bool(_rick(lines)) and not zoomed and all(
        str(e.get("model")).startswith("gemma4:e2b") and str(e.get("zippy_model")).startswith("gemma4:e4b")
        for e in _rick(lines))


def is_before_zippy(lines):
    return bool(_rick(lines)) and all(e.get("gate") is None for e in lines) and all(
        str(e.get("model")).startswith("gemma4:e2b") for e in _rick(lines))


def pick(runs, total):
    """{"A": (run_id, lines) or None, "B": ...}: the newest run passing each rule."""
    full = {rid: ls for rid, ls in runs.items() if len({e["file"] for e in ls}) >= COVER * total}
    newest = lambda test: max(((rid, ls) for rid, ls in full.items() if test(ls)), default=None,
                              key=lambda x: str(x[0]))
    return {"A": newest(is_today_pair), "B": newest(is_before_zippy)}
