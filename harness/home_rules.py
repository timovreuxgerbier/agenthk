# harness/home_rules.py — Lane: Sphinx. S34: split out of harness/home.py (151 lines, over
# the 150 cap). Which places may hold the home (rules 5, 6, 7 in home.py's header).
# Moved unchanged; home.py imports these names, so home._problem and the rest still answer.

import os
from pathlib import Path

from harness import home_words as words, schema, sync_check


def _only_note(place):
    """An empty folder, or one with only Shyft's note in it (rule 7: only these can move)."""
    return all(item.name == words.ABOUT_FILE for item in place.iterdir())


def _ours(place):
    """Only Shyft's note and Shyft's records in it. S21: after Remove deleted Shyft's hidden
    note (D42), a new Shyft must still recognise its own home, records and all."""
    return all(item.name in (words.ABOUT_FILE, words.RECORDS_FOLDER) for item in place.iterdir())


def _problem(holder, place, user, old=None):
    """Why this place can't hold the home at all, or None. `old`: the home as it is now."""
    if not holder.is_dir():
        return words.NO_FOLDER
    if holder.parent == holder:
        return words.WHOLE_FOLDER
    for own in (schema.ROOT, Path(user) / "Shyft"):
        if sync_check.inside(place, own, os.path):
            return words.SHYFT_OWN
    if place.exists() and not place.is_dir():
        return words.NOT_A_FOLDER
    if place.is_dir() and place != old and not _ours(place):
        return words.NOT_OURS
    return None
