# app/review_api.py — Lane: Ana. Stage 3 of the Windows app plan: the review of a real run, Apply and Undo.
# Everything here goes through Sphinx's harness/app_calls.py (stage 0.4, contract section 6). This file
# only passes things along: it builds no path, names no folder or file, and changes nothing itself (D38).
# Each answer is (HTTP code, body). Bodies hold ids, counts and the team's plain words: no paths.
# Rules from the contract that the screens rely on:
#   - The screens see a review only when it is the review of the run that just finished in this window
#     (its run_id matches that run's first line). A stopped run leaves the old review: never shown.
#   - "Nothing changed" is app_calls.Refused, with words ready for the screen: answered as 409.
#   - Apply and Undo wait while Shyft is busy downloading or sorting, and a run waits for them.

import json
import threading

from app import jobs

BUSY = "Shyft is busy. Wait for it to finish, or press Stop."
NO_RUN = "There's no review to show yet. Let Rick and Zippy look at the made-up screenshots first."
OLD = "This review is from an earlier run, so Shyft won't show it. Run Shyft again."
NOT_READY = "This version of Shyft can't apply changes yet."
WENT_WRONG = "Something went wrong, so Shyft stopped. If anything changed, Undo can put it back."
MAX_BODY = 2 * 1024 * 1024   # decisions for a few hundred screenshots fit easily


def calls():
    """Sphinx's calls, or None on code from before stage 0.4."""
    try:
        from harness import app_calls
    except ImportError:
        return None
    return app_calls


class _NoLock:   # code from before stage 0.4: nothing can be in the middle of a change
    def __enter__(self):
        return self

    def __exit__(self, *problem):
        return False


def lock():
    """The lock Apply and Undo share (Sphinx, stage 0.4)."""
    c = calls()
    return c.LOCK if c is not None else _NoLock()


_ending = threading.Lock()
_held_for_good = []


def hold_for_good():
    """For Quit and closing the window: wait for an Apply or Undo to finish, then keep the lock until the
    program ends, so no new Apply can start and be cut off by the exit (Sphinx, #25 review). The first
    caller takes it; later callers (Quit, then the end of main, or the window closing) don't wait again."""
    with _ending:
        if _held_for_good:
            return
        held, taken = lock(), threading.Event()

        def holder():   # a thread that only holds the lock, until the program ends: on every Python,
            held.__enter__()   # a lock taken by a short-lived thread (one request) could end with it
            taken.set()
            threading.Event().wait()
        threading.Thread(target=holder, daemon=True, name="shyft-ending").start()
        taken.wait()   # waits here for an Apply or Undo to finish
        _held_for_good.append(held)


def review(read_review):
    """The newest review, only if it belongs to the run that just finished here. read_review() gives the
    newest review.json (through harness/records), or None."""
    run_id = jobs.review_run()
    if run_id is None:
        return 404, {"error": NO_RUN}
    found = read_review()
    if found is None or found.get("run_id") != run_id:
        return 404, {"error": OLD}
    return 200, found


def picture(item_id, show_locked):
    """(code, bytes or error, kind). Only for the review of the run that just finished here."""
    c = calls()
    if c is None or jobs.review_run() is None or not item_id:
        return 404, {"error": "No picture."}, None
    got = c.review_picture(item_id, show_locked=show_locked)
    if got is None:
        return 404, {"error": "No picture."}, None
    data, kind = got
    return 200, data, {"png": "image/png", "jpg": "image/jpeg"}.get(kind, "application/octet-stream")


def _change(what, *args):
    c = calls()
    if c is None:
        return 409, {"error": NOT_READY}
    if jobs.busy():
        return 409, {"error": BUSY}
    try:
        return 200, getattr(c, what)(*args)
    except c.Refused as why:
        return 409, {"error": str(why)}
    except Exception:   # noqa: BLE001 (never a crash's words or a path on the screen)
        return 500, {"error": WENT_WRONG}


def apply(body):
    """body: the bytes the screen sent, {"contract", "run_id", "decisions"}."""
    if jobs.review_run() is None:
        return 409, {"error": NO_RUN}
    try:
        decisions = json.loads(body.decode("utf-8"))
    except ValueError:
        return 400, {"error": "Shyft could not read these decisions, so nothing changed."}
    if not isinstance(decisions, dict) or decisions.get("run_id") != jobs.review_run():
        return 409, {"error": OLD}
    return _change("apply_decisions", decisions)


def undo():
    return _change("undo_last")


def can_undo():
    c = calls()
    return 200, {"can_undo": bool(c is not None and c.can_undo())}
