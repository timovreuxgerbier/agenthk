# harness/note_store.py — Lane: Sphinx. S30 (Dec 1): where Bloop's notes live, and their record.
#
# D91: a note lives in the Nook, in a Notes folder, with a copy of its picture beside it. The original
#      screenshot is never touched. No Nook, no note.
# D92: every try leaves ONE record line in Shyft's records (notes.jsonl): which item, what happened,
#      what was hidden by kind and count. NEVER the copied text. No undo yet.
# Written in this order: the picture copy, then the note, then the record line, each whole or not at
# all (written to a ".part" file first, then renamed). note_result believes the record line only, so a
# stop before it leaves no note on screen (at worst two unshown files in Notes).

import json
import os
import time
from pathlib import Path

from harness import home, records

NOTES = "Notes"
RECORD = "notes.jsonl"
SPLIT = "\n\n---\n"                         # the copy above, the note's own lines below


def notes_folder():
    place = home.where()
    if place is None or not place.is_dir():
        return None
    return place / NOTES


def _record_file():
    base = records.folder()
    return None if base is None else base / RECORD


def _lines():
    path = _record_file()
    if path is None or not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue                               # one bad line never hides the others
    return out


def last(item_id):
    """The newest record line about this item, or None."""
    found = [one for one in _lines() if one.get("id") == item_id]
    return found[-1] if found else None


def made(item_id):
    one = last(item_id)
    return bool(one and one.get("outcome") == "made" and read(one) is not None)


def read(line):
    """A made note's text, or None if its file is gone."""
    folder = notes_folder()
    path = None if folder is None else folder / str(line.get("note"))
    return path.read_text(encoding="utf-8") if path is not None and path.is_file() else None


def _free(folder, stem, suffix):
    """A name in Notes nobody uses yet: "stem - note.txt", then "stem (2) - note.txt", ..."""
    n = 1
    while True:
        base = stem if n == 1 else stem + " (" + str(n) + ")"
        if not (folder / (base + " - note.txt")).exists() and not (folder / (base + suffix)).exists():
            return base
        n += 1


def _whole(path, data):
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    os.replace(part, path)


def write_note(picture, text, picture_word):
    """Writes the picture copy and the note into Notes; the note's last line names its picture.
    Returns the note's file name."""
    folder = notes_folder()
    folder.mkdir(exist_ok=True)
    suffix = Path(picture).suffix
    base = _free(folder, Path(picture).stem, suffix)
    _whole(folder / (base + suffix), Path(picture).read_bytes())
    _whole(folder / (base + " - note.txt"), (text + picture_word + base + suffix + "\n").encode("utf-8"))
    return base + " - note.txt"


def record(run_id, item_id, outcome, why=None, hidden=None, note=None, seconds=None, model=None):
    """One line, appended. Kinds and counts only: never the words."""
    line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": run_id, "id": item_id, "outcome": outcome,
            "why": why, "hidden": hidden or {}, "note": note, "seconds": seconds, "model": model}
    folder = records._ready()
    with (folder / RECORD).open("a", encoding="utf-8") as out:
        out.write(json.dumps(line) + "\n")
