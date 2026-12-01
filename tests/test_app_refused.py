# tests/test_app_refused.py — Lane: Sphinx. S28 (stage 0.4): the app's calls, when nothing may change,
# and undo through the app.   python3 -m unittest tests.test_app_refused
# No model needed. Works in a temporary folder (tests/review_world.py).
# D82: "nothing changed" is always an exception with plain words; undo carries on, stays
# available and is one call. D81: undo belongs to the newest review.

from harness import app_calls, receipt, records, review_write
from tests.review_world import START, WANTS, World, decide, held


class TestRefused(World):
    def refused(self, words, decisions=None):
        with self.assertRaises(app_calls.Refused) as said:
            app_calls.apply_decisions(decisions)
        self.assertEqual(str(said.exception), words)

    def test_nothing_changes_and_plain_words_say_why(self):
        self.refused(app_calls.NO_REVIEW, {})
        review = self.review()
        self.refused(app_calls.BAD_DECISIONS, {"decisions": "all of them"})
        self.refused(app_calls.BAD_DECISIONS, ["not", "a", "decisions", "file"])
        with self.assertRaises(app_calls.Refused):                             # the wrong run
            app_calls.apply_decisions(dict(decide(review, WANTS), run_id="RUN-Z"))
        with self.assertRaises(app_calls.Refused):                             # an item not in the review
            app_calls.apply_decisions({"contract": "0.2", "run_id": "RUN-A", "decisions": [{"id": "nope"}]})
        self.assertEqual(self.names(), START)
        self.assertEqual(receipt.all_records(review_write.copies("RUN-A")), [])

    def test_a_review_or_a_receipt_that_cannot_be_read_refuses(self):
        review = self.review()
        app_calls.apply_decisions(decide(review, WANTS))
        where = review_write.copies("RUN-A") / records.OLD_RECEIPTS
        (where / "receipt_broken.json").write_text("{ half a rec", encoding="utf-8")
        self.refused(app_calls.BAD_RECEIPT, decide(review, WANTS))
        with self.assertRaises(app_calls.Refused):
            app_calls.undo_last()
        self.assertFalse(app_calls.can_undo())
        records.review_to_read().write_text("{ half a rev", encoding="utf-8")
        self.refused(app_calls.BAD_REVIEW, decide(review, WANTS))
        self.assertIsNone(app_calls.review_picture(review["items"][0]["id"]))


class TestUndo(World):
    def test_nothing_to_undo_can_be_told_apart(self):
        self.review()
        self.assertEqual(app_calls.undo_last(), {"nothing_to_undo": True, "put_back": 0, "left_alone": [],
                                                 "not_yet": [], "can_undo": False})

    def test_undo_carries_on_stays_available_and_never_says_left_alone_about_its_own_work(self):
        review = self.review()
        app_calls.apply_decisions(decide(review, WANTS))
        with held("flight-booking.png"):
            first = app_calls.undo_last()
        self.assertEqual((first["put_back"], first["can_undo"], first["left_alone"]), (2, True, []))
        self.assertEqual([one["id"] for one in first["not_yet"]], [review["items"][1]["id"]])
        second = app_calls.undo_last()
        self.assertEqual(second, {"nothing_to_undo": False, "put_back": 1, "left_alone": [], "not_yet": [],
                                  "can_undo": False})
        self.assertEqual(self.names(), START)

    def test_undo_belongs_to_the_newest_review(self):
        review = self.review("RUN-A")
        app_calls.apply_decisions(decide(review, WANTS))
        self.ran("RUN-B", ["open", "open", "open", "locked"])
        review_write.write("RUN-B")
        self.assertFalse(app_calls.can_undo())
        self.assertTrue(app_calls.undo_last()["nothing_to_undo"])
        self.assertIn("rent-receipt.png", self.names("RUN-A"))                  # still there, with its receipt
