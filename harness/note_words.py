# harness/note_words.py — Lane: Sphinx; the words are Raaghavi's to rewrite. S30 (Dec 1): every sentence
# Bloop's note says, in one place, so the words can change without touching the logic
# (harness/note_make.py, harness/note_calls.py). The screens get them through note_calls.
#
# Raaghavi's words (Dec 1), with three changes Sphinx ruled the same day:
#   "I'll try to keep its words" (on her real screenshots about 15 of 38 gave no note);
#   "I can miss things" on every note (D74: Bloop doesn't reliably catch passwords on real screenshots);
#   "have a quick read before you share it" kept, though it asks the person to check (D52).
# PLACEHOLDER marks words nobody has written yet.

from harness import home_words, words_check

QUESTION = "Does this show a password, card, bank, ID or sign-in screen?"   # D74, Sphinx's wording
YES = "Yes, leave it"                                                       # PLACEHOLDER
NO = "No, copy its words"                                                   # PLACEHOLDER
TELL = "Bloop will try to copy its words into a note. The picture stays as it is."   # PLACEHOLDER

BLOOP_LINE = "Pick a screenshot and I'll try to keep its words in a note for you."
ONE_BREATH = "Zippy guards, Rick names, Bloop keeps the words you picked."

# What a person sees inside the brackets, one per kind the words check hides (Raaghavi).
LABEL = {"card_number": "card number", "bank_account": "bank number", "government_id": "ID number",
         "password": "password", "key_or_token": "secret key", "one_time_code": "one-time code"}
ONE = {"card_number": "a card number", "bank_account": "a bank number", "government_id": "an ID number",
       "password": "a password", "key_or_token": "a secret key", "one_time_code": "a one-time code"}
PLURAL = {"card_number": "card numbers", "bank_account": "bank numbers", "government_id": "ID numbers",
          "password": "passwords", "key_or_token": "secret keys", "one_time_code": "one-time codes"}

NOT_LOOKED_FOR = ("I don't look for names, phone numbers, addresses, private messages or health details. "
                  "Those are yours to check.")
CAN_MISS = "I can miss things, and "
NOTHING_HIDDEN = "I didn't hide anything here. I can miss things, so have a quick read before you share it."
COPY_LINE = "The picture is the original. This note is a copy of its words."   # PLACEHOLDER (D52)
PICTURE = "Picture: "

WHERE = "In " + home_words.NAME + ", in the Notes folder."                                # PLACEHOLDER

# Why there is no note (note_result's "why").
SAID_YES = "You said this shows a password, card, bank, ID or sign-in screen, so Bloop left it alone."
COULD_NOT_READ = "Bloop couldn't read this one. Nothing was saved, and the picture is unchanged."
WHY = {"said_yes": SAID_YES, "could_not_read": COULD_NOT_READ}

# Refusals (note_calls.Refused): nothing happened.
NO_HOME = "Notes live in " + home_words.NAME + ", and it isn't on this computer yet, so Bloop can't make one."
UNKNOWN = "That screenshot isn't in the newest review."
LOCKED = "Zippy locked this one, so Bloop never reads it."
CHANGED = "This screenshot changed or moved since the review, so Bloop left it alone. Run Shyft again."
NOT_OPEN = "Bloop only makes notes from screenshots Rick described."
HAS_NOTE = "This screenshot already has a note."
BAD_ANSWER = "Bloop needs a yes or a no."


def label(kind):
    return "[hidden: " + LABEL.get(kind, "secret") + "]"


def _count(kind, n):
    return str(n) + " " + (LABEL.get(kind, "secret") if n == 1 else PLURAL.get(kind, "secrets"))


def hidden_list(counts):
    """[{"what", "count"}] in plain words, most serious first (the words check's own order)."""
    return [{"what": ONE[k] if counts[k] == 1 else PLURAL[k], "count": counts[k]}
            for k in words_check.KINDS if counts.get(k)]


def first_line(counts):
    """What Bloop hid, or that he hid nothing."""
    parts = [_count(k, counts[k]) for k in words_check.KINDS if counts.get(k)]
    if not parts:
        return NOTHING_HIDDEN
    said = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    one = sum(counts.values()) == 1
    return "I hid " + said + " here. " + ("It's" if one else "They're") + " still in the picture, though."


def lines(counts):
    """The note's own lines, in the order shown under every note."""
    second = CAN_MISS + NOT_LOOKED_FOR if any(counts.values()) else NOT_LOOKED_FOR
    return [first_line(counts), second, COPY_LINE]
