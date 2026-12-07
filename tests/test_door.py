# tests/test_door.py — Lane: Sphinx. S40 (D112, build A): Shyft works on the originals in Nook's
# front door, "Screenshots For Sorting". Frozen before the code (bars A2 to A11, log 30).
#   python3 -m unittest tests.test_door
# No model needed. Temporary folders only (tests/door_world.py).

import json
import os
import time
from unittest import mock

from harness import app_calls, execute, home, home_cli, home_rules, home_words as words, prefilter, \
    receipt, records, review_write, schema, sync_check
from tests.door_world import DoorWorld
from tests.review_world import PNG, World, decide

NO_SIGN = lambda folder: (sync_check.NO_SIGN, None)   # noqa: E731
HOUR = 3600


class TestReading(DoorWorld):                                              # A2, A3
    def test_a_run_reads_only_the_door_newest_first(self):
        (self.shots / "made-up.png").write_bytes(PNG + b"made up")
        now = time.time()
        self.shoot(1, when=now - 2 * HOUR)
        self.shoot(2, when=now - HOUR)
        self.assertEqual([p.name for p in prefilter.pick_screenshots(10)],
                         ["Screenshot (2).png", "Screenshot (1).png"])
        self.assertEqual(sorted(p.name for p in self.shots.iterdir()), ["made-up.png"])   # untouched

    def test_an_evaluation_run_never_reads_the_door(self):
        (self.shots / "made-up.png").write_bytes(PNG + b"made up")
        self.shoot(1)
        self.assertEqual([p.name for p in prefilter.pick_screenshots(10, batch=True)], ["made-up.png"])

    def test_copies_are_found_inside_the_folder_that_was_read(self):
        self.shoot(1, body="same")
        self.shoot(2, body="same", when=time.time() + 5)
        files = prefilter.pick_screenshots(10)
        self.assertEqual(list(prefilter.find_copies(files).values()), ["Screenshot (1).png"])


class TestNoDoor(DoorWorld):                                               # A1, A8: as today
    open_door = False

    def test_with_nook_but_no_door_a_run_reads_screenshots_as_today(self):
        (self.shots / "made-up.png").write_bytes(PNG + b"made up")
        self.assertEqual([p.name for p in prefilter.pick_screenshots(10)], ["made-up.png"])

    def test_with_no_door_the_made_up_guard_refuses_as_today(self):
        self.load("real")
        self.assertTrue(review_write.stop_before())
        self.ran("RUN-R", ["open"])
        with self.assertRaises(review_write.Problem):
            review_write.write("RUN-R")


