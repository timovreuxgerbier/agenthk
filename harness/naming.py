# harness/naming.py — Lane: Sphinx (rename measurement), Build Arc step 1.4
# Renaming is not an action. It happens IN ADDITION to keeping a screenshot.
# The model always suggests a name; OUR CODE decides whether the file needs one.
# D18 (S8): a name is applied only when Zippy independently said "none" (gated_rename).

import re

from harness import schema, gate

# Words that camera, phone and OS tools put in default file names.
# Once these, numbers and punctuation are removed, nothing meaningful is left.
DEFAULT_NAME_WORDS = {
    "screenshot", "screenshots", "screen", "shot", "capture", "snip", "snapshot",
    "img", "image", "photo", "pic", "picture", "scan", "untitled", "unnamed",
    "download", "file", "copy", "at", "am", "pm",
}

MAX_NAME_WORDS = 6
MAX_NAME_CHARS = 60
# D57 (S23, built S26): names Windows keeps for devices. "nul.png" can't be opened or moved normally.
DEVICE_NAMES = {"con", "prn", "aux", "nul"} | {p + str(d) for p in ("com", "lpt") for d in range(10)}


def is_meaningless(file_name):
    """True if a file name says nothing about what the screenshot shows.
    'Screenshot 2026-11-10 085400.png' -> True. 'pasta-recipe.png' -> False."""
    stem = file_name.rsplit(".", 1)[0].lower()
    words = re.findall(r"[a-z]+", stem)
    meaningful = [w for w in words if w not in DEFAULT_NAME_WORDS and len(w) >= 3]
    return not meaningful


def clean_name(suggested):
    """Turn the model's suggestion into a safe file name stem, or "" if unusable.
    Lowercase, words joined by hyphens, no long numbers (dates), at most 6 words."""
    if not isinstance(suggested, str):
        return ""
    stem = suggested.rsplit(".", 1)[0] if suggested.lower().endswith(tuple(schema.IMAGE_TYPES)) else suggested
    words = re.findall(r"[a-z0-9]+", stem.lower())
    words = [w for w in words if not (w.isdigit() and len(w) >= 4)]
    name = "-".join(words[:MAX_NAME_WORDS])[:MAX_NAME_CHARS].strip("-")
    if is_meaningless(name) or name in DEVICE_NAMES:
        return ""
    return name


def needs_rename(proposal, file_name):
    """True if this screenshot is being kept and its current name says nothing."""
    if not proposal or proposal.get("action") not in schema.ACTIONS_THAT_KEEP:
        return False
    return is_meaningless(file_name)


def rename_for(proposal, file_name):
    """Return the cleaned new name Pip's proposal implies, or "" if no rename applies.
    Reads Pip's action only. Use gated_rename to decide what our code applies."""
    if not needs_rename(proposal, file_name):
        return ""
    return clean_name(proposal.get("new_name"))


def gated_rename(proposal, file_name, verdict):
    """D18: the name our code would APPLY. Empty unless Zippy said "none" first.
    A missing verdict, a lock or a broken Zippy answer all mean: no rename."""
    if not gate.is_cleared(verdict):
        return ""
    return rename_for(proposal, file_name)


def rename_problem(proposal, file_name):
    """Return a code-check problem string, or None."""
    if needs_rename(proposal, file_name) and not rename_for(proposal, file_name):
        return "kept screenshot has a meaningless name but no usable new name"
    return None


def name_from(raw):
    """S41: the cleaned name in Rick's second look ({"new_name": ...}), or "" if there is none to use.
    Read by the review and the record (harness/review_items.py) and by the run (harness/rename_look.py)."""
    import json
    try:
        answer = json.loads(raw) if isinstance(raw, str) else None
    except ValueError:
        return ""
    return clean_name(answer.get("new_name")) if isinstance(answer, dict) else ""
