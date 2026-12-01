# tests/test_printed_lines.py — Lane: Sphinx. S28 (stage 0.4): the printed lines Ana's app reads.
#   python3 -m unittest tests.test_printed_lines
# Ana's app (app/jobs.py, PR #20) follows a run by reading run.py's own printed lines. If one of
# them is reworded, her app stops understanding the run and nothing else would say so.
# THE PATTERNS BELOW ARE COPIED FROM app/jobs.py (7c01d00). If a test here fails, do not just
# change the pattern: the app must change in the same step (tripwire 9, build-log-18).
# Thirteen lines she reads, and the two a --review run adds. No model needed: stand-in buddies.

import io
import json
import re
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

import run
from harness import caps, cloud_lock, pipeline, review_write, where_check
from tests.review_world import PNG, World

LABEL = re.compile(r"^\[(\d+)/(\d+)\] .+? \.\.\. (Zippy is looking|locked, Pip skips it|Pip's turn)\s*$")
TOOK = re.compile(r"^\s+Took [\d.]+ seconds")
OURS = ("CLOUD LOCK: ", "The model isn't downloaded.", "Ollama returned an error: ",
        "Can't reach Ollama.", "No screenshots found.")
CAPS = re.compile(r"^Stopped before .+: ((call|time) limit reached \(\d+ [a-z ]+ per run\))$")
DONE, NOTICE = "Done. Total ", "WHERE YOUR FILES ARE"
RUN_LINE = re.compile(r"^Run (\S+): (\d+) screenshot\(s\), ")       # the id her app compares with review.json
PIP = json.dumps({"reason": "A pasta recipe.", "new_name": "pasta-recipe", "why_saved_guess": "To cook it later.",
                  "action": "keep_text", "confidence": 0.9})


class TestPrintedLines(World):
    def lines(self, limits=None, **how):
        """Everything a run prints, with stand-in buddies. The second screenshot gets locked."""
        for number in (1, 2):
            (self.shots / ("Screenshot (" + str(number) + ").png")).write_bytes(PNG + bytes([number]))

        def zippy(model, instructions, image):
            return {"kind": "bank_or_payment" if "(2)" in image.name else "none", "confidence": 0.9}
        said = io.StringIO()
        patches = [mock.patch.object(pipeline.gate, "ask", zippy),
                   mock.patch.object(pipeline.router, "ask", lambda model, messages, shape=None: PIP),
                   mock.patch.object(pipeline.context, "build_messages", lambda *a: []),
                   mock.patch.object(run.where_check, "report")]
        if limits:
            patches.append(mock.patch.object(run.caps, "RunCaps", lambda: limits))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        with redirect_stdout(said):
            run.propose("rick", 10, zippy_model="zippy", **how)
        return said.getvalue().splitlines()

    def test_the_first_line_carries_the_run_id_and_the_last_ones_say_done(self):
        lines = self.lines(batch_mode=True)
        first = [RUN_LINE.match(line) for line in lines if line.startswith("Run ")]
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0].group(2), "2")
        self.assertRegex(first[0].group(1), r"^\d{8}-\d{6}$")
        self.assertEqual(len([line for line in lines if line.startswith(DONE)]), 1)

    def test_progress_zippy_looking_pips_turn_locked_and_took(self):
        lines = self.lines(batch_mode=True)
        seen = [LABEL.match(line).group(3) for line in lines if LABEL.match(line)]
        self.assertEqual(sorted(seen), ["Pip's turn", "Zippy is looking", "Zippy is looking", "locked, Pip skips it"])
        self.assertEqual(len([line for line in lines if TOOK.match(line)]), 2)

    def test_a_cap_says_which_limit_in_the_words_the_app_keeps(self):
        for limits, reason in ((caps.RunCaps(max_calls=0), "call limit reached (0 model calls per run)"),
                               (caps.RunCaps(max_calls=1), "call limit reached (1 model calls per run)"),
                               (caps.RunCaps(max_seconds=0), "time limit reached (0 seconds per run)")):
            hits = [CAPS.match(line.strip()) for line in self.lines(limits) if line.strip().startswith("Stopped")]
            self.assertEqual([hit.group(1) for hit in hits], [reason])

    def test_the_early_stops_start_with_the_words_the_app_shows(self):
        gone = urllib.error.HTTPError("u", 404, "no", None, io.BytesIO(b""))
        broke = urllib.error.HTTPError("u", 500, "no", None, io.BytesIO(b"oops"))
        for problem, start in ((cloud_lock.Refused("this model runs in the cloud"), OURS[0]), (gone, OURS[1]),
                               (broke, OURS[2]), (urllib.error.URLError("refused"), OURS[3])):
            with self.assertRaises(pipeline.Stopped) as said:
                pipeline._call("rick", mock.Mock(side_effect=problem))
            self.assertTrue(str(said.exception).startswith(start), str(said.exception))
        said = io.StringIO()
        with redirect_stdout(said):
            run.propose("rick", 3)                                   # an empty screenshots folder
        self.assertTrue(said.getvalue().startswith(OURS[4]), said.getvalue())

    def test_the_where_notice_starts_with_its_heading_even_when_the_check_breaks(self):
        self.assertTrue(where_check.lines([], ("unknown", "x"))[0].startswith(NOTICE))
        said = io.StringIO()
        with mock.patch.object(where_check.sync_check, "check", side_effect=RuntimeError("x")), redirect_stdout(said):
            where_check.report()
        self.assertTrue(said.getvalue().startswith(NOTICE), said.getvalue())

    def test_the_two_lines_a_review_run_adds(self):
        self.assertEqual((review_write.SAVED, review_write.NONE), ("Review saved: ", "No review: "))
        lines = self.lines(review=True)
        self.assertEqual(len([line for line in lines if line.startswith(review_write.SAVED)]), 1)
        self.assertLess(lines.index([line for line in lines if line.startswith(DONE)][0]),
                        lines.index([line for line in lines if line.startswith(review_write.SAVED)][0]))