class TestReview(DoorWorld):                                               # A4, A8
    def test_a_review_from_the_door_uses_the_originals_and_makes_no_copies(self):
        self.load("real")                                    # A8: the made-up set need not be loaded
        self.assertFalse(review_write.stop_before(self.door))
        review = self.door_review()
        self.assertEqual(review["source"], "nook")
        self.assertFalse((self.code / "demo").exists())
        first = review["items"][0]
        self.assertEqual(app_calls.review_picture(first["id"]), (PNG + b"picture-1", "png"))
        self.assertNotIn(str(self.door), json.dumps(review))   # the review names no folder path

    def test_the_saved_line_says_originals_in_nook(self):
        self.ran_door("DOOR-A", ["open"])
        with mock.patch("builtins.print") as said:
            review_write.after_run("DOOR-A", door=self.door)
        line = said.call_args[0][0]
        self.assertTrue(line.startswith(review_write.SAVED), line)
        self.assertIn("originals", line)
        self.assertNotIn("demo/", line)

    def test_apply_and_undo_act_on_the_originals_in_the_door(self):
        review = self.door_review()
        answer = app_calls.apply_decisions(decide(review, ["rent-receipt", None, None, None]))
        self.assertEqual(answer["counts"]["renamed"], 1)
        self.assertIn("rent-receipt.png", self.in_door())
        self.assertNotIn("Screenshot (1).png", self.in_door())
        app_calls.undo_last()
        self.assertEqual(self.in_door(), ["Screenshot (1).png", "Screenshot (2).png",
                                          "Screenshot (3).png", "Screenshot (4).png"])

    def test_a_path_written_into_the_review_is_never_used(self):
        review = self.door_review()
        elsewhere = self.code.parent / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "Screenshot (1).png").write_bytes(PNG + b"picture-1")
        path = records.review_to_read()
        path.write_text(json.dumps(dict(review, folder=str(elsewhere), place=str(elsewhere))), encoding="utf-8")
        app_calls.apply_decisions(decide(review, ["rent-receipt", None, None, None]))
        self.assertEqual(sorted(p.name for p in elsewhere.iterdir()), ["Screenshot (1).png"])
        self.assertIn("rent-receipt.png", self.in_door())

    def test_a_nook_review_with_no_door_is_refused_and_nothing_changes(self):
        review = self.door_review()
        moved = self.nook / "moved away"
        os.rename(self.door, moved)
        with self.assertRaises(execute.Refused):
            app_calls.apply_decisions(decide(review, ["rent-receipt", None, None, None]))
        self.assertIn("Screenshot (1).png", sorted(p.name for p in moved.iterdir()))
        self.assertFalse(app_calls.can_undo())

    def test_any_other_source_is_refused(self):
        review = self.door_review()
        twin = review_write.copies(review["run_id"])                 # a copies folder that would work
        twin.mkdir(parents=True)
        for file in self.in_door():
            (twin / file).write_bytes((self.door / file).read_bytes())
        records.review_to_read().write_text(json.dumps(dict(review, source="desktop")), encoding="utf-8")
        with self.assertRaises(execute.Refused):
            app_calls.apply_decisions(dict(decide(review, [None]), run_id=review["run_id"]))
        self.assertEqual(len(self.in_door()), 4)


class TestBinAndSkip(DoorWorld):                                           # A5, A6
    def test_to_be_deleted_is_made_in_nook_never_inside_the_door(self):
        review = self.door_review()
        app_calls.apply_decisions(decide(review, [None, None, "bin", None]))
        self.assertTrue((self.nook / "To Be Deleted" / "Screenshot (3).png").is_file())
        self.assertFalse((self.door / "To Be Deleted").exists())

    def test_what_a_receipt_holds_is_not_offered_again_until_it_is_undone(self):
        review = self.door_review(kinds=("open", "open", "open", "open", "locked"))
        made = decide(review, ["rent-receipt", None, "bin", None, None])
        made["decisions"][3] = dict(made["decisions"][3], decision="skip")          # Not now
        app_calls.apply_decisions(made)
        self.shoot(9, when=time.time() + 60)                                        # a new one
        offered = sorted(p.name for p in prefilter.pick_screenshots(10))
        self.assertEqual(offered, ["Screenshot (4).png", "Screenshot (9).png"])     # Not now + new
        app_calls.undo_last()
        offered = sorted(p.name for p in prefilter.pick_screenshots(10))
        self.assertEqual(len(offered), 6)                                           # all back

    def test_an_unreadable_receipt_means_nothing_is_offered(self):
        review = self.door_review(kinds=("open",))
        app_calls.apply_decisions(decide(review, ["rent-receipt"]))
        for path, _ in receipt.all_records(self.door):
            path.write_text("{ not json", encoding="utf-8")
        self.shoot(9)
        with mock.patch("builtins.print") as said:
            self.assertEqual(prefilter.pick_screenshots(10), [])
        self.assertIn("receipt", said.call_args[0][0])


class TestLateAndUndo(DoorWorld):                                          # A9, A10
    def test_a_screenshot_landing_after_the_review_is_left_alone(self):
        review = self.door_review()
        late = self.shoot(5, body="arrived during the review")
        app_calls.apply_decisions(decide(review, ["a", "b", "bin", None]))
        self.assertEqual(late.read_bytes(), PNG + b"arrived during the review")
        steps = [s for _, r in receipt.all_records(self.door) for s in r["steps"]]
        self.assertNotIn("Screenshot (5).png", [s["from_name"] for s in steps])

    def test_undo_never_overwrites_a_name_windows_has_used_again(self):
        review = self.door_review()
        app_calls.apply_decisions(decide(review, ["rent-receipt", None, None, None]))
        newer = self.shoot(1, body="a newer screenshot with the old name")
        answer = app_calls.undo_last()
        self.assertEqual(len(answer["left_alone"]), 1)
        self.assertEqual(newer.read_bytes(), PNG + b"a newer screenshot with the old name")
        self.assertIn("rent-receipt.png", self.in_door())


