# tests/test_record_count.py — Lane: Sphinx. S40 (D113, build B): Shyft counts its own record from
# the receipts and the trace. Frozen before the code (bars B1 to B3, log 30).
#   python3 -m unittest tests.test_record_count
# No model needed. Temporary folders only (tests/door_world.py).

import json
from unittest import mock

from harness import app_calls, receipt
from tests.door_world import DoorWorld
from tests.review_world import PIP

# Rick's answers, one per screenshot (5 is locked by Zippy, so Rick never answered).
ANSWERS = {1: dict(PIP, action="keep_image", new_name="pasta-recipe"),
           2: dict(PIP, action="keep_image", new_name="flight-booking"),
           3: dict(PIP, action="to_be_deleted", new_name="old-meme"),
           4: dict(PIP, action="to_be_deleted", new_name="blurry-photo"),
           6: dict(PIP, action="keep_image", new_name="team-notes")}
KINDS = ("open", "open", "open", "open", "locked", "open")
# What she decided. 1: as Rick proposed. 2: her own name. 3: kept what Rick would delete.
# 4: To Be Deleted, as Rick proposed. 5: locked, kept. 6: Not now (never counted).
WANTS = [("keep_image", "pasta-recipe"), ("keep_image", "dinner-plans"), ("keep_image", None),
         ("to_be_deleted", None), ("keep_image", None), "skip"]
EXPECTED = {"reviewed": 5, "as_proposed": 2, "changed": 2, "locked": 1,
            "deletes_proposed": 2, "deletes_kept": 1, "unmatched": 0}


def decisions(review):
    made = []
    for item, want in zip(review["items"], WANTS):
        if want == "skip":
            made.append({"id": item["id"], "decision": "skip"})
        else:
            made.append({"id": item["id"], "decision": "approve", "action": want[0], "new_name": want[1]})
    return {"contract": "0.2", "run_id": review["run_id"], "decisions": made}


class TestRecord(DoorWorld):
    def setUp(self):
        super().setUp()
        self.review = self.door_review(kinds=KINDS, answers=ANSWERS)

    def count(self):
        from harness import record_count
        return record_count.count(self.door)

    def test_the_frozen_world_counts_as_written_before_the_code(self):                 # B1
        app_calls.apply_decisions(decisions(self.review))
        self.assertEqual(self.count(), EXPECTED)

    def test_the_screen_label_is_not_trusted_rick_is_read_from_the_trace(self):        # B1
        made = decisions(self.review)                     # every applied one says "approve", even 2 and 3
        self.assertEqual({one["decision"] for one in made["decisions"]}, {"approve", "skip"})
        app_calls.apply_decisions(made)
        self.assertEqual(self.count()["as_proposed"], 2)

    def test_an_undone_apply_counts_nothing_and_a_new_apply_counts_once(self):         # B1
        app_calls.apply_decisions(decisions(self.review))
        app_calls.undo_last()
        self.assertEqual(self.count()["reviewed"], 0)
        app_calls.apply_decisions(decisions(self.review))
        self.assertEqual(self.count(), EXPECTED)

    def test_a_name_shyft_had_to_adjust_still_counts_as_proposed(self):                # B1
        self.shoot(7, body="already there")
        (self.door / "pasta-recipe.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"someone else's")
        app_calls.apply_decisions(decisions(self.review))                              # -> pasta-recipe-2.png
        self.assertEqual(self.count()["as_proposed"], 2)

    def test_apply_returns_the_record_and_prints_one_line(self):                       # B2
        with mock.patch("builtins.print") as said:
            answer = app_calls.apply_decisions(decisions(self.review))
        self.assertEqual(answer["record"], EXPECTED)
        printed = [call[0][0] for call in said.call_args_list]
        self.assertEqual(len(printed), 1, printed)
        for word in ("5", "2", "1"):
            self.assertIn(word, printed[0])

    def test_no_picture_is_opened_and_no_model_is_called(self):                        # B3
        from harness import record_count
        app_calls.apply_decisions(decisions(self.review))
        with mock.patch("pathlib.Path.read_bytes", side_effect=AssertionError("opened a picture")), \
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("called a model")):
            self.assertEqual(record_count.count(self.door), EXPECTED)

    def test_a_step_with_no_trace_line_is_counted_as_unmatched(self):                  # B3
        app_calls.apply_decisions(decisions(self.review))
        self.trace.write_text("", encoding="utf-8")
        counted = self.count()
        self.assertEqual((counted["reviewed"], counted["unmatched"]), (5, 4))     # the locked one needs no Rick

    def test_a_broken_trace_or_receipt_is_a_plain_none_not_a_crash(self):              # B3
        from harness import record_count
        app_calls.apply_decisions(decisions(self.review))
        with self.trace.open("a", encoding="utf-8") as log:
            log.write("{ not json\n")
        self.assertIsNone(record_count.count(self.door))
        for path, _ in receipt.all_records(self.door):
            path.write_text("{ not json", encoding="utf-8")
        self.assertIsNone(record_count.count(self.door))
        with mock.patch("builtins.print") as said:
            self.assertIsNone(record_count.after_apply(self.door))
        self.assertIn("couldn't count", said.call_args[0][0])

    def test_nothing_applied_yet_is_all_zeros(self):
        self.assertEqual(self.count(), dict.fromkeys(EXPECTED, 0))


class TestRecordWithCopies(DoorWorld):
    def test_a_copy_shyft_proposed_to_delete_and_she_kept_counts(self):
        review = self.door_review(kinds=("open", "copy"))
        app_calls.apply_decisions({"contract": "0.2", "run_id": review["run_id"], "decisions": [
            {"id": review["items"][1]["id"], "decision": "change", "action": "keep_image", "new_name": None}]})
        from harness import record_count
        counted = record_count.count(self.door)
        self.assertEqual((counted["reviewed"], counted["changed"], counted["deletes_kept"]), (1, 1, 1))
        self.assertEqual(json.dumps(counted).count("Screenshot"), 0)
