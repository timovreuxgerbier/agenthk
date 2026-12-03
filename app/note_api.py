# app/note_api.py — Lane: Ana. Bloop's note and the Nook, for the screens (contract: docs/note_contract.md, S30).
# Everything goes through Sphinx's calls: harness/note_calls.py, harness/nook_calls.py and the command
# note.py. This file only passes things along: it builds no path, names no file, changes nothing (D38).
# Each answer is (HTTP code, body). Bodies hold ids and the team's plain words: never a path.
# Rules the screens rely on (from the contract):
#   - only the review of the run that just finished in this window (as for the review itself);
#   - Bloop's question comes first, and the answer is the person's: "yes" or "no", never a default;
#   - note.py runs as a job: one at a time, Stop ends it; what it made is asked of note_result afterwards;
#   - a model's copy is text: the screens show it as text, never as markup.

import json

from app import jobs, review_api

NOTE = "note.py"   # Sphinx's command, in the project folder (tests point this at a stand-in)
NO_NOOK_YET = "This version of Shyft can't make its home yet."
NOT_READY = "This version of Shyft can't make notes yet."


def note_calls():
    try:
        from harness import note_calls as calls
    except ImportError:
        return None
    return calls


def nook_calls():
    try:
        from harness import nook_calls as calls
    except ImportError:
        return None
    return calls


# ---- The Nook (Setup's fourth row) ----
def nook_state():
    c = nook_calls()
    if c is None:
        return 200, {"state": "cannot", "words": NO_NOOK_YET, "question": "", "yes": "", "no": ""}
    return 200, c.nook_state()


def make_nook():
    c = nook_calls()
    if c is None:
        return 409, {"error": NO_NOOK_YET}
    if jobs.busy():
        return 409, {"error": review_api.BUSY}
    try:
        return 200, c.make_nook()
    except Exception:   # noqa: BLE001 (never a crash's words or a path on the screen)
        return 500, {"error": "Shyft couldn't make its home. Nothing else changed."}


# ---- Bloop's note ----
def _ready(item_id):
    """(None, calls) when a note may be asked about, else (an answer, None)."""
    c = note_calls()
    if c is None:
        return (409, {"error": NOT_READY}), None
    if jobs.review_run() is None:
        return (409, {"error": review_api.NO_RUN}), None
    if not item_id:
        return (400, {"error": "Which screenshot?"}), None
    return None, c


def question(item_id):
    """Bloop's question and its two answers, or the team's words for why no note can be made."""
    answer, c = _ready(item_id)
    if answer:
        return answer
    try:
        return 200, c.note_question(item_id)
    except c.Refused as why:
        return 409, {"error": str(why)}
    except Exception:   # noqa: BLE001
        return 500, {"error": review_api.WENT_WRONG}


def result(item_id):
    answer, c = _ready(item_id)
    if answer:
        return answer
    return 200, c.note_result(item_id)


def start(body):
    """body: {"id": item id, "answer": "yes" or "no"}, the person's own answer to Bloop's question."""
    try:
        asked = json.loads(body.decode("utf-8")) if body else {}
    except ValueError:
        asked = {}
    item_id, said = str(asked.get("id") or ""), asked.get("answer")
    if said not in ("yes", "no"):
        return 400, {"error": "Bloop needs your answer first."}
    answer, c = _ready(item_id)
    if answer:
        return answer
    why, status = jobs.model_check()
    if why and said == "no":   # with "yes" nothing reads, so no model is needed
        return 409, {"error": why}
    zippy = status["models"][0]["name"]   # Bloop reads on Zippy's measured build (D65), by the name it's under
    started, job = jobs.start_quiet("note", [jobs.sys.executable, "-u", NOTE, item_id, said, "--bloop", zippy],
                                    item=item_id, answer=said)
    return (200, job) if started else (409, {"error": job})
