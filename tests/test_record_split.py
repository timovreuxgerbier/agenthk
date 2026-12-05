# tests/test_record_split.py — Lane: Sphinx. S41, the Aristotelian tripwire ("what a person changes most
# is the name"): B's "changed" split into names and actions. Counts only. Apply still prints ONE line
# (S40's B2 is unchanged); the split is asked for with  python3 -m harness.home_cli record
# Frozen before the code (log 31, bars R1 to R3).
#   python3 -m unittest tests.test_record_split

import io
from contextlib import redirect_stdout

from harness import app_calls, home_cli
from tests.door_world import DoorWorld
from tests.test_record_count import ANSWERS, KINDS, decisions


class TestSplit(DoorWorld):
    def setUp(self):
        super().setUp()
        self.review = self.door_review(kinds=KINDS, answers=ANSWERS)

    def test_changed_splits_into_names_and_actions(self):                             # R1
        from harness import record_count
        app_calls.apply_decisions(decisions(self.review))
        self.assertEqual(record_count.changes(self.door), {"names": 1, "actions": 1})   # 2 her name; 3 kept a delete
        self.assertEqual(record_count.count(self.door)["changed"], 2)

    def test_nothing_applied_is_zero_and_a_broken_trace_is_none(self):                 # R2
        from harness import record_count
        self.assertEqual(record_count.changes(self.door), {"names": 0, "actions": 0})
        app_calls.apply_decisions(decisions(self.review))
        with self.trace.open("a", encoding="utf-8") as log:
            log.write("{ not json\n")
        self.assertIsNone(record_count.changes(self.door))

    def test_the_record_command_prints_the_record_and_the_split(self):               # R3
        app_calls.apply_decisions(decisions(self.review))
        said = io.StringIO()
        with redirect_stdout(said):
            self.assertEqual(home_cli.main(["record"]), 0)
        lines = said.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2, lines)
        self.assertIn("5 decision(s)", lines[0])
        self.assertIn("1 name", lines[1])
        self.assertIn("1 action", lines[1])
