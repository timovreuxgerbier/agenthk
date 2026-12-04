# tests/test_app_calls.py — Lane: Sphinx. S28 (stage 0.4): the four calls Ana's app makes.
#   python3 -m unittest tests.test_app_calls
# No model needed. Works in a temporary folder (tests/review_world.py).
# D80: while there is something to undo, apply only does what isn't done yet; undo is one call.
# D82: a stop is an answer; nothing changed is an exception. Ids and plain words only.

import json
import threading
from unittest import mock

from harness import app_calls, execute, ids, receipt, review_write
from tests.review_world import PNG, START, WANTS, World, decide, held

class TestPicture(World):
    def test_a_picture_comes_with_its_type_and_a_locked_one_only_when_asked(self):
        review = self.review()
        opened, locked = review["items"][0], review["items"][3]
        self.assertEqual(app_calls.review_picture(opened["id"]), (PNG + b"picture-1", "png"))
        self.assertIsNone(app_calls.review_picture(locked["id"]))
        self.assertIsNone(app_calls.review_picture(locked["id"], show_locked="yes"))
        self.assertEqual(app_calls.review_picture(locked["id"], show_locked=True)[1], "png")

    def test_nothing_for_an_unknown_changed_or_odd_file(self):
        review = self.review()
        folder = review_write.copies("RUN-A")
        self.assertIsNone(app_calls.review_picture("no-such-id"))
        (folder / "Screenshot (1).png").write_bytes(PNG + b"changed since the review")
        self.assertIsNone(app_calls.review_picture(review["items"][0]["id"]))
        (folder / "Screenshot (2).png").write_bytes(b"not a picture")
        self.assertIsNone(app_calls.review_picture(ids.stable_id(folder / "Screenshot (2).png", folder)))

    def test_the_type_is_read_from_the_file_not_its_name(self):
        (self.shots / "Screenshot (1).png").write_bytes(b"\xff\xd8\xff a photo saved under the wrong name")
        review = self.review(kinds=["open"])
        self.assertEqual(app_calls.review_picture(review["items"][0]["id"])[1], "jpg")


