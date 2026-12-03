# tests/test_nook_calls.py — Lane: Sphinx. S30 (Dec 1): the app's two Nook calls (harness/nook_calls.py).
# Throwaway folders only; the OneDrive check is a stand-in (as tests/test_home.py).
import shutil
import tempfile
import unittest
from pathlib import Path

from harness import home, home_words as words, nook_calls, sync_check as s

NO_SIGN = lambda folder: (s.NO_SIGN, None)          # noqa: E731
INSIDE = lambda folder: (s.INSIDE, None)            # noqa: E731
UNKNOWN = lambda folder: (s.UNKNOWN, "x reason")    # noqa: E731


class Nook(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.user = self.tmp / "user"
        self.user.mkdir()
        self.note = self.tmp / "hidden" / "home.json"

    def state(self, check=NO_SIGN):
        return nook_calls.nook_state(user=self.user, note=self.note, check=check)

    def make(self, check=NO_SIGN):
        return nook_calls.make_nook(user=self.user, note=self.note, check=check)

    def test_no_nook_gets_one_calm_offer_and_changes_nothing(self):
        asked = self.state()
        self.assertEqual(asked["state"], "offer")
        self.assertIn(words.NAME, asked["question"])
        self.assertTrue(asked["yes"] and asked["no"])
        self.assertEqual(list(self.user.iterdir()), [])
        self.assertFalse(self.note.exists())

    def test_yes_makes_it_where_home_cli_would_and_then_it_is_ready(self):
        made = self.make()
        self.assertTrue(made["made"])
        self.assertIn(words.SENTENCE, made["lines"])
        self.assertTrue((self.user / words.NAME / words.ABOUT_FILE).is_file())
        self.assertEqual(home.where(self.note), self.user / words.NAME)
        self.assertEqual(self.state()["state"], "ready")
        self.assertTrue(self.make()["made"])                        # asked again: nothing changes

    def test_inside_onedrive_or_unchecked_is_never_offered_or_made(self):
        for check, said in ((INSIDE, nook_calls.IN_ONEDRIVE), (UNKNOWN, nook_calls.UNCHECKED)):
            asked = self.state(check)
            self.assertEqual((asked["state"], asked["words"], asked["question"]), ("cannot", said, ""))
            made = self.make(check)
            self.assertEqual((made["made"], made["lines"]), (False, [said]))
        self.assertEqual(list(self.user.iterdir()), [])

    def test_an_unreadable_note_changes_nothing(self):
        self.note.parent.mkdir(parents=True)
        self.note.write_text("not json", encoding="utf-8")
        self.assertEqual(self.state()["words"], nook_calls.UNREADABLE)
        self.assertFalse(self.make()["made"])
        self.assertEqual(self.note.read_text(encoding="utf-8"), "not json")

    def test_a_nook_that_went_missing_is_offered_again(self):
        self.make()
        (self.user / words.NAME / words.ABOUT_FILE).unlink()
        (self.user / words.NAME).rmdir()
        self.assertEqual(self.state()["state"], "offer")
        self.assertTrue(self.make()["made"])
        self.assertTrue((self.user / words.NAME).is_dir())

    def test_onedrive_found_between_the_offer_and_the_yes_still_refuses(self):
        answers = iter([NO_SIGN, INSIDE, INSIDE])          # the offer saw no sign; home.make sees OneDrive
        made = self.make(check=lambda folder: next(answers)(folder))
        self.assertFalse(made["made"])
        self.assertFalse((self.user / words.NAME).exists())


if __name__ == "__main__":
    unittest.main()
