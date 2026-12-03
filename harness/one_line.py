# harness/one_line.py — Lane: Sphinx. S34, tripwire 15 (tests: tests/test_one_line.py, frozen first).
# Text Shyft didn't write goes through one_line() before it is printed: a model's words, a file's
# name, Ollama's own error text. Ana's app and the tester kit read run.py's printed lines to follow a
# run, so a line break inside outside text could print a line that looks like Shyft's own
# ("Done. Total ...", "Can't reach Ollama."). S33 showed it with a hand-made proposal.
#
# What happens to each character:
#   a line break of any kind  -> one visible mark (a wall of breaks becomes one mark)
#   a tab                     -> a space
#   anything else invisible   -> dropped: terminal escapes, right-to-left overrides, zero-width
#                                marks, and half characters (which crash a print on a UTF-8 terminal)
#   everything else           -> unchanged: accents, emoji, any script
# Shyft's own sentences never go through here, so they stay word for word.

import unicodedata

BREAK = "\u23ce"     # the return-key mark; a person sees that the text had a line break there
LINE_BREAKS = "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"   # every break str.splitlines() knows
INVISIBLE = ("Cc", "Cf", "Cs", "Zl", "Zp")             # controls, formats, half characters, separators


def one_line(value):
    """str(value) as one printable line. Never raises for any value whose str() works."""
    kept = []
    for character in str(value):
        if character in LINE_BREAKS:
            if not kept or kept[-1] != BREAK:
                kept.append(BREAK)
        elif character == "\t":
            kept.append(" ")
        elif unicodedata.category(character) not in INVISIBLE:
            kept.append(character)
    return "".join(kept)
