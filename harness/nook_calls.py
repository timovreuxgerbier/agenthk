# harness/nook_calls.py — Lane: Sphinx. S30 (Dec 1, after Ana found it): the two calls Ana's app makes so a
# person can make their Nook from Setup, without a terminal. Before this, only home_cli could.
#
#   nook_state()   is there a Nook, and may Shyft offer to make one? Changes nothing.
#   make_nook()    makes it in the proposed place (the user folder), after the person said yes.
#
# Rules kept from home_cli (S20, D34): Shyft never PROPOSES a place that fails the OneDrive check. So the
# app only offers when the check finds no sign of OneDrive; inside OneDrive or unchecked, it says why and
# offers nothing (choosing another place stays a terminal job for now). home.make itself refuses too.
# What comes back: plain words, the user folder written as "your user folder", never a user name.
# The words are Raaghavi's to rewrite (PLACEHOLDER).

from harness import home, home_words as words, sync_check

QUESTION = ("Shyft keeps its records and notes in a folder called " + words.NAME
            + ", in your user folder. Make it?")                                     # Ana's, PLACEHOLDER
YES, NO = "Make " + words.NAME, "Not now"                                           # PLACEHOLDER
IN_ONEDRIVE = ("Your user folder is inside OneDrive, so Shyft won't make " + words.NAME
               + " there on its own. Choosing another place isn't in the app yet.")  # PLACEHOLDER
UNCHECKED = ("Shyft couldn't check whether your user folder is copied by OneDrive, so it won't make "
             + words.NAME + " there on its own.")                                    # PLACEHOLDER
UNREADABLE = "Shyft can't read its note of where " + words.NAME + " is, so it changes nothing."


def nook_state(user=None, note=None, check=sync_check.check):
    """{"state": "ready" | "offer" | "cannot", "words", "question", "yes", "no"}. Never raises."""
    answer = {"state": "cannot", "words": "", "question": "", "yes": "", "no": ""}
    try:
        state, _ = home.state(note, check)
        if state in ("made", "by_request"):
            return dict(answer, state="ready", words=words.NAME + " is ready.")
        if state == "unreadable":
            return dict(answer, words=UNREADABLE)
        found, _ = check(home.proposed(user).parent)
    except (OSError, ValueError):
        return dict(answer, words=UNREADABLE)
    if found == sync_check.INSIDE:
        return dict(answer, words=IN_ONEDRIVE)
    if found != sync_check.NO_SIGN:
        return dict(answer, words=UNCHECKED)
    return dict(answer, state="offer", words=words.SENTENCE, question=QUESTION, yes=YES, no=NO)


def make_nook(user=None, note=None, check=sync_check.check):
    """{"made": True/False, "lines": plain words}. Makes only what nook_state() offered; never with
    --yes-onedrive or --yes-unchecked (those stay the person's own command)."""
    offered = nook_state(user, note, check)
    if offered["state"] == "ready":
        return {"made": True, "lines": [offered["words"]]}
    if offered["state"] != "offer":
        return {"made": False, "lines": [offered["words"]]}
    ok, lines = home.make(None, user=user, note=note, check=check)
    return {"made": bool(ok), "lines": list(lines)}
