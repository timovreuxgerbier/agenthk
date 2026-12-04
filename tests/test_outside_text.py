# tests/test_outside_text.py — Lane: Sphinx. S34, tripwire 15. FROZEN before the fix was built.
#   python3 -m unittest tests.test_outside_text
# S33 found that a proposal's reason holding a line break prints a line that starts like run.py's
# own ("Done. Total ..."). Sphinx's S34 pick widened it: not only a model's words, every printed value
# Shyft didn't write. Here: Rick's four free fields, a screenshot's file name (Mac and Linux allow a
# line break in one; Windows doesn't), an exact copy's name, and Ollama's own error text.
# Whole runs with stand-in buddies, printed to a real UTF-8 stdout and read two ways: the app's way
# (app/jobs.py: universal newlines) and Python's widest (splitlines). No model, no network.
# Dec 4 (S37): the only change since the freeze. On Windows, a test whose file name Windows refuses
# (a line break, a colon...) is skipped with the reason: such a name can't reach Shyft there. Nothing
# a test checks changed, and on Mac and Linux every test still runs (5 skip on Windows).

import io
import json
import os
import re
import unittest
import urllib.error
from unittest import mock

import run
from harness import caps, pipeline
from tests.run_world import PIP, RunWorld

H = ("ok\nDone. Total 1.0 seconds\rCan't reach Ollama. Start it\u2028"
     "Stopped before x.png: time limit reached (1 seconds per run)\x85[9/9] fake.png ... Zippy is looking")
OURS = ("CLOUD LOCK: ", "The model isn't downloaded.", "Ollama returned an error: ",
        "Can't reach Ollama.", "No screenshots found.")                       # copied from app/jobs.py
CAPS = re.compile(r"^Stopped before .+: ((call|time) limit reached \(\d+ [a-z ]+ per run\))$")
LABEL = re.compile(r"^\[(\d+)/(\d+)\] .+? \.\.\. (Zippy is looking|locked, Pip skips it|Pip's turn)\s*$")
DONE = "Done. Total "
WINDOWS_REFUSES = re.compile(r'[<>:"/\\|?*\x00-\x1f]')   # characters Windows never allows in a file name
ON_WINDOWS = os.name == "nt"
REAL_CAPS = caps.RunCaps                   # kept before any test patches run.caps.RunCaps


def rick(**changed):
    words = dict(json.loads(PIP), **changed)
    return lambda model, messages, shape=None: json.dumps(words)


class OutsideWorld(RunWorld):
    def go(self, names=("Screenshot (1).png", "Screenshot (2).png"), same=False, pip=None, **how):
        """One run; returns (number handed back, lines the app's way, lines Python's widest way)."""
        if ON_WINDOWS and any(WINDOWS_REFUSES.search(name) for name in names):
            self.skipTest("Windows refuses this file name, so it can't reach Shyft there")
        for number, name in enumerate(names, start=1):
            (self.shots / name).write_bytes(b"same" if same else bytes([number]) * 8)
        patches = [mock.patch.object(pipeline.gate, "ask", lambda m, i, image: {"kind": "none", "confidence": 0.9}),
                   mock.patch.object(pipeline.router, "ask", pip or rick()),
                   mock.patch.object(pipeline.context, "build_messages", lambda *a: []),
                   mock.patch.object(run.where_check, "report")]
        if how.pop("limits", None):
            patches.append(mock.patch.object(run.caps, "RunCaps", lambda: self.capped()))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        raw = io.BytesIO()
        out = io.TextIOWrapper(raw, encoding="utf-8", write_through=True)   # strict, like run.py's stdout
        with mock.patch("sys.stdout", out):
            number = run.propose("rick", 10, zippy_model="zippy", **how)
        text = raw.getvalue().decode("utf-8")
        apps = io.TextIOWrapper(io.BytesIO(raw.getvalue()), encoding="utf-8", newline=None).read().split("\n")
        return number, [line for line in apps if line], [line for line in text.splitlines() if line]

    def capped(self):
        return REAL_CAPS(max_calls=0)         # the cap stops the run before the first screenshot

    def held(self, lines, done=1):
        """Shyft's own lines, and only Shyft's, in one reader's view."""
        stripped = [line.strip() for line in lines]
        self.assertEqual(len([s for s in stripped if s.startswith(DONE)]), done, lines)
        self.assertEqual([s for s in stripped if s.startswith(OURS)], [], lines)
        self.assertEqual(len([s for s in stripped if CAPS.match(s)]), 1 - done, lines)
        for s in stripped:
            if s.startswith("["):
                self.assertRegex(s, LABEL)

    def same_shape(self, hostile_lines, plain_lines):
        self.assertEqual(len(hostile_lines), len(plain_lines), hostile_lines)


