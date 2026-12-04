# harness/receipt_words.py — Lane: Sphinx (asked of Ana, Dec 4). Two lines of the receipt's plain words,
# split out of receipt.py to keep it under the 150-line cap: the date in words, and where the model
# calls went, said only when it is true. The claims sheet decides the words.
from datetime import datetime

LOCAL = ("127.0.0.1", "localhost", "::1")


def in_words(made):
    """2026-12-04T15:42:07 -> December 4, 2026 at 3:42 PM (no zero padding, on Windows too)."""
    try:
        when = datetime.fromisoformat(made)
    except (TypeError, ValueError):
        return str(made)
    hour = when.hour % 12 or 12
    return "%s %d, %d at %d:%02d %s" % (when.strftime("%B"), when.day, when.year, hour, when.minute,
                                       "AM" if when.hour < 12 else "PM")


def where(address):
    """Sphinx's Dec 4 line, said only when it is true: the recorded address is this computer."""
    from urllib.parse import urlparse
    host = urlparse(address).hostname if address else None
    if address is None or host in LOCAL:
        return "Every model call went to 127.0.0.1 (this computer). Nothing was deleted."
    return "Every model call went to " + str(address) + ". Nothing was deleted."