class TestHome(DoorWorld):                                                 # A7
    def test_nook_with_its_door_and_screenshots_is_still_shyfts_home(self):
        review = self.door_review()
        app_calls.apply_decisions(decide(review, [None, None, "bin", None]))
        self.assertTrue(home_rules._ours(self.nook))
        self.note.unlink()                                  # the kit's Remove deletes the note only
        made, lines = home.make(user=self.user, check=NO_SIGN)
        self.assertTrue(made, lines)
        self.assertEqual(home.where(), self.nook)

    def test_a_folder_with_only_something_named_like_the_door_is_not_ours(self):
        stranger = self.user / "stranger"
        (stranger / words.DOOR).mkdir(parents=True)
        (stranger / "To Be Deleted").mkdir()
        self.assertFalse(home_rules._ours(stranger))


class TestDoorCommand(World):                                              # A11
    def setUp(self):
        super().setUp()
        self.note = self.code.parent / "hidden" / "home.json"
        patch = mock.patch.dict(os.environ, {"SHYFT_HOME_NOTE": str(self.note)})
        patch.start()
        self.addCleanup(patch.stop)
        self.user = self.code.parent / "user"
        self.user.mkdir()

    def test_with_no_nook_it_refuses_and_makes_nothing(self):
        from harness import door
        made, lines = door.make()
        self.assertFalse(made)
        self.assertEqual(sorted(p.name for p in self.user.iterdir()), [])
        self.assertEqual(home_cli.main(["door"]), 1)

    def test_with_a_nook_note_but_no_folder_it_refuses(self):
        from harness import door
        home.make(user=self.user, check=NO_SIGN)
        (self.user / words.NAME / words.ABOUT_FILE).unlink()
        (self.user / words.NAME).rmdir()
        self.assertFalse(door.make()[0])
        self.assertFalse((self.user / words.NAME).exists())

    def test_it_opens_the_door_inside_nook_and_says_how_to_route_windows(self):
        from harness import door
        home.make(user=self.user, check=NO_SIGN)
        made, lines = door.make()
        place = self.user / words.NAME / words.DOOR
        self.assertTrue(made and place.is_dir())
        text = "\n".join(lines)
        self.assertIn(str(place), text)
        self.assertIn("Location", text)
        self.assertIn("No", text)
        before = sorted(p.name for p in (self.user / words.NAME).iterdir())
        again, lines = door.make()
        self.assertTrue(again)
        self.assertIn("already", "\n".join(lines))
        self.assertEqual(sorted(p.name for p in (self.user / words.NAME).iterdir()), before)
        with mock.patch("builtins.print"):
            self.assertEqual(home_cli.main(["door"]), 0)

    def test_files_for_sorting_says_pictures_and_points_out_the_old_folder(self):   # S43b (team ruling, Dec 6)
        from harness import door
        home.make(user=self.user, check=NO_SIGN)
        made, lines = door.make()
        self.assertEqual(words.DOOR, "Files For Sorting")
        self.assertIn(door.PICTURES, lines)
        self.assertNotIn(door.OLD_LEFT, lines)                       # no old folder: nothing to point out
        old = self.user / words.NAME / words.OLD_DOOR
        old.mkdir()
        (old / "keep.png").write_bytes(PNG)
        made, lines = door.make()
        self.assertIn(door.OLD_LEFT, lines)
        self.assertEqual([p.name for p in old.iterdir()], ["keep.png"])   # never moved or emptied
        self.assertTrue((self.user / words.NAME / words.DOOR).is_dir())
