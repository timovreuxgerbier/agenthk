# tests/test_review_write.py — Lane: Sphinx. S28 (stage 0.4): a run writes its own review.
#   python3 -m unittest tests.test_review_write
# No model needed. Works in a temporary folder (tests/review_world.py).
# 1. Only a run started with --review writes a review; the word is checked before any model call.
# 2. The review is contract 0.2, holds every screenshot the run finished, and is written in one step.
# 3. Each run has its own folder of copies; a second run never mixes with the first.
# 4. The same file has the same id in every run (the contract's promise).

import io
import json
import os
from contextlib import redirect_stdout
from unittest import mock

import run
from harness import pipeline, records, review_write
from tests.review_world import World


class TestTheWord(World):
    def test_the_word_is_read_and_is_not_taken_for_a_model_or_a_number(self):
        self.assertEqual(run.read_args(["rick", "5", "--review", "--zippy", "zippy"]), ("rick", "zippy", 5, False))
        self.assertEqual(run.read_args(["--review", "rick", "all"])[3], True)

    def test_without_the_made_up_set_the_run_stops_before_any_model_call(self):
        self.load("real")
        said = io.StringIO()
        with mock.patch.object(pipeline, "look") as look, mock.patch.object(run.context, "read_spec") as spec, \
                redirect_stdout(said):
            run.propose("rick", 3, review=True)
        look.assert_not_called()
        spec.assert_not_called()
        self.assertTrue(said.getvalue().startswith(review_write.NONE), said.getvalue())

    def test_a_run_without_the_word_writes_no_review_and_no_copies(self):
        self.ran("RUN-A", ["open", "open"])
        with mock.patch.object(run.where_check, "report"), mock.patch.object(run, "_one_by_one"), \
                mock.patch.object(run.trace, "new_run_id", return_value="RUN-A"), mock.patch("builtins.print"):
            run.propose("rick", 2)
        self.assertIsNone(records.review_to_read())
        self.assertFalse((self.code / "demo").exists())

    def test_a_run_with_the_word_ends_by_writing_its_review(self):
        self.ran("RUN-A", ["open", "locked"])
        said = io.StringIO()
        with mock.patch.object(run.where_check, "report"), mock.patch.object(run, "_one_by_one"), \
                mock.patch.object(run.trace, "new_run_id", return_value="RUN-A"), redirect_stdout(said):
            run.propose("rick", 2, review=True)
        review = json.loads(records.review_to_read().read_text(encoding="utf-8"))
        self.assertEqual((review["run_id"], review["counts"]["total"]), ("RUN-A", 2))
        self.assertIn(review_write.SAVED + "2 screenshot(s)", said.getvalue())


class TestTheReview(World):
    def test_it_is_contract_0_2_and_holds_every_screenshot_the_run_finished(self):
        review = self.review(kinds=["open", "locked", "copy", "open"])
        self.assertEqual(review["contract"], "0.2")
        self.assertEqual(review["counts"], {"total": 4, "open": 2, "locked": 1, "copies": 1})
        opened, locked, copy = review["items"][0], review["items"][1], review["items"][2]
        self.assertEqual((opened["state"], opened["new_name"], opened["action"]), ("open", "pasta-recipe-1", "keep_text"))
        self.assertEqual((locked["state"], locked["kind"], locked["action"], locked["reason"]),
                         ("locked", "bank_or_payment", None, None))
        self.assertEqual((copy["state"], copy["action"], copy["copy_of"]), ("copy", "to_be_deleted", "Screenshot (1).png"))
        self.assertEqual(json.loads(records.review_file().read_text(encoding="utf-8")), review)

    def test_the_copies_are_in_the_runs_own_folder_and_a_second_run_never_mixes(self):
        self.review("RUN-A", ["open", "open"])
        os.rename(review_write.copies("RUN-A") / "Screenshot (1).png", review_write.copies("RUN-A") / "renamed.png")
        self.ran("RUN-B", ["open", "open"])            # the same two screenshots, looked at again
        review_write.write("RUN-B")
        self.assertEqual(self.names("RUN-A"), ["Screenshot (2).png", "renamed.png"])
        self.assertEqual(self.names("RUN-B"), ["Screenshot (1).png", "Screenshot (2).png"])

    def test_the_same_file_has_the_same_id_in_every_run(self):
        first = self.review("RUN-A", ["open", "locked"])
        self.ran("RUN-B", ["open", "locked"])
        second = review_write.write("RUN-B")
        self.assertEqual([i["id"] for i in first["items"]], [i["id"] for i in second["items"]])

    def test_copies_changed_since_they_were_made_are_never_reviewed_again(self):
        self.review("RUN-A", ["open", "open"])
        os.rename(review_write.copies("RUN-A") / "Screenshot (1).png", review_write.copies("RUN-A") / "renamed.png")
        with self.assertRaises(review_write.Problem):
            review_write.write("RUN-A")

    def test_nothing_is_written_for_real_screenshots_or_an_odd_run_id(self):
        self.ran("RUN-A", ["open"])
        self.load("real")
        with self.assertRaises(review_write.Problem):
            review_write.write("RUN-A")
        self.load("synthetic")
        for odd in ("../RUN-A", "a/b", "", None, "RUN A"):
            with self.assertRaises(review_write.Problem):
                review_write.copies(odd)
        self.assertIsNone(records.review_to_read())


class TestOneStep(World):
    def test_the_new_review_is_swapped_in_whole_and_nothing_is_left_beside_it(self):
        self.review("RUN-A", ["open"])
        self.ran("RUN-B", ["open", "open"])
        review_write.write("RUN-B")
        folder = records.review_file().parent
        self.assertEqual(sorted(p.name for p in folder.iterdir() if p.is_file()), ["review.json"])
        self.assertEqual(json.loads(records.review_file().read_text(encoding="utf-8"))["run_id"], "RUN-B")

    def test_a_refused_swap_is_tried_again(self):
        self.ran("RUN-A", ["open"])
        real, tries = os.replace, []

        def busy_twice(old, new):
            tries.append(1)
            if len(tries) < 3:
                raise PermissionError(13, "in use")
            return real(old, new)
        with mock.patch.object(review_write.os, "replace", busy_twice):
            review_write.write("RUN-A")
        self.assertEqual(len(tries), 3)

    def test_if_the_swap_never_works_the_old_review_stays_and_one_line_says_so(self):
        self.review("RUN-A", ["open"])
        self.ran("RUN-B", ["open"])
        said = io.StringIO()
        with mock.patch.object(review_write.os, "replace", side_effect=PermissionError(13, "in use")), \
                redirect_stdout(said):
            review_write.after_run("RUN-B")
        self.assertTrue(said.getvalue().startswith(review_write.NONE), said.getvalue())
        for word in ("Error", "Windows", "errno", "Permission"):
            self.assertNotIn(word, said.getvalue())
        self.assertEqual(json.loads(records.review_to_read().read_text(encoding="utf-8"))["run_id"], "RUN-A")

    def test_a_copy_the_computer_refuses_means_no_review_in_plain_words(self):
        self.ran("RUN-A", ["open"])
        said = io.StringIO()
        with mock.patch.object(review_write.shutil, "copy2", side_effect=PermissionError(13, "no")), \
                redirect_stdout(said):
            review_write.after_run("RUN-A")
        self.assertTrue(said.getvalue().startswith(review_write.NONE), said.getvalue())
        for word in ("Error", "Windows", "errno", "Permission"):
            self.assertNotIn(word, said.getvalue())
        self.assertIsNone(records.review_to_read())
