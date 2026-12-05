# tests/test_memory.py — Lane: Sphinx. S41 (C, D114, D116): what Shyft remembers of a person's own
# changes, and what Rick may read of it. Frozen before the code (log 31, bars M1 to M10).
#   python3 -m unittest tests.test_memory
# No model needed. Temporary folders only (tests/learning_world.py).

import json
from unittest import mock

import run
from harness import app_calls, receipt, schema
from tests.learning_world import LESSONS, LearningWorld, lesson


def memory():
    from harness import memory as module                 # not on #39: imported here, so each test can run
    return module


def pairs(found):
    return [(one["rick"], one["hers"]) for one in found["lessons"]]


class TestWhatIsRemembered(LearningWorld):
    def test_her_renames_are_remembered_with_ricks_first_name(self):                  # M1
        self.apply()
        self.assertEqual(pairs(memory().load(self.door)), LESSONS)

    def test_nothing_from_locked_moved_copies_or_names_she_took_as_they_were(self):   # M1
        self.apply()
        found = memory().load(self.door)
        said = json.dumps(found)
        for word in ("salad", "blurry", "bank"):
            self.assertNotIn(word, said)
        self.assertEqual(len(found["lessons"]), 2)

    def test_undo_un_teaches(self):                                                    # M2
        self.apply()
        app_calls.undo_last()
        self.assertIsNone(memory().load(self.door))

    def test_approving_what_she_was_shown_teaches_nothing(self):                      # M3 (rewritten, fix B)
        """Run 1 (Dec 5) bled because an approval of the second look's name became "her" lesson. A lesson is
        what she was SHOWN -> what she chose, and only when she changed it (D114: her changes only)."""
        self.second_look_in_trace(1, json.dumps({"new_name": "recipe-lemon-pasta-dinner"}))
        self.apply()                                       # 1: she took the shown name as it was
        self.assertEqual(pairs(memory().load(self.door)), [LESSONS[1]])

    def test_changing_what_she_was_shown_is_a_lesson_from_the_shown_name(self):       # M3b (fix B)
        self.second_look_in_trace(1, json.dumps({"new_name": "recipe-lemon-pasta"}))
        self.apply()                                       # 1: shown recipe-lemon-pasta, she chose ...-dinner
        self.assertEqual(pairs(memory().load(self.door))[0], ("recipe-lemon-pasta", "recipe-lemon-pasta-dinner"))

    def test_no_change_no_memory(self):                                                # M4
        self.apply([("keep_text", "lemon-pasta-dinner"), ("keep_image", "bakery-colours"),
                    ("keep_text", "salad-bowl"), ("keep_image", None), ("to_be_deleted", None),
                    ("to_be_deleted", None)])
        self.assertIsNone(memory().load(self.door))

    def test_a_broken_receipt_is_no_memory_never_a_crash(self):                       # M5
        self.apply()
        for path, _ in receipt.all_records(self.door):
            path.write_text("{ not json", encoding="utf-8")
        self.assertIsNone(memory().load(self.door))

    def test_switched_off_reads_nothing(self):                                         # M6
        self.apply()
        with mock.patch.object(memory(), "LEARNING_ON", False):
            self.assertIsNone(memory().load(self.door))


