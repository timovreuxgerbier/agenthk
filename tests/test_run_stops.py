# tests/test_run_stops.py — Lane: Sphinx. S33 (D96): a run that a problem stops, or that never starts.
#   python3 -m unittest tests.test_run_stops
# Written and frozen BEFORE run.py was changed. Stand-in buddies, no model (tests/run_world.py).
# Before S33 run.py handed back 0 for every one of these, so a wrapper could only guess from words.

import io
import subprocess
import sys
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import run
from harness import run_calls
from tests.run_world import DONE, GONE, RunWorld

REPO = Path(__file__).resolve().parent.parent


def quiet(call, *args, **how):
    """(what the call hands back, what it printed)."""
    said = io.StringIO()
    with redirect_stdout(said):
        number = call(*args, **how)
    return number, said.getvalue()


class TestARunAProblemStops(RunWorld):
    def stopped(self, number, lines, done):
        self.assertEqual(number, 4)
        self.assertEqual([line for line in lines if line.startswith(DONE)], [])
        self.assertIn("  " + GONE, lines)                                # today's line, where the app finds it
        record = self.one_record()
        self.assertEqual((record["ended"], record["cap"], record["why"], record["done"], record["planned"]),
                         ("stopped_by_error", None, GONE, done, 2))
        self.assertIn(str(done) + " of 2", "\n".join(lines))
        answer = run_calls.run_result(record["run_id"])
        self.assertEqual((answer["state"], answer["why"], answer["done"]), ("stopped_by_error", GONE, done))

    def test_ollama_gone_before_any_answer(self):
        def gone(model, instructions, image):
            raise urllib.error.URLError("refused")
        number, lines = self.go(zippy=gone)
        self.stopped(number, lines, 0)

    def test_ollama_gone_after_one_screenshot(self):
        seen = []

        def once(model, instructions, image):
            seen.append(image.name)
            if len(seen) > 1:
                raise urllib.error.URLError("refused")
            return {"kind": "none", "confidence": 0.9}
        number, lines = self.go(zippy=once)
        self.stopped(number, lines, 1)


class TestWhatIsNotARun(RunWorld):
    def test_no_screenshots(self):
        number, said = quiet(run.propose, "rick", 3)
        self.assertEqual(number, 3)
        self.assertTrue(said.startswith("No screenshots found."), said)
        self.assertEqual(self.records(), [])                             # no run id, so nothing on record

    def test_a_review_run_without_the_made_up_set(self):
        self.load("real")
        number, said = quiet(run.propose, "rick", 3, review=True)
        self.assertEqual(number, 3)
        self.assertTrue(said.startswith("No review: "), said)
        self.assertEqual(self.records(), [])

    def test_a_missing_instructions_file(self):
        with mock.patch.object(run.context, "read_spec", return_value=None):
            number, said = quiet(run.propose, "rick", 3)
        self.assertEqual(number, 3)
        self.assertIn("Missing spec.md", said)
        self.assertEqual(self.records(), [])

    def test_words_run_py_cannot_use(self):
        with mock.patch.object(sys, "argv", ["run.py", "rick", "seven"]):
            number, said = quiet(run.main)
        self.assertEqual(number, 3)
        self.assertIn("seven", said)


class TestTheNumberLeavesRunPy(RunWorld):
    def test_main_hands_on_what_the_run_handed_back(self):
        with mock.patch.object(sys, "argv", ["run.py", "rick", "7"]), \
                mock.patch.object(run, "propose", return_value=5):
            self.assertEqual(run.main(), 5)

    def test_whoever_started_run_py_gets_the_number(self):
        ended = subprocess.run([sys.executable, str(REPO / "run.py"), "rick", "seven"], cwd=str(REPO),
                               capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(ended.returncode, 3, ended.stdout + ended.stderr)   # bad words: nothing is read or written
