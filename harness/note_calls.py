# harness/note_calls.py — Lane: Sphinx. S30 (Dec 1): the two quick calls Ana's app makes for Bloop's note.
# The long step (Bloop reading) is the command note.py, which the app starts and can stop like a run.
#
#   note_question(item_id)   Bloop's question and its two answers, or Refused (nothing happened)
#   note_result(item_id)     what became of the last try: "made", "not_made" or "none". Never raises.
#
# Same rules as app_calls (contract section 6): the NEWEST review only; an item id and nothing else in;
# ids and plain words out, never a path or a file name. No model call. The words: note_words.
# Contract: docs/note_contract.md.

from harness import app_calls, home, ids, note_words as words, note_store

Refused = app_calls.Refused


def item_for_note(item_id):
    """(review, item, the picture) for an item a note may be made from, or Refused in plain words.
    The same checks note.py makes before Bloop reads anything."""
    place = home.where()
    if place is None or not place.is_dir():
        raise Refused(words.NO_HOME)
    review, folder = app_calls._review()
    item = next((one for one in review.get("items", []) if one.get("id") == item_id), None)
    if item is None:
        raise Refused(words.UNKNOWN)
    if item.get("state") == "locked":
        raise Refused(words.LOCKED)                     # rule 1: never, whatever the app sends
    if item.get("state") != "open":
        raise Refused(words.NOT_OPEN)
    picture = folder / str(item.get("file"))
    if not picture.is_file() or ids.stable_id(picture, folder) != item_id:
        raise Refused(words.CHANGED)
    if note_store.made(item_id):
        raise Refused(words.HAS_NOTE)
    return review, item, picture


def note_question(item_id):
    item_for_note(item_id)
    return {"question": words.QUESTION, "yes": words.YES, "no": words.NO, "tell": words.TELL}


def note_result(item_id):
    """{"state", "why", "text", "hidden", "lines", "where"}."""
    answer = {"state": "none", "why": "", "text": "", "hidden": [], "lines": [], "where": ""}
    try:
        last = note_store.last(item_id)
        if last is None:
            return answer
        if last["outcome"] == "not_made":
            return dict(answer, state="not_made", why=words.WHY.get(last.get("why"), words.COULD_NOT_READ))
        text = note_store.read(last)
        if text is None:                                  # the note was moved or removed since
            return answer
        counts = last.get("hidden") or {}
        return dict(answer, state="made", text=text.split(note_store.SPLIT)[0], hidden=words.hidden_list(counts),
                    lines=words.lines(counts), where=words.WHERE)
    except (OSError, ValueError, KeyError, TypeError):
        return answer
