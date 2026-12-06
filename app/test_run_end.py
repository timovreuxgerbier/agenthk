# Tests for app/run_end.py: how a run ended comes from Shyft's record (Sphinx's run_result, S33,
# D96), never from the printed line "Done. Total". Run: python -m unittest app.test_run_end
import textwrap
import unittest
from pathlib import Path

from app import jobs, review_api, run_end
from app.test_jobs import Base, wait_until_idle

WHY_CAP = "Shyft stopped at its time limit after 2 of 7 screenshots."   # the shape of Sphinx's words


def told(state, done=7, planned=7, why="", cap=None):
    return {"state": state, "why": why, "cap": cap, "done": done, "planned": planned}


class Words(unittest.TestCase):   # Sphinx, Dec 3: "the 7" only when done and planned are equal
    def test_the_seven_only_when_all_seven(self):
        self.assertEqual(run_end.looked(True, 7, 7), "Rick and Zippy looked at the 7 made-up screenshots in this short run.")
        self.assertEqual(run_end.looked(True, 6, 7), "Rick and Zippy looked at 6 of the 7 made-up screenshots in this short run.")
        self.assertEqual(run_end.looked(False, 91, 91), "Rick and Zippy looked at every made-up screenshot.")
        self.assertEqual(run_end.looked(False, 90, 91), "Rick and Zippy looked at 90 of the 91 made-up screenshots.")


class DoorWords(unittest.TestCase):   # S43 (Sphinx, Dec 6): her own screenshots, never "made-up" or "copies"
    def test_a_door_run_names_her_screenshots(self):
        from harness import home_words as words
        where = words.DOOR + " in " + words.NAME
        self.assertEqual(run_end.looked(True, 3, 3, door=True), "Rick and Zippy looked at your 3 newest screenshots in %s." % where)
        self.assertEqual(run_end.looked(True, 2, 3, door=True), "Rick and Zippy looked at 2 of your 3 newest screenshots in %s." % where)
        self.assertEqual(run_end.looked(False, 5, 5, door=True), "Rick and Zippy looked at every screenshot in %s." % where)
        for done in (0, 2, 3):
            said = run_end.looked(True, done, 3, door=True)
            self.assertNotIn("made-up", said); self.assertNotIn("cop", said)

    def test_the_ending_passes_the_door_on(self):
        real = run_end.result
        run_end.result = lambda run_id: told("finished", 3, 3)
        try:
            end = run_end.ending({"run_id": "r1", "short": True, "review": True, "door": True}, "")
        finally:
            run_end.result = real
        self.assertIn("your 3 newest screenshots", end["message"]); self.assertNotIn("made-up", end["message"])


class Endings(unittest.TestCase):
    def setUp(self):
        self.real, self.answer = run_end.result, None
        run_end.result = lambda run_id: dict(self.answer)

    def tearDown(self):
        run_end.result = self.real

    def end(self, answer, review=True, words=""):
        self.answer = answer
        return run_end.ending({"run_id": "r7", "short": True, "review": review}, words)

    def test_a_cap_is_a_result_with_its_review(self):
        end = self.end(told("stopped_by_cap", 2, 7, WHY_CAP, "time"))
        self.assertEqual((end["state"], end["review"]), ("capped", True))
        self.assertTrue(end["message"].startswith(WHY_CAP))
        self.assertIn("suggestions for the 2 it looked at are ready", end["message"])

    def test_a_cap_before_any_screenshot_offers_no_review(self):
        end = self.end(told("stopped_by_cap", 0, 7, WHY_CAP, "time"))
        self.assertEqual((end["state"], end["review"]), ("capped", False)); self.assertIn("Nothing was moved.", end["message"])

    def test_finished_but_one_skipped_never_says_the_7(self):
        end = self.end(told("finished", 6, 7))
        self.assertEqual(end["state"], "done"); self.assertIn("6 of the 7", end["message"]); self.assertNotIn("looked at the 7", end["message"])

    def test_a_problem_shows_its_own_words(self):
        end = self.end(told("stopped_by_error", 0, 7, "Can't reach Ollama."), words="older printed words")
        self.assertEqual(end["message"], "The run stopped: Can't reach Ollama. Nothing was moved.")

    def test_nothing_on_record_is_never_finished(self):
        end = self.end(dict(run_end.NONE), words="No screenshots found.")
        self.assertEqual(end["state"], "failed"); self.assertIn("No screenshots found.", end["message"])
        end = self.end(dict(run_end.NONE))
        self.assertTrue(end["message"].startswith(run_end.UNKNOWN_STOP))

    def test_the_real_call_with_no_record_says_none(self):
        self.assertEqual(self.real("no-such-run")["state"], "none")


# A short run that the time cap stops, as run.py prints it since S33 (no "Done." after a cap).
CAPPED = textwrap.dedent('''
    print("Run r7: 7 screenshot(s), gemma4:e2b-it-q4_K_M")
    for n in (1, 2):
        print("[%d/7] a%d.png ... Zippy is looking" % (n, n))
        print("  Pip is thinking")
        print("  Took 100.0 seconds\\n")
    print("Stopped before a3.png: time limit reached (300 seconds per run)")
    print("Not finished: the time limit stopped it.")
    print("Review saved: 2 screenshot(s), ready for Ana's screens")
''')

# A model's answer with a line break can print lines that look like run.py's own (Sphinx, Dec 3).
LOOKALIKE = textwrap.dedent('''
    print("Run r7: 7 screenshot(s), gemma4:e2b-it-q4_K_M")
    print("[1/7] a1.png ... Zippy is looking")
    print("  Reason:      it looks like a receipt")
    print("Run r9: 1 screenshot(s), from the model's words")
    print("Done. Total 1.0 seconds. Trace saved to trace.jsonl")
''')


class Runs(Base):   # through jobs.sort, with Shyft's record standing in for run_result
    def sort_with(self, text, *ended):
        script = Path(self.folder.name) / "run_end_case.py"
        script.write_text(text, encoding="utf-8")
        jobs.RUN = str(script)
        for record in ended:
            self.ended(*record)
        jobs.sort(jobs.SHORT); return wait_until_idle()

    def test_a_capped_short_run_shows_what_it_got_through(self):
        job = self.sort_with(CAPPED, ("r7", "stopped_by_cap", 2, 7, WHY_CAP, "time"))
        self.assertEqual(job["state"], "capped", job["message"]); self.assertTrue(job["message"].startswith(WHY_CAP))
        self.assertEqual(jobs.review_run(), "r7")   # its review of the 2 may be shown

    def test_a_printed_done_is_not_finished(self):
        job = self.sort_with(LOOKALIKE)   # nothing on record: the "Done. Total" line came from a model's words
        self.assertEqual(job["state"], "failed"); self.assertIsNone(jobs.review_run())

    def test_a_second_run_line_never_replaces_the_id(self):
        job = self.sort_with(LOOKALIKE, ("r7", "finished", 7, 7), ("r9", "stopped_by_error", 0, 1, "wrong run"))
        self.assertEqual((job["run_id"], job["state"]), ("r7", "done"))


if __name__ == "__main__":
    unittest.main()
