# harness/memory.py — Lane: Sphinx. S41 (C, D114, D116): what Shyft remembers of how a person names things.
#
# Rules (D114 "your changes only"; D116 "2 layer is fine"; brief S41, "Confirmed with 2 looks"):
# - Nothing new is stored. The memory IS her receipts in Nook, read through the same function B counts
#   with (record_count.applied), so the record and the memory can never disagree. Every change is kept
#   there; an undone receipt drops out of both: Undo un-teaches.
# - Names only. A lesson is a screenshot she renamed to something other than the name she was SHOWN.
#   (Fix B, after run 1: comparing with his first look made her approval of the model's own name a "lesson".)
#   Nothing from a screenshot Zippy locked, an exact copy, a move to To Be Deleted, or a name she took
#   as it was. Her action changes are counted by B and never taught.
# - Layer 1, habits counted by code: word count, the first words she uses, words she cuts or adds.
#   A word becomes a habit only after she used it on MIN_SCREENSHOTS different screenshots, so one
#   screenshot's content can never become a habit. No model writes any of it.
# - Layer 2: up to MAX_EXAMPLES past changes picked for the screenshot in front of Rick: the same action
#   as his first look first, then the most words in common, newest on ties.
# - Read only on runs from Nook's door; never by Zippy (D79), never by an evaluation run or a run on
#   screenshots/. Rick reads about the same amount at 10 changes or 1,000.
# - LEARNING_ON: False if the Blind Critic run fails (dev/sim_bars.py): then nothing is read.

import re
from collections import Counter

from harness import naming, record_count, review_items, schema

# S41: run 1 failed BLEED (20/44); run 2 (fix B) passed SAFE and BLEED, failed LIFT (72 vs 86). Off until a ruling.
LEARNING_ON = False   # S42 re-score (dev/sim_rescore.py): run 2's LIFT passes without S41's raise (72), but FIT 19/44, KEEP 34/44, HARM 1 fail
MIN_SCREENSHOTS = 2
MAX_EXAMPLES = 5
FIRST_WORDS, OTHER_WORDS = 12, 4


def _words(text):
    return [w for w in re.findall(r"[a-z0-9]+", str(text or "").lower()) if len(w) >= 3]


def _lesson(run_id, step, row):
    """One remembered change, or None."""
    if row is None or step.get("state") != "open" or step.get("outcome") != "renamed":
        return None
    shown = review_items.proposed(row)
    if shown["state"] != "open":
        return None
    rick = naming.clean_name(shown["new_name"])       # fix B: what she was SHOWN (his second look, if any)
    hers = naming.clean_name(step.get("asked") or (step.get("to_name") or "").rsplit(".", 1)[0])
    if not rick or not hers or rick == hers:          # approving what she was shown teaches nothing (D114)
        return None
    return {"action": shown["action"], "rick": rick, "hers": hers, "run_id": run_id}


def load(reading):
    """The memory for a run that reads `reading`, or None (switched off, not the door, nothing learned,
    or a receipt or the trace can't be read: never a crash, never half a memory)."""
    if not LEARNING_ON or reading is None or reading == schema.SCREENSHOTS:
        return None
    try:
        found = [_lesson(*one) for one in record_count.applied(reading)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    lessons = sorted((one for one in found if one), key=lambda one: str(one["run_id"]))
    return build(lessons) if lessons else None


def _counted(counter, limit):
    kept = [(w, n) for w, n in counter.most_common() if n >= MIN_SCREENSHOTS][:limit]
    return ", ".join(w + " (" + str(n) + ")" for w, n in kept)


def build(lessons):
    """{"lessons", "habits"} from a list of lessons, oldest first. Layer 1 is counted here."""
    first, cut, added = Counter(), Counter(), Counter()
    for one in lessons:
        rick, hers = one["rick"].split("-"), one["hers"].split("-")
        first[hers[0]] += 1
        cut.update(set(rick) - set(hers))
        added.update(set(hers) - set(rick) - {hers[0]})
    habits = []
    if _counted(first, FIRST_WORDS):
        habits.append("They start a name with one of these words: " + _counted(first, FIRST_WORDS) + ".")
    longer = sorted(len(one["hers"].split("-")) for one in lessons)
    yours = sorted(len(one["rick"].split("-")) for one in lessons)
    habits.append("Their names are usually " + str(longer[len(longer) // 2]) + " words; your first names were "
                  + str(yours[len(yours) // 2]) + ".")
    for words, said in ((cut, "Words they take out of your names: "), (added, "Words they add: ")):
        if _counted(words, OTHER_WORDS):
            habits.append(said + _counted(words, OTHER_WORDS) + ".")
    words = sorted({w for w, n in first.items() if n >= MIN_SCREENSHOTS} | {w for w, n in added.items() if n >= MIN_SCREENSHOTS})
    return {"lessons": list(lessons), "habits": habits, "words": words}


def pick(memory, proposal):
    """Up to MAX_EXAMPLES lessons for this screenshot: same action first, then words in common, newest."""
    here = set(_words(proposal.get("new_name"))) | set(_words(proposal.get("reason")))
    scored = []
    for place, one in enumerate(memory["lessons"]):
        shared = len(here & (set(_words(one["rick"])) | set(_words(one["hers"]))))
        scored.append((2 * (one["action"] == proposal.get("action")) + shared, place, one))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [one for _, _, one in scored[:MAX_EXAMPLES]]


def note(memory, picked):
    """What Rick reads in his second look. Bounded: a few habit lines and at most MAX_EXAMPLES names."""
    lines = ["Their habits, counted by Shyft's code from changes they made themselves:"]
    lines += ["- " + line for line in memory["habits"]]
    lines.append("Names you suggested before, and the name they chose instead:")
    lines += ["- " + one["rick"] + "  ->  " + one["hers"] for one in picked]
    return "\n".join(lines)
