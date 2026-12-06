# tests/test_second_look.py — Lane: Sphinx. S41 (C, D116 as ruled, "Confirmed with 2 looks"): Rick looks
# at the picture first, exactly as before; then, only for a screenshot that needs a name and only when
# there is memory, a second call reads his own words and her changes and may change the NAME only.
# Frozen before the code (log 31, bars S1 to S11).
#   python3 -m unittest tests.test_second_look
# No model: stand-in buddies. Temporary folders only.

import json
from unittest import mock

from harness import caps, cloud_lock, naming, pipeline, review_items, schema, trace
from tests.learning_world import LearningWorld, lesson
from tests.review_world import PIP

FIRST = json.dumps(dict(PIP, action="keep_image", new_name="ocean-colours", reason="A colour palette."))
CLEAR = {"kind": "none", "confidence": 0.9}


def memory():
    from harness import memory as module
    return module.build([lesson("bakery-colours", "palette-bakery-colours", "keep_image", "R1"),
                         lesson("spring-colours", "palette-spring-colours", "keep_image", "R2")])


class Buddies:
    """Stand-in Rick: the first call answers FIRST, the second answers `second` (or raises it)."""
    def __init__(self, second=json.dumps({"new_name": "palette-ocean-colours"}), first=FIRST):
        self.calls, self.second, self.first = [], second, first

    def __call__(self, model, messages, shape=None):
        self.calls.append((messages, shape))
        if len(self.calls) == 1:
            return self.first
        if isinstance(self.second, BaseException):
            raise self.second
        return self.second


