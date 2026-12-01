# harness/note_make.py — Lane: Sphinx. S30 (Dec 1): one note, from one screenshot the person picked (D71).
#
# The order of the guards (D74 built in):
#   the person picks → Zippy's lock refuses (no note from locked) → Bloop's question, answered by the
#   person → Bloop copies (bloop.py) → the words check hides what it finds (rules v4, unchanged) →
#   the note says what was hidden and what Bloop doesn't catch → the picture stays beside the note (D52).
# "Yes" to the question: no model call, no note, the reason recorded. Bloop can't read: no note, said
# plainly, recorded (D93). Nothing of the person's is renamed, moved or changed (rule 5).

import time

from harness import bloop, note_calls, note_store, note_words as words, words_check


def hide(text):
    """(the text with what the check found replaced by Raaghavi's marks, {kind: count})."""
    findings = words_check.find(text)
    for one in sorted(findings, key=lambda h: h["start"], reverse=True):
        text = text[:one["start"]] + words.label(one["kind"]) + text[one["end"]:]
    return text, words_check.counts(findings)


def make(item_id, answer, model, copy=bloop.copy):
    """Returns note_calls.note_result(item_id) after the try. Raises note_calls.Refused before anything
    happens (nothing recorded), or pipeline.Stopped from Ollama or the cloud lock (nothing written)."""
    if answer not in ("yes", "no"):
        raise note_calls.Refused(words.BAD_ANSWER)
    review, item, picture = note_calls.item_for_note(item_id)
    run_id = review.get("run_id")
    if answer == "yes":
        note_store.record(run_id, item_id, "not_made", why="said_yes")
        return note_calls.note_result(item_id)
    started = time.time()
    text = copy(model, picture)
    seconds = round(time.time() - started, 1)
    if text is None:
        note_store.record(run_id, item_id, "not_made", why="could_not_read", seconds=seconds, model=model)
        return note_calls.note_result(item_id)
    hidden_text, counts = hide(text)
    body = hidden_text.rstrip() + note_store.SPLIT + "\n".join(words.lines(counts)) + "\n"
    name = note_store.write_note(picture, body, words.PICTURE)
    note_store.record(run_id, item_id, "made", hidden=counts, note=name, seconds=seconds, model=model)
    return note_calls.note_result(item_id)
