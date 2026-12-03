# tests/test_run_ends.py — Lane: Sphinx. S33 (D96): a whole run that finishes, or that a cap stops.
#   python3 -m unittest tests.test_run_ends
# Written and frozen BEFORE run.py was changed. Stand-in buddies, no model (tests/run_world.py).
# For each ending: the number run.py hands back, what it prints, and what is on record.
# The line the app and the kit read when a cap stops a run ("Stopped before ...") must not change.

import re
from unittest import mock

import run
from harness import caps, review_write, run_calls
from tests.run_world import DONE, PIP, RunWorld

CAPS = re.compile(r"^Stopped before .+: ((call|time) limit reached \(\d+ [a-z ]+ per run\))$")   # app/jobs.py


def reasons(lines):
    """The cap's reason as the app keeps it, from every "Stopped before" line of a run."""
    return [CAPS.match(line.strip()).group(1) for line in lines if line.strip().startswith("Stopped before")]


def said_done(lines):
    return [line for line in lines if line.startswith(DONE)]


class TestARunThatFinishes(RunWorld):
    def test_finished_says_done_once_and_is_on_record_under_the_id_it_printed(self):
        number, lines = self.go()
        self.assertEqual(number, 0)
        self.assertEqual(len(said_done(lines)), 1)
        record = self.one_record()
        self.assertEqual((record["ended"], record["cap"], record["done"], record["planned"]),
                         ("finished", None, 2, 2))
        self.assertTrue(any(line.startswith("Run " + record["run_id"] + ": 2 screenshot(s), ") for line in lines))
        self.assertEqual(run_calls.run_result(record["run_id"]),
                         {"state": "finished", "why": "", "cap": None, "done": 2, "planned": 2})
        self.assertEqual(len(self.trace.read_text(encoding="utf-8").splitlines()), 2)   # the trace gets no extra line

    def test_finished_counts_a_screenshot_that_got_no_answer(self):
        asked = []

        def slow_once(model, messages, shape=None):
            asked.append(model)
            if len(asked) == 1:
                raise TimeoutError()                     # Rick took too long on the first one: it is skipped
            return PIP
        number, lines = self.go(locked=None, pip=slow_once)
        self.assertEqual(number, 0)
        self.assertEqual(len(said_done(lines)), 1)
        record = self.one_record()
        self.assertEqual((record["ended"], record["done"], record["planned"]), ("finished", 1, 2))
        self.assertIn("1 of 2", "\n".join(lines))


class TestARunACapStops(RunWorld):
    def capped(self, number, lines, cap, reason, done):
        self.assertEqual(number, 5)
        self.assertEqual(said_done(lines), [])                           # the root of "finished" on a stopped run
        self.assertEqual(reasons(lines), [reason])                       # the app's and the kit's line: unchanged
        record = self.one_record()
        self.assertEqual((record["ended"], record["cap"], record["done"], record["planned"]),
                         ("stopped_by_cap", cap, done, 2))
        self.assertIn(str(done) + " of 2", "\n".join(lines))
        answer = run_calls.run_result(record["run_id"])
        self.assertEqual((answer["state"], answer["cap"], answer["done"], answer["planned"]),
                         ("stopped_by_cap", cap, done, 2))

    def test_the_call_cap_after_one_screenshot(self):
        number, lines = self.go(caps.RunCaps(max_calls=2))
        self.capped(number, lines, "calls", "call limit reached (2 model calls per run)", 1)

    def test_the_time_cap_before_the_first_screenshot(self):
        number, lines = self.go(caps.RunCaps(max_seconds=0))
        self.capped(number, lines, "time", "time limit reached (0 seconds per run)", 0)

    def test_the_time_cap_after_one_screenshot(self):
        now = [0.0]

        def slow(model, messages, shape=None):
            now[0] = 400.0                               # Rick's first answer uses up the run's 300 seconds
            return PIP
        number, lines = self.go(caps.RunCaps(clock=lambda: now[0]), locked=None, pip=slow)
        self.capped(number, lines, "time", "time limit reached (300 seconds per run)", 1)

    def test_a_capped_review_run_still_writes_the_review_of_what_it_got_through(self):
        number, lines = self.go(caps.RunCaps(max_calls=2), review=True)
        self.assertEqual(number, 5)
        saved = [line for line in lines if line.startswith(review_write.SAVED)]
        self.assertEqual(len(saved), 1)
        self.assertIn("1 screenshot(s)", saved[0])
        self.assertEqual(self.one_record()["ended"], "stopped_by_cap")


class TestTheRecordComesLast(RunWorld):
    def test_a_run_that_breaks_while_writing_its_review_leaves_no_record(self):
        with mock.patch.object(run.review_write, "after_run", side_effect=RuntimeError("broke")):
            with self.assertRaises(RuntimeError):
                self.go(review=True)
        self.assertEqual(self.records(), [])             # nothing on record: never "finished"
