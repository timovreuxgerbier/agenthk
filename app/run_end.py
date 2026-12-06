# app/run_end.py - Lane: Ana. How a run ended, and the sentence the screens show (S33, D96, Dec 3).
# "Finished" comes from Shyft's own record of the run: Sphinx's harness/run_calls.run_result(run_id),
# asked once the run's process has ended, for any reason (docs/run_contract.md). Never from the
# printed line "Done. Total": a model's words can print a line like that.
# Builds no paths and reads no files (D38): it only asks run_result, as note_api asks note_result.

UNKNOWN_STOP = "The run stopped before the end, for a reason Shyft didn't expect."
NONE = {"state": "none", "why": "", "cap": None, "done": 0, "planned": 0}


def result(run_id):
    """Sphinx's run_result. Nothing on record (or no such call) is "none": never finished."""
    try:
        from harness import run_calls
    except ImportError:
        return dict(NONE)
    return run_calls.run_result(run_id)


def looked(short, done, planned, door=False):
    """What Rick and Zippy looked at. "The 7" or "every" only when done equals planned (Sphinx, Dec 3).
    door: the run read the person's own screenshots in the home's door (S43, claims sheet rows 26-28)."""
    if door:
        return _looked_door(short, done, planned)
    where = " in this short run" if short else ""
    if planned and done == planned:
        return ("Rick and Zippy looked at the %d made-up screenshots%s." % (planned, where) if short
                else "Rick and Zippy looked at every made-up screenshot.")
    return "Rick and Zippy looked at %d of the %d made-up screenshots%s." % (done, planned, where)


def _looked_door(short, done, planned):
    """The same sentence for the door: her own screenshots, the originals, never "made-up" or "copies"."""
    from harness import home_words as words
    where = words.DOOR + " in " + words.NAME
    if planned and done == planned:
        return ("Rick and Zippy looked at your %d newest screenshots in %s." % (planned, where) if short
                else "Rick and Zippy looked at every screenshot in %s." % where)
    return "Rick and Zippy looked at %d of your %d newest screenshots in %s." % (done, planned, where)


def ending(job, last_words):
    """The run's ending for the screens: {"state", "message", "review"}.
    state: "done" (finished), "capped" (a cap stopped it: a result, not a failure) or "failed".
    review: True when this run's own review may be shown (it said "Review saved" and holds some)."""
    r = result(job.get("run_id"))
    review = bool(job.get("review")) and r["done"] > 0
    if r["state"] == "finished":
        said = looked(job.get("short"), r["done"], r["planned"], job.get("door", False))
        if review:
            return {"state": "done", "review": True,
                    "message": said + " Nothing was moved yet: their suggestions are ready for you."}
        return {"state": "done", "review": False,
                "message": said + " Nothing was moved. " + (last_words or "There is no review for this run.")}
    if r["state"] == "stopped_by_cap":   # Sphinx's own words for which limit, and after how many
        rest = (" Nothing was moved yet: suggestions for the %d it looked at are ready for you." % r["done"]
                if review else " Nothing was moved.")
        return {"state": "capped", "review": review, "message": r["why"] + rest}
    why = (r["why"] if r["state"] == "stopped_by_error" else "") or last_words
    return {"state": "failed", "review": False,
            "message": (("The run stopped: " + why) if why else UNKNOWN_STOP) + " Nothing was moved."}