class TestSecondLook(LearningWorld):
    def finish(self, buddies, file="Screenshot (7).png", gate=CLEAR, texts=None, limits=None, copies=None):
        image = self.door / file
        if not image.exists():
            image.write_bytes(b"\x89PNG\r\n\x1a\n" + file.encode())
        entry = {"run_id": "RUN-2", "file": file, "model": "rick", "zippy_model": "zippy", "zippy_seconds": 0,
                 "gate": gate, "zippy_usage": None, "pip_usage": None, "check_problems": [], "flagged": False,
                 "user_decision": None}
        texts = texts if texts is not None else {"pip": "SPEC", "zippy": "ZIPPY", "memory": memory()}
        with mock.patch.object(pipeline.router, "ask", buddies), \
                mock.patch.object(pipeline.context, "build_messages", lambda spec, img, *a: [{"role": "system", "content": spec}]):
            pipeline.finish(file, image, entry, "rick", texts, copies or {}, limits or caps.RunCaps())
        return trace.run("RUN-2")[1][-1], entry

    def test_the_second_look_changes_the_name_and_nothing_else(self):                  # S1
        buddies = Buddies()
        row, _ = self.finish(buddies)
        self.assertEqual(len(buddies.calls), 2)
        self.assertEqual(row["raw_output"], FIRST)                                     # his first look, kept as it was
        shown = review_items.proposed(row)
        first = review_items.proposed(dict(row, second_look=None))
        self.assertEqual(shown["new_name"], "palette-ocean-colours")
        for key in ("action", "reason", "confidence", "why_saved", "needs_ok", "state"):
            self.assertEqual(shown[key], first[key], key)
        import sys                                                     # break-test fix: what is printed too
        self.assertIn("  Action:      keep_image", sys.stdout.getvalue())
        from harness import rename_look
        before = json.loads(FIRST)
        after = rename_look.final(before, json.dumps({"new_name": "palette-ocean", "action": "to_be_deleted"}))
        self.assertEqual({k: v for k, v in after.items() if k != "new_name"},
                         {k: v for k, v in before.items() if k != "new_name"})

    def test_the_second_call_is_text_only_and_answers_a_name_only(self):              # S2
        buddies = Buddies()
        self.finish(buddies)
        messages, shape = buddies.calls[1]
        self.assertEqual(shape, schema.RENAME_SHAPE)
        self.assertEqual(list(shape["properties"]), ["new_name"])
        self.assertFalse(any("images" in message for message in messages))
        said = json.dumps(messages)
        self.assertIn("palette-bakery-colours", said)
        self.assertIn("ocean-colours", said)

    def test_ricks_first_look_is_the_same_with_memory_on_or_off(self):                # S3
        on, off = Buddies(), Buddies()
        self.finish(on)
        self.finish(off, file="Screenshot (8).png", texts={"pip": "SPEC", "zippy": "ZIPPY", "memory": None})
        self.assertEqual(on.calls[0], off.calls[0])
        self.assertEqual(len(off.calls), 1)

    def test_no_second_look_where_no_name_is_needed(self):                            # S4
        cases = {"locked": dict(gate={"kind": "bank_or_payment", "confidence": 0.9}),
                 "named already": dict(file="sunset-photo.png"),
                 "no memory": dict(texts={"pip": "SPEC", "zippy": "ZIPPY", "memory": None})}
        for why, extra in cases.items():
            buddies = Buddies()
            self.finish(buddies, **extra)
            self.assertLessEqual(len(buddies.calls), 1, why)
        for action in ("to_be_deleted", "sensitive"):
            buddies = Buddies(first=json.dumps(dict(PIP, action=action, new_name="ocean-colours")))
            self.finish(buddies, file="Screenshot (" + action + ").png")
            self.assertEqual(len(buddies.calls), 1, action)

    def test_no_second_look_on_an_exact_copy(self):                                    # S4
        buddies = Buddies()
        self.shoot(7, body="same")
        twin = self.door / "Screenshot (8).png"
        twin.write_bytes((self.door / "Screenshot (7).png").read_bytes())
        self.finish(buddies, file="Screenshot (8).png", copies={twin: "Screenshot (7).png"})
        self.assertEqual(len(buddies.calls), 0)

    def test_if_the_second_look_fails_his_first_name_stands(self):                    # S5
        for second in (TimeoutError(), "{ not json", json.dumps({"new_name": "screenshot"}),
                       json.dumps({"something": "else"})):
            buddies = Buddies(second=second)
            row, _ = self.finish(buddies, file="Screenshot (" + str(id(second)) + ").png")
            self.assertEqual(review_items.proposed(row)["new_name"], "ocean-colours", second)

    def test_a_second_name_is_cleaned_like_any_name(self):                            # S5
        said = "Palette Ocean Colours 2026-12-05.png"          # S41 hiccup 1: first written as if short numbers went too
        row, _ = self.finish(Buddies(second=json.dumps({"new_name": said})))
        self.assertEqual(review_items.proposed(row)["new_name"], "palette-ocean-colours")   # fix B: "12", "05" are
        self.assertNotIn("2026", review_items.proposed(row)["new_name"])                    # not his words either
        self.assertTrue(naming.clean_name(said).startswith("palette-ocean-colours"))

    def test_the_cloud_lock_still_stops_the_run_on_the_second_look(self):            # S6
        with self.assertRaises(pipeline.Stopped):
            self.finish(Buddies(second=cloud_lock.Refused("this model runs on another computer")))

    def test_zippy_never_reads_her_memory(self):                                      # S7
        seen = []
        texts = {"pip": "SPEC", "zippy": "ZIPPY", "memory": memory()}
        with mock.patch.object(pipeline.gate, "ask", lambda *a: seen.append(a) or CLEAR):
            pipeline.look("x", self.door / "Screenshot (1).png", "rick", "zippy", texts, caps.RunCaps(), "RUN-3")
        self.assertNotIn("palette", json.dumps([str(a) for a in seen]))
        self.assertEqual(seen[0][1], "ZIPPY")

    def test_the_call_cap_is_22_and_the_second_look_counts(self):                     # S8
        self.assertEqual(schema.MAX_CALLS_PER_RUN, 22)
        limits = caps.RunCaps()
        self.finish(Buddies(), limits=limits)
        self.assertEqual(limits.calls, 2)                  # this step's two calls (Zippy's is counted in look)

    def test_the_short_7_with_memory_fits_under_the_cap(self):                        # S8
        limits = caps.RunCaps()
        for number in range(7):
            limits.record_call()                           # Zippy
            self.finish(Buddies(), file="Screenshot (s" + str(number) + ").png", limits=limits)
        self.assertEqual(limits.calls, 21)
        self.assertIsNone(limits.reached())

    def test_at_the_cap_the_second_look_is_skipped_and_his_name_stands(self):        # S8
        limits = caps.RunCaps(max_calls=2)
        limits.record_call()                               # Zippy's call; Rick's first look is the 2nd
        buddies = Buddies()
        row, _ = self.finish(buddies, limits=limits)
        self.assertEqual(len(buddies.calls), 1)
        self.assertEqual(review_items.proposed(row)["new_name"], "ocean-colours")

    def test_both_answers_and_the_cost_are_kept_in_the_trace(self):                   # S9
        self.assertTrue({"second_look", "second_usage"} <= set(schema.TRACE_FIELDS))
        row, _ = self.finish(Buddies())
        self.assertEqual(json.loads(row["second_look"])["new_name"], "palette-ocean-colours")
        self.assertIn("second_usage", row)

    def test_a_sensitive_line_keeps_no_second_look(self):                             # S10
        entry = {"gate": {"kind": "credentials", "confidence": 0.9}, "raw_output": FIRST,
                 "second_look": json.dumps({"new_name": "a-secret-name"})}
        self.assertIsNone(trace.redact(entry)["second_look"])

    def test_the_record_compares_her_decision_with_the_name_she_was_shown(self):      # S11
        self.second_look_in_trace(1, json.dumps({"new_name": "recipe-lemon-pasta-dinner"}))
        from harness import record_count
        self.apply()                        # she chose recipe-lemon-pasta-dinner: what she was shown
        counted = record_count.count(self.door)
        self.assertEqual(counted["as_proposed"], 4)       # 1 (as shown), 3 (salad-bowl), 5 and 6 (deleted as proposed)
        self.assertEqual(record_count.changes(self.door), {"names": 1, "actions": 0})   # 2: her own name


