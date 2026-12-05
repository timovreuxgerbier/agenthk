# tests/test_run_ending.py — Lane: Sphinx. S33 (D96): how a run ended, as ONE record that code reads.
#   python3 -m unittest tests.test_run_ending
# Written and frozen BEFORE run.py was changed. Why: a run stopped by a cap printed "Done.", and the
# app and the tester kit both repeated it as "finished" (Sophie's test, Dec 2). Printed sentences are
# for a person. Code reads the record (harness/run_ending.py) through one call (harness/run_calls.py),
# the way it already does for Bloop's note. Contract: docs/run_contract.md.
# No model and no run here: the record, its sentences, its exit number and its file.
# The call is in tests/test_run_result.py; whole runs are in test_run_ends.py and test_run_stops.py.

import json
import re
import unittest

from harness import caps, run_calls, run_ending, where_check
from tests.review_world import World

FIELDS = ("run_id", "ended", "cap", "done", "planned", "seconds", "time", "why")
GONE = "Can't reach Ollama. Start it (ollama serve), then run this again."
# Every line code still reads from a run (app/jobs.py at 79ef7de, installer/windows/run_test.ps1 at
# 7a3a3ce). A sentence of ours about the ending must never look like one, however it is reworded.
READ_BY_CODE = (re.compile(r"^Run (\S+): (\d+) screenshot\(s\), "),
                re.compile(r"^\[(\d+)/(\d+)\] .+? \.\.\. (Zippy is looking|locked, Pip skips it|Pip's turn)\s*$"),
                re.compile(r"^\s+Took [\d.]+ seconds"),
                re.compile(r"^\s*Stopped before .+: (call|time) limit reached"))
STARTS = ("Done. Total ", "Review saved: ", "No review: ", "CLOUD LOCK: ", "The model isn't downloaded.",
          "Ollama returned an error: ", "Can't reach Ollama.", "No screenshots found.", where_check.HEADING,
          "Pip is thinking", "Exact copy of ", "Pip took over 5 minutes")


def read_by_code(line):
    return any(pattern.match(line) for pattern in READ_BY_CODE) or line.strip().startswith(STARTS)


class TestTheRecord(unittest.TestCase):
    def test_three_endings_one_shape(self):
        done = run_ending.make("RUN-A", planned=7, done=7, seconds=9.14)
        capped = run_ending.make("RUN-A", planned=7, done=2, seconds=301.26, cap="time")
        broke = run_ending.make("RUN-A", planned=7, done=3, seconds=40, error=GONE)
        for record in (done, capped, broke):
            self.assertEqual(tuple(record), FIELDS)
        self.assertEqual((done["ended"], done["cap"], done["why"]), ("finished", None, ""))
        self.assertEqual((capped["ended"], capped["cap"], capped["done"], capped["planned"], capped["seconds"]),
                         ("stopped_by_cap", "time", 2, 7, 301.3))
        self.assertEqual((broke["ended"], broke["cap"], broke["why"], broke["done"]),
                         ("stopped_by_error", None, GONE, 3))

    def test_the_exit_number_is_zero_only_for_finished(self):
        finished = run_ending.make("R", planned=7, done=7, seconds=1)
        capped = run_ending.make("R", planned=7, done=2, seconds=1, cap="calls")
        broke = run_ending.make("R", planned=7, done=2, seconds=1, error=GONE)
        self.assertEqual([run_ending.exit_number(r) for r in (finished, capped, broke)], [0, 5, 4])
        self.assertEqual(run_ending.NOT_STARTED, 3)      # 1 and 2 stay Python's own (a crash, bad usage)

    def test_a_finished_run_keeps_todays_sentence_word_for_word(self):
        record = run_ending.make("R", planned=7, done=7, seconds=9.14)
        self.assertEqual(run_ending.lines(record, "Nook"), ["Done. Total 9.1 seconds. Trace saved in Nook."])

    def test_a_finished_run_says_how_many_got_no_answer(self):
        lines = run_ending.lines(run_ending.make("R", planned=7, done=6, seconds=9.14), "Nook")
        self.assertEqual(lines[0], "Done. Total 9.1 seconds. Trace saved in Nook.")
        self.assertEqual(len(lines), 2)
        self.assertIn("6 of 7", lines[1])
        self.assertFalse(read_by_code(lines[1]), lines[1])

    def test_a_cap_never_says_done_and_says_which_limit_and_how_many(self):
        for cap, words in (("time", "time limit"), ("calls", "call limit")):
            lines = run_ending.lines(run_ending.make("R", planned=7, done=2, seconds=301.26, cap=cap), "Nook")
            said = " ".join(lines)
            for part in (words, "2 of 7", "301.3 seconds", "Nook"):
                self.assertIn(part, said)
            for line in lines:
                self.assertFalse(read_by_code(line), line)

    def test_a_problem_keeps_its_own_line_and_adds_how_far_the_run_got(self):
        lines = run_ending.lines(run_ending.make("R", planned=7, done=3, seconds=40, error=GONE), "Nook")
        self.assertEqual(lines[0], "  " + GONE)          # today's line, word for word: the app shows it
        self.assertIn("3 of 7", " ".join(lines[1:]))
        for line in lines[1:]:
            self.assertFalse(read_by_code(line), line)


class TestTheFile(World):
    def test_one_line_per_run_beside_the_trace_and_nothing_is_rewritten(self):
        first = run_ending.make("RUN-A", planned=7, done=7, seconds=9.14)
        second = run_ending.make("RUN-B", planned=7, done=2, seconds=301.26, cap="time")
        self.assertTrue(run_ending.save(first))
        path = run_ending.runs_file()
        self.assertEqual(path, self.trace.with_name("runs.jsonl"))
        before = path.read_bytes()
        self.assertTrue(run_ending.save(second))
        self.assertTrue(path.read_bytes().startswith(before))            # added to: the first line is untouched
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows, [first, second])
        self.assertEqual([tuple(row) for row in rows], [FIELDS, FIELDS])

    def test_a_record_that_cannot_be_written_stops_nothing(self):
        self.trace.with_name("runs.jsonl").mkdir()                       # the computer refuses the write
        self.assertFalse(run_ending.save(run_ending.make("RUN-A", planned=7, done=7, seconds=9.14)))
        self.assertEqual(run_calls.run_result("RUN-A")["state"], "none")


class TestWhichCap(unittest.TestCase):
    def test_reached_is_one_fixed_word_and_agrees_with_the_sentence(self):
        now = [0.0]
        limits = caps.RunCaps(max_calls=2, max_seconds=300, clock=lambda: now[0])
        self.assertEqual((limits.reached(), limits.check()), (None, None))
        now[0] = 300
        self.assertEqual((limits.reached(), limits.check()), ("time", "time limit reached (300 seconds per run)"))
        limits.record_call()
        limits.record_call()                               # both reached now: the one check() names first
        self.assertEqual((limits.reached(), limits.check()), ("calls", "call limit reached (2 model calls per run)"))
