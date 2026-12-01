# tests/test_undo.py — Lane: Sphinx. S28 (D82): undo when the computer will not let a file move back.
#   python3 -m unittest tests.test_undo
# Works in a temporary folder; never touches screenshots/ or demo/. (Undo's first tests are in
# tests/test_execute.py and tests/test_records.py; that file is at its 150-line cap.)
# 1. Undo carries on past a refused file and says so in plain words; the receipt stays open.
# 2. Asked again, it tries only what is still out of place and says nothing untrue.
# 3. What it could never put back is "left alone", as before, and the receipt is closed.

import os
import tempfile
import unittest
from pathlib import Path

from harness import execute, ids, receipt, undo
from tests.review_world import held

NAMES = ["Screenshot (1).png", "Screenshot (2).png", "Screenshot (3).png"]


class TestUndo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "copies"
        self.folder.mkdir()
        for number, name in enumerate(NAMES):
            (self.folder / name).write_bytes(b"picture-" + bytes([number]))
        states = ["open", "open", "locked"]
        items = [{"id": ids.stable_id(self.folder / name, self.folder), "file": name, "state": state,
                  "kind": "none" if state == "open" else "bank_or_payment", "file_date": "2026-11-01"}
                 for name, state in zip(NAMES, states)]
        decisions = [{"id": items[0]["id"], "decision": "approve", "action": "keep_image", "new_name": "rent-receipt"},
                     {"id": items[1]["id"], "decision": "approve", "action": "keep_image", "new_name": "flight-booking"},
                     {"id": items[2]["id"], "decision": "approve", "action": "to_be_deleted"}]
        execute.apply(self.folder, self.folder, {"contract": "0.2", "run_id": "R1", "items": items},
                      {"contract": "0.2", "run_id": "R1", "decisions": decisions})

    def files(self):
        return sorted(p.name for p in self.folder.iterdir() if p.is_file())

    def test_undo_carries_on_past_a_refused_file_and_says_so_plainly(self):
        with held("flight-booking.png"):
            lines, path = undo.undo_last(self.folder)
        self.assertEqual(lines, ["Put back: a locked file",
                                 "Not put back yet: Screenshot (2).png. " + undo.NOT_YET,
                                 "Put back: Screenshot (1).png"])
        for word in ("Error", "Windows", "errno", "Permission"):
            self.assertNotIn(word, " ".join(lines))
        self.assertEqual(receipt.latest_open(self.folder)[0], path)           # still open: ask again
        self.assertNotIn("UNDONE", path.with_suffix(".txt").read_text(encoding="utf-8"))

    def test_asked_again_it_tries_only_what_is_still_out_of_place(self):
        with held("flight-booking.png"):
            undo.undo_last(self.folder)
        lines, path = undo.undo_last(self.folder)
        self.assertEqual(lines, ["Put back: Screenshot (2).png"])              # no "Left alone" about its own work
        self.assertEqual(self.files(), NAMES)
        self.assertEqual(undo.undo_last(self.folder), (None, None))
        self.assertIn("UNDONE", path.with_suffix(".txt").read_text(encoding="utf-8"))

    def test_a_file_changed_or_crowded_out_after_the_run_is_left_alone_and_the_receipt_closes(self):
        (self.folder / "rent-receipt.png").write_bytes(b"edited by the person after the run")
        (self.folder / "Screenshot (2).png").write_bytes(b"a new file that took the old name")
        lines, _ = undo.undo_last(self.folder)
        self.assertEqual(lines, ["Put back: a locked file",
                                 "Left alone: Screenshot (2).png (" + undo.NAME_TAKEN + ").",
                                 "Left alone: Screenshot (1).png (" + undo.MOVED_SINCE + ")."])
        self.assertEqual(undo.undo_last(self.folder), (None, None))

    def test_everything_already_back_is_said_once(self):
        with held("flight-booking.png"):
            undo.undo_last(self.folder)
        os.rename(self.folder / "flight-booking.png", self.folder / "Screenshot (2).png")   # put back by hand
        self.assertEqual(undo.undo_last(self.folder)[0], [undo.ALL_BACK])

    def test_a_run_that_changed_nothing_says_so(self):
        undo.undo_last(self.folder)
        items = [{"id": ids.stable_id(self.folder / NAMES[0], self.folder), "file": NAMES[0], "state": "open",
                  "kind": "none", "file_date": "2026-11-01"}]
        execute.apply(self.folder, self.folder, {"contract": "0.2", "run_id": "R2", "items": items},
                      {"contract": "0.2", "run_id": "R2", "decisions": [
                          {"id": items[0]["id"], "decision": "approve", "action": "keep_image"}]})
        self.assertEqual(undo.undo_last(self.folder)[0], [undo.NO_CHANGES])