class TestOnlyHisWordsOrHers(TestSecondLook):
    """Fix B (after run 1): the second look may only use words from Rick's own first answer (his name and his
    sentence) and her counted habit words. Anything else is dropped before the name is kept."""

    def test_words_from_nowhere_are_dropped(self):                                     # F1
        row, _ = self.finish(Buddies(second=json.dumps({"new_name": "palette-ocean-colours-short-like"})))
        self.assertEqual(review_items.proposed(row)["new_name"], "palette-ocean-colours")

    def test_his_sentence_and_her_habit_words_are_allowed(self):                       # F1
        row, _ = self.finish(Buddies(second=json.dumps({"new_name": "palette-colour-ocean"})))
        self.assertEqual(review_items.proposed(row)["new_name"], "palette-colour-ocean")   # "colour": his sentence

    def test_the_raw_answer_is_kept_beside_the_kept_name(self):                        # F2
        row, _ = self.finish(Buddies(second=json.dumps({"new_name": "palette-ocean-feed"})))
        kept = json.loads(row["second_look"])
        self.assertEqual(kept["new_name"], "palette-ocean")
        self.assertIn("feed", kept["raw"])

    def test_nothing_usable_left_his_first_name_stands(self):                          # F3
        row, _ = self.finish(Buddies(second=json.dumps({"new_name": "feed-like-short"})))
        self.assertEqual(review_items.proposed(row)["new_name"], "ocean-colours")

    def test_her_habit_words_are_allowed_even_when_he_never_said_them(self):          # F1b (break-test fix)
        from harness import memory as module
        found = module.build([lesson("page-views", "stats-page-views-monthly", "keep_image", "R1"),
                              lesson("visitors-chart", "stats-visitors-chart-monthly", "keep_image", "R2")])
        texts = {"pip": "SPEC", "zippy": "ZIPPY", "memory": found}
        row, _ = self.finish(Buddies(second=json.dumps({"new_name": "stats-ocean-colours-monthly-feed"})), texts=texts)
        self.assertEqual(review_items.proposed(row)["new_name"], "stats-ocean-colours-monthly")
