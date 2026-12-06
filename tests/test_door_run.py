# tests/test_door_run.py — Lane: Sphinx. S40 (D112): the whole loop through Nook's door, in code:
# a --review run on the door (stand-in buddies), the review, Apply, the record, Undo.
# Written AFTER the code (log 30): a rehearsal of the Legion run (g), not a frozen bar.
#   python3 -m unittest tests.test_door_run

import io
import json
from contextlib import redirect_stdout
from unittest import mock

import run
from harness import app_calls, home_words, pipeline, records, review_write
from tests.door_world import DoorWorld
from tests.review_world import decide

PIP = json.dumps({"reason": "A weather page.", "new_name": "weather-friday", "why_saved_guess": "To plan the day.",
                  "action": "keep_image", "confidence": 0.9})


class TestWholeRun(DoorWorld):
    def test_run_review_apply_record_undo_on_the_originals(self):
        self.load("real")                                   # the made-up set is not loaded
        for number in (1, 2, 3):
            self.shoot(number)
        said = io.StringIO()
        for patch in (mock.patch.object(pipeline.gate, "ask", lambda *a: {"kind": "none", "confidence": 0.9}),
                      mock.patch.object(pipeline.router, "ask", lambda model, messages, shape=None: PIP),
                      mock.patch.object(pipeline.context, "build_messages", lambda *a: []),
                      mock.patch.object(run.where_check, "report")):
            patch.start()
            self.addCleanup(patch.stop)
        with redirect_stdout(said):
            run.propose("rick", 10, zippy_model="zippy", review=True)
        out = said.getvalue()
        self.assertIn("Reading " + home_words.NAME + "'s folder Screenshots For Sorting", out)
        self.assertIn(review_write.SAVED + "3 screenshot(s)", out)
        self.assertFalse((self.code / "demo").exists())
        review = json.loads(records.review_to_read().read_text(encoding="utf-8"))
        self.assertEqual(review["source"], "nook")
        with redirect_stdout(io.StringIO()):
            wants = {"Screenshot (1).png": "weather-friday", "Screenshot (2).png": None, "Screenshot (3).png": "bin"}
            answer = app_calls.apply_decisions(decide(review, [wants[item["file"]] for item in review["items"]]))
        self.assertEqual(answer["record"]["reviewed"], 3)
        self.assertIn("weather-friday.png", self.in_door())
        self.assertTrue((self.nook / "To Be Deleted" / "Screenshot (3).png").is_file())
        with redirect_stdout(io.StringIO()):                # a second run offers nothing already handled
            again = run.propose("rick", 10, zippy_model="zippy", review=True)
        self.assertNotEqual(again, 0)                       # "No screenshots found": nothing new landed
        app_calls.undo_last()
        self.assertEqual(self.in_door(), ["Screenshot (1).png", "Screenshot (2).png", "Screenshot (3).png"])
