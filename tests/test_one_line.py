# tests/test_one_line.py — Lane: Sphinx. S34, tripwire 15. FROZEN before harness/one_line.py was written.
#   python3 -m unittest tests.test_one_line
# Text Shyft didn't write (a model's words, a file's name, Ollama's own error text) is printed through
# one_line(). Whatever it holds, it must come out as ONE line that nothing reading run.py can split:
# not Python's splitlines (the widest rule), not the app's own reader (universal newlines: \n, \r).
# Invisible tricks go too: terminal escapes, right-to-left overrides, zero-width marks, and halves
# of characters that would crash the print on a UTF-8 terminal.

import io
import unicodedata
import unittest

from harness.one_line import BREAK, one_line

TRICKS = ["\n", "\r", "\r\n", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"]
HIDDEN = ["\x00", "\x1b", "\x7f", "\u200b", "\u200d", "\u202e", "\u2066", "\ufeff", "\ud800", "\udfff"]


def safe(text):
    """True when nothing can split it and nothing in it is a control, format or broken character."""
    return (len(text.splitlines()) <= 1 and len(io.StringIO(text, newline=None).readlines()) <= 1
            and not any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in text))


class TestOneLine(unittest.TestCase):
    def test_every_line_break_becomes_the_visible_mark(self):
        for trick in TRICKS:
            with self.subTest(trick=repr(trick)):
                said = one_line("a" + trick + "Done. Total 1.0 seconds")
                self.assertTrue(safe(said), repr(said))
                self.assertIn(BREAK, said)
                self.assertTrue(said.startswith("a"))

    def test_hidden_characters_are_dropped(self):
        for trick in HIDDEN:
            with self.subTest(trick=repr(trick)):
                said = one_line("a" + trick + "b")
                self.assertEqual(said, "ab")

    def test_a_tab_is_a_space(self):
        self.assertEqual(one_line("a\tb"), "a b")

    def test_every_character_there_is(self):
        """All 1,114,112 code points, one at a time, between two letters."""
        for point in range(0x110000):
            said = one_line("a" + chr(point) + "b")
            if not safe(said):
                self.fail("U+%04X: %r" % (point, said))

    def test_the_output_always_prints_on_a_utf8_terminal(self):
        out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")      # errors="strict", like run.py's stdout
        print(one_line("reason \ud800 half a character"), file=out)
        out.flush()

    def test_ordinary_words_are_unchanged(self):
        for words in ("A pasta recipe.", "Café receipt, 12,50 €", "Flight to Lagos ✈️", "名前のメモ",
                      "rent-receipt", "Screenshot (1).png", "0.9", "", "شاشة"):
            with self.subTest(words=words):
                self.assertEqual(one_line(words), words)

    def test_anything_is_made_text_first(self):
        self.assertEqual(one_line(None), "None")
        self.assertEqual(one_line(0.9), "0.9")
        self.assertEqual(one_line(["a\nb"]), "['a\\nb']")      # str() of a list already escapes

    def test_a_long_run_of_breaks_stays_short(self):
        """A model can't push the next real line off the screen with a wall of breaks."""
        said = one_line("a" + "\n" * 5000 + "b")
        self.assertEqual(said, "a" + BREAK + "b")


if __name__ == "__main__":
    unittest.main()
