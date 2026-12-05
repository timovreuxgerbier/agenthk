# tests/test_run_result.py — Lane: Sphinx. S33 (D96): the one call the app asks when a run has ended.
#   python3 -m unittest tests.test_run_result
# Written and frozen BEFORE run.py was changed. run_calls.run_result(run_id) answers from Shyft's own
# record of the run, never from a printed line. Nothing on record is never "finished": a run that
# crashed, was killed or is still going has no line. It never raises. Contract: docs/run_contract.md.

import json

from harness import run_calls, run_ending
from tests.review_world import World

ANSWER = {"state", "why", "cap", "done", "planned"}
GONE = "Can't reach Ollama. Start it (ollama serve), then run this again."


class TestTheCall(World):
    def saved(self, *records):
        for record in records:
            self.assertTrue(run_ending.save(record))

    def test_each_ending_comes_back_as_a_state_counts_and_words(self):
        self.saved(run_ending.make("RUN-A", 7, 7, 9.14), run_ending.make("RUN-B", 7, 2, 301.26, cap="time"),
                   run_ending.make("RUN-C", 7, 3, 40, error=GONE))
        a, b, c = (run_calls.run_result(run_id) for run_id in ("RUN-A", "RUN-B", "RUN-C"))
        for answer in (a, b, c):
            self.assertEqual(set(answer), ANSWER)
        self.assertEqual(a, {"state": "finished", "why": "", "cap": None, "done": 7, "planned": 7})
        self.assertEqual((b["state"], b["cap"], b["done"], b["planned"]), ("stopped_by_cap", "time", 2, 7))
        self.assertIn("2 of 7", b["why"])
        self.assertIn("time limit", b["why"])
        self.assertEqual((c["state"], c["why"], c["done"], c["planned"]), ("stopped_by_error", GONE, 3, 7))

    def test_nothing_on_record_is_never_finished(self):
        self.saved(run_ending.make("RUN-A", 7, 7, 9.14))
        for run_id in ("RUN-Z", None, "", 7, "RUN-A ", ["RUN-A"]):
            answer = run_calls.run_result(run_id)
            self.assertEqual(set(answer), ANSWER)
            self.assertEqual((answer["state"], answer["cap"], answer["done"], answer["planned"]),
                             ("none", None, 0, 0), repr(run_id))

    def test_no_file_or_a_broken_line_is_an_answer_not_a_crash(self):
        self.assertEqual(run_calls.run_result("RUN-A")["state"], "none")            # no file yet
        good = run_ending.make("RUN-B", 7, 7, 9.14)
        odd = dict(run_ending.make("RUN-D", 7, 7, 9.14), ended="great")
        run_ending.runs_file().write_text(
            'not json\n[1, 2]\n{"run_id": "RUN-A", "ended": "finished"}\n\n'
            + json.dumps(odd) + "\n" + json.dumps(good) + "\n", encoding="utf-8")
        self.assertEqual(run_calls.run_result("RUN-B")["state"], "finished")        # the good line is still found
        self.assertEqual(run_calls.run_result("RUN-A")["state"], "none")            # half a record is no record
        self.assertEqual(run_calls.run_result("RUN-D")["state"], "none")            # an ending Shyft doesn't know

    def test_the_newest_line_about_a_run_is_the_answer(self):
        self.saved(run_ending.make("RUN-A", 7, 2, 301.26, cap="time"), run_ending.make("RUN-A", 7, 7, 9.14))
        self.assertEqual(run_calls.run_result("RUN-A")["state"], "finished")
        self.saved(run_ending.make("RUN-A", 7, 2, 301.26, cap="calls"))
        self.assertEqual(run_calls.run_result("RUN-A")["cap"], "calls")