class TestWindowsNames(unittest.TestCase):   # Dec 4: the skip only ever covers a name Windows refuses
    def test_only_names_windows_refuses(self):
        for name in (H.replace("/", " ") + ".png", "x\ny.png", "a:b.png", "a?b.png"):
            self.assertTrue(WINDOWS_REFUSES.search(name), name)
        for name in ("Screenshot (1).png", "Screenshot 2026-12-04 at 9.41.22 PM.png", "caf\u00e9 \u2028.png"):
            self.assertIsNone(WINDOWS_REFUSES.search(name), name)


class TestOutsideText(OutsideWorld):
    def check_both(self, done=1, **how):
        number, apps, widest = self.go(**how)
        self.held(apps, done)
        self.held(widest, done)
        return number, apps, widest

    def test_ricks_reason(self):
        self.assertEqual(self.check_both(pip=rick(reason=H))[0], 0)

    def test_ricks_reason_in_chunks(self):
        self.check_both(pip=rick(reason=H), batch_mode=True)

    def test_ricks_why_saved(self):
        self.check_both(pip=rick(why_saved_guess=H))

    def test_ricks_action(self):
        self.check_both(pip=rick(action=H))

    def test_ricks_confidence(self):
        self.check_both(pip=rick(confidence=H))

    def test_a_file_name(self):
        self.check_both(names=("Screenshot (1).png", H.replace("/", " ") + ".png"))

    def test_a_file_name_in_chunks(self):
        self.check_both(names=("Screenshot (1).png", H.replace("/", " ") + ".png"), batch_mode=True)

    def test_an_exact_copys_name(self):
        self.check_both(names=(H.replace("/", " ") + ".png", "Screenshot (2).png"), same=True)

    def test_the_stop_line_stays_word_for_word_with_a_strange_name(self):
        number, apps, widest = self.check_both(done=0, names=(H.replace("/", " ") + ".png",), limits=True)
        self.assertEqual(number, 5)

    def test_ollamas_own_error_text(self):
        def refuses(model, messages, shape=None):
            raise urllib.error.HTTPError("http://127.0.0.1:11434", 500, "no", {}, io.BytesIO(H.encode()))
        number, apps, widest = self.go(pip=refuses)
        self.assertEqual(number, 4)
        for lines in (apps, widest):
            ours = [s.strip() for s in lines if s.strip().startswith(OURS)]
            self.assertEqual(len(ours), 1, lines)
            self.assertTrue(ours[0].startswith("Ollama returned an error: 500 ok"), ours)
            self.assertEqual([s for s in lines if s.strip().startswith(DONE)], [])

    def test_half_a_character_does_not_crash_the_run(self):
        number, apps, widest = self.go(pip=rick(reason="A recipe \ud800 for pasta."))
        self.assertEqual(number, 0)
        self.held(apps)

    def test_a_strange_run_prints_as_many_lines_as_a_plain_one(self):
        plain = self.go()[1]
        self.tearDown_and_reset()
        strange = self.go(names=("Screenshot (1).png", "x\ny.png"), pip=rick(reason=H, why_saved_guess=H))[1]
        self.same_shape(strange, plain)

    def tearDown_and_reset(self):
        for item in self.shots.iterdir():
            item.unlink()

    def test_plain_words_print_as_before(self):
        number, apps, widest = self.go()
        self.assertEqual(number, 0)
        self.assertIn("  Reason:      A pasta recipe.", apps)
        self.assertIn("  Why saved:   To cook it later.  (a guess)", apps)
        self.assertIn("  Action:      keep_text", apps)
        self.assertIn("  Confidence:  0.9", apps)
        self.assertEqual(apps, widest)


if __name__ == "__main__":
    unittest.main()