class TestApply(World):
    def test_counts_come_back_and_nothing_names_a_file_or_a_folder(self):
        review = self.review()
        answer = app_calls.apply_decisions(decide(review, ["rent-receipt", None, "bin", None]))
        self.assertEqual(answer["counts"], {"renamed": 1, "moved": 1, "kept": 2, "skipped": 0, "not_done": 0})
        self.assertEqual((answer["stopped"], answer["recorded"], answer["can_undo"]), (False, True, True))
        self.assertEqual(answer["renamed"], [{"id": review["items"][0]["id"], "note": "Now called rent-receipt.png"}])
        text = json.dumps(dict(answer, renamed=None))    # D106: the new names above are the only file names
        for secret in (str(self.code), "Screenshot", "rent-receipt", "demo"):
            self.assertNotIn(secret, text)

    def test_renamed_says_the_name_each_copy_has_now_and_never_a_locked_one(self):   # D106 (Dec 4)
        review = self.review()
        answer = app_calls.apply_decisions(decide(review, ["same-name", "same-name", "bin", "locked-wish"]))
        notes = [one["note"] for one in answer["renamed"]]
        self.assertEqual(notes, ["Now called same-name.png", "Now called same-name-2.png"])   # Shyft's adjusted name
        self.assertTrue(all(note[len("Now called "):] in self.names() for note in notes))
        self.assertNotIn(review["items"][3]["id"], [one["id"] for one in answer["renamed"]])
        self.assertEqual(answer["counts"]["renamed"], len(answer["renamed"]))

    def test_applying_twice_is_refused_and_one_undo_still_puts_everything_back(self):
        review = self.review()
        app_calls.apply_decisions(decide(review, WANTS))
        with self.assertRaises(app_calls.Refused) as said:
            app_calls.apply_decisions(decide(review, WANTS))
        self.assertEqual(str(said.exception), app_calls.ALREADY)
        self.assertEqual(len(receipt.all_records(review_write.copies("RUN-A"))), 1)   # a refusal writes nothing
        self.assertEqual(app_calls.undo_last()["put_back"], 3)
        self.assertEqual(self.names(), START)
        self.assertFalse(app_calls.can_undo())

    def test_two_clicks_at_the_same_moment_apply_once(self):
        review = self.review()
        results = []

        def click():
            try:
                results.append(app_calls.apply_decisions(decide(review, WANTS))["counts"]["renamed"])
            except app_calls.Refused as said:
                results.append(str(said))
        clicks = [threading.Thread(target=click) for _ in range(2)]
        [c.start() for c in clicks]
        [c.join() for c in clicks]
        self.assertEqual(sorted(results, key=str), [3, app_calls.ALREADY])

    def test_with_nothing_to_undo_apply_stays_open(self):
        review = self.review()
        first = app_calls.apply_decisions(decide(review, [None, None, None, None]))    # keep everything
        self.assertEqual((first["counts"]["kept"], first["can_undo"]), (4, False))
        second = app_calls.apply_decisions(decide(review, ["rent-receipt", None, None, None]))
        self.assertEqual((second["counts"]["renamed"], second["can_undo"]), (1, True))

    def test_trying_again_does_only_what_is_not_done_and_undo_is_still_one_call(self):
        review = self.review()
        with held("Screenshot (2).png"):
            first = app_calls.apply_decisions(decide(review, WANTS))
        self.assertEqual(first["counts"], {"renamed": 2, "moved": 0, "kept": 1, "skipped": 0, "not_done": 1})
        self.assertEqual(first["not_done"], [{"id": review["items"][1]["id"],
                                             "note": execute.REFUSED[:1].upper() + execute.REFUSED[1:]}])
        second = app_calls.apply_decisions(decide(review, WANTS))             # the other app is closed
        self.assertEqual((second["counts"]["renamed"], second["already_applied"], second["not_done"]), (1, 3, []))
        self.assertEqual(self.names(), ["Screenshot (4).png", "flight-booking.png", "rent-receipt.png", "team-notes.png"])
        undone = app_calls.undo_last()
        self.assertEqual((undone["put_back"], undone["can_undo"]), (3, False))
        self.assertEqual(self.names(), START)

    def test_a_stop_partway_is_an_answer_that_names_what_was_never_reached(self):
        review = self.review()
        real, seen = ids.file_hash, []

        def breaks(path):
            seen.append(path.name)
            if path.name == "Screenshot (3).png" and seen.count(path.name) > 1:
                raise RuntimeError("a made-up error in the middle of the run")
            return real(path)
        with mock.patch.object(ids, "file_hash", breaks):
            answer = app_calls.apply_decisions(decide(review, WANTS))
        self.assertEqual((answer["stopped"], answer["recorded"], answer["counts"]["renamed"]), (True, True, 2))
        self.assertEqual(answer["not_done"], [{"id": review["items"][2]["id"], "note": execute.STOPPED},
                                              {"id": review["items"][3]["id"], "note": app_calls.NOT_REACHED}])
        finished = app_calls.apply_decisions(decide(review, WANTS))
        self.assertEqual((finished["stopped"], finished["counts"]["renamed"], finished["counts"]["kept"]), (False, 1, 1))
        app_calls.undo_last()
        self.assertEqual(self.names(), START)

    def test_if_the_receipt_cannot_be_written_the_answer_says_so(self):
        review = self.review()
        with mock.patch.object(receipt, "save", side_effect=PermissionError(13, "no")):
            answer = app_calls.apply_decisions(decide(review, WANTS))
        self.assertEqual((answer["stopped"], answer["recorded"], answer["note"]), (True, False, app_calls.NO_RECEIPT))
