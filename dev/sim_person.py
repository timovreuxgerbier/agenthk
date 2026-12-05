# dev/sim_person.py — S41 (D116): the made-up person of the learning simulation. DEV ONLY.
# FROZEN before any run (confirmed by Sphinx, Dec 5: "Confirmed with 2 looks"). Changing a word
# here after a run makes that run's verdict meaningless: a new habit means a new run.
#
# Her habit: she puts what KIND of thing it is first, in her own word for it, then keeps Rick's
# other words. Code checks it against the kind the made-up set recorded when each screenshot was
# made (dev/cases.py, seed 7). Rick can see the kind in every picture. Rick is never told a date.
#
# What she does with every review item (written down before the run):
# - Zippy locked it: she keeps it as it is (it is never named).
# - The code found an exact copy: To Be Deleted, as proposed.
# - Rick's action: she takes it as proposed, always. Names are the only thing there is to learn.
# - Rick proposed a name: if its first word is already her word, she approves it as it is.
#   Otherwise: her word first, then Rick's words without any of her twelve words, at most 6 words.
# - No name proposed: she leaves the name as it is.
# - A kind she has no word for (a private page Zippy missed): she approves Rick's proposal.

import re

WORDS = {
    "recipe": "recipe", "event": "event", "quote": "quote", "pricing": "pricing",
    "booking": "trip",        # flight, train and stay confirmations
    "notes": "notes",         # how-tos and checklists
    "place": "place",         # map listings
    "palette": "palette",
    "chart": "stats",         # analytics charts
    "type": "font",           # type specimens
    "logo": "logo", "wireframe": "wireframe",
}
MAX_WORDS = 6


def word_for(kind):
    """Her word for a kind of screenshot, or None when she has none."""
    return WORDS.get(kind)


def words(name):
    return re.findall(r"[a-z0-9]+", str(name or "").lower())


def follows(kind, name):
    """True if this name already follows her habit for this kind."""
    mine, said = word_for(kind), words(name)
    return bool(mine) and bool(said) and said[0] == mine


def her_name(kind, shown):
    """The name she gives a screenshot of this kind when Rick shows her `shown`."""
    mine = word_for(kind)
    if not mine or not shown or follows(kind, shown):
        return shown
    rest = [w for w in words(shown) if w not in WORDS.values()]
    return "-".join([mine] + rest[:MAX_WORDS - 1])


def decide(item, kind):
    """(action, new_name) she chooses for one review item. new_name None: the name stays."""
    if item.get("state") == "locked":
        return "keep_image", None
    if item.get("state") == "copy":
        return "to_be_deleted", None
    action = item.get("action")
    if action == "to_be_deleted" or not item.get("new_name"):
        return action, None
    return action, her_name(kind, item["new_name"])