class TestWhoReadsIt(LearningWorld):
    def texts_of(self, batch_mode):
        seen = {}

        def step(files, model, zippy_model, texts, *rest):
            seen.update(texts)
        with mock.patch.object(run, "_one_by_one", step), mock.patch.object(run.batch, "run", step), \
                mock.patch.object(run.where_check, "report"):
            run.propose("rick", 10, batch_mode, zippy_model="zippy")
        return seen

    def test_a_door_run_gives_rick_her_memory(self):                                  # M7
        self.apply()
        self.shoot(9, body="a new one")
        self.assertEqual(pairs(self.texts_of(False)["memory"]), LESSONS)

    def test_evaluation_runs_and_the_screenshots_folder_never_read_it(self):          # M7
        self.apply()
        (self.shots / "Screenshot (1).png").write_bytes(b"\x89PNG\r\n\x1a\nmade-up")
        self.assertIsNone(self.texts_of(True)["memory"])
        everywhere = memory().record_count.applied(self.door)      # break-test fix: lessons in ANY folder
        with mock.patch.object(memory().record_count, "applied", lambda folder: everywhere):
            self.assertIsNone(memory().load(schema.SCREENSHOTS))
            self.assertIsNotNone(memory().load(self.door))

    def test_a_move_or_a_keep_is_never_a_lesson_even_with_a_meaningful_name(self):   # M1 (break-test fix)
        row = {"run_id": "R", "file": "Screenshot (1).png", "gate": {"kind": "none", "confidence": 0.9},
               "pip_usage": {"tokens": 1}, "check_problems": [], "flagged": False,
               "raw_output": json.dumps({"reason": "A photo.", "new_name": "beach-photo", "action": "to_be_deleted",
                                         "confidence": 0.9})}
        for outcome in ("moved", "kept"):
            step = {"id": "x", "state": "open", "outcome": outcome, "from_name": "Screenshot (1).png",
                    "to_name": "old-holiday-photo.png", "asked": "old-holiday-photo"}
            with mock.patch.object(memory().record_count, "applied", lambda folder: [("R", step, row)]):
                self.assertIsNone(memory().load(self.door), outcome)


class TestWhatRickReads(LearningWorld):
    def test_a_word_becomes_a_habit_only_after_two_screenshots(self):                 # M8
        one = memory().build([lesson("lemon-pasta", "recipe-lemon-pasta")])
        self.assertNotIn("recipe", " ".join(one["habits"]))
        two = memory().build([lesson("lemon-pasta", "recipe-lemon-pasta"),
                              lesson("oat-bowl", "recipe-oat-bowl")])
        self.assertIn("recipe", " ".join(two["habits"]))

    def test_rick_reads_about_the_same_at_10_changes_or_1000(self):                   # M9
        def many(n):
            return memory().build([lesson("thing-number-" + str(i), "kind" + str(i % 12) + "-thing-" + str(i),
                                          ("keep_text", "keep_image")[i % 2], "R" + str(i).zfill(5))
                                   for i in range(n)])
        proposal = {"action": "keep_text", "new_name": "thing-number-3", "reason": "A thing."}
        small, big = many(10), many(1000)
        short = memory().note(small, memory().pick(small, proposal))
        long = memory().note(big, memory().pick(big, proposal))
        self.assertLessEqual(len(short), 1500)
        self.assertLessEqual(len(long), 1500)
        self.assertLessEqual(len(memory().pick(big, proposal)), memory().MAX_EXAMPLES)
        self.assertEqual(memory().MAX_EXAMPLES, 5)

    def test_examples_are_picked_for_this_screenshot(self):                           # M10
        found = memory().build([lesson("bakery-colours", "palette-bakery-colours", "keep_image", "R1"),
                                lesson("lemon-pasta", "recipe-lemon-pasta", "keep_text", "R2"),
                                lesson("oat-bowl", "recipe-oat-bowl", "keep_text", "R3"),
                                lesson("spring-colours", "palette-spring-colours", "keep_image", "R4"),
                                lesson("tax-dates", "notes-tax-dates", "keep_text", "R5"),
                                lesson("cafe-hours", "place-cafe-hours", "keep_text", "R6"),
                                lesson("logo-ideas", "logo-ideas-blue", "keep_image", "R7"),
                                lesson("figma-shortcuts", "notes-figma-shortcuts", "keep_text", "R8")])   # break-test fix
        picked = memory().pick(found, {"action": "keep_image", "new_name": "ocean-colours",
                                       "reason": "A colour palette in Figma."})
        self.assertEqual([one["hers"] for one in picked][:2], ["palette-spring-colours", "palette-bakery-colours"])
        self.assertTrue(all(one["action"] == "keep_image" for one in picked[:3]))
        self.assertLessEqual(len(picked), 5)



class TestShippedState(LearningWorld):
    def test_learning_ships_switched_off_after_the_s41_verdict(self):                # S41 verdict (D79)
        """The file as shipped says off (the tests above switch it on for themselves)."""
        from pathlib import Path
        text = (Path(__file__).resolve().parent.parent / "harness" / "memory.py").read_text(encoding="utf-8")
        self.assertIn("\nLEARNING_ON = False", text, "BLEED failed 20 of 44: on again only after a run passes its bars")
