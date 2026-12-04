# tests/test_receipt_words.py — the receipt's plain words (harness/receipt.py plain()), Dec 4:
# opened on camera, so each line is the claims sheet's. Run: python3 -m unittest tests.test_receipt_words
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harness import receipt  # noqa: E402

RECORD = {"made": "2026-12-04T15:42:07", "run_id": "r7-secret-id",
          "models": {"zippy": "zippy-model", "pip": "rick-model", "address": "http://127.0.0.1:11434/api/chat"},
          "steps": [{"state": "open", "outcome": "renamed", "from_name": "a.png", "to_name": "b.png"}]}


class Words(unittest.TestCase):
    def test_header_rick_first_date_in_words_no_run_id(self):
        lines = receipt.plain(RECORD).splitlines()
        self.assertEqual(lines[0], "Shyft receipt · December 4, 2026 at 3:42 PM")
        self.assertEqual(lines[1], "Rick: rick-model · Zippy: zippy-model.")
        self.assertNotIn("r7-secret-id", receipt.plain(RECORD)); self.assertNotIn("Pip", receipt.plain(RECORD))

    def test_this_computer_only_when_it_is(self):
        self.assertIn("Every model call went to 127.0.0.1 (this computer). Nothing was deleted.", receipt.plain(RECORD))
        far = dict(RECORD, models=dict(RECORD["models"], address="http://10.1.2.3:11434/api/chat"))
        self.assertNotIn("this computer", receipt.plain(far)); self.assertIn("10.1.2.3", receipt.plain(far))

    def test_undo_says_where_to_press(self):
        self.assertTrue(receipt.plain(RECORD).rstrip().endswith('To undo: open Shyft and press "Undo all of it" before your next run.'))
        self.assertNotIn("apply.py", receipt.plain(RECORD))

    def test_morning_and_midnight_hours(self):
        self.assertEqual(receipt._in_words("2026-01-02T00:05:00"), "January 2, 2026 at 12:05 AM")
        self.assertEqual(receipt._in_words("2026-01-02T12:30:00"), "January 2, 2026 at 12:30 PM")


if __name__ == "__main__":
    unittest.main()
