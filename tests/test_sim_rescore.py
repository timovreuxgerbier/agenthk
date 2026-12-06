# tests/test_sim_rescore.py — Lane: Sphinx. S42: the words of the S42 report (dev/sim_verdict.py), and
# re-scoring a saved simulation world from its trace files (dev/sim_rescore.py). A re-score calls no model
# and writes nothing. FROZEN before the code.
#   python3 -m unittest tests.test_sim_rescore
# Hand-made days (tests/sim_world.py); temporary folders only.

import tempfile
import unittest
from pathlib import Path

from tests.sim_world import CLEAN, save, world

EARLY = [(1, "logo", "vega-logo", None), (2, "logo", "fern-logo", None),
         (3, "logo", "lane-logo", None), (4, "logo", "yoga-logo", None)]
WEEK = EARLY + CLEAN                                      # seven days, the late ones clean
COUNTS = ("within", "between", "order", "changed", "late_named", "exact_on", "exact_off",
          "names_differ", "names_differ_late", "lift_ok", "fit_ok", "keep_ok", "harm_ok", "passed")


def guards():
    from dev import sim_guards
    return sim_guards


def rescore():
    from dev import sim_rescore
    return sim_rescore


def report(passes, made, **more):
    from dev import sim_verdict
    return sim_verdict.report(passes, made, **more)


class TestReport(unittest.TestCase):
    def test_it_says_when_its_rules_were_written_and_shows_the_names(self):            # G15
        passes, made = world([(5, "pricing", "honeybook-pricing-plans", "palette-pricing-plans")] + CLEAN[1:])
        text = report(passes, made)
        self.assertIn("SIMULATION", text)
        self.assertIn("REVISED AFTER RUNS 1 AND 2 WERE SEEN", text)
        self.assertIn("FIT: 1 of 4", text)
        self.assertIn("KEEP: 1 of 4", text)
        named = "Screenshot (1).png (pricing): honeybook-pricing-plans -> palette-pricing-plans"
        self.assertIn("  wrong: " + named + "\n", text)                 # the names, not only a count (break-test fix)
        self.assertIn("  thin: " + named + " · lost: honeybook\n", text)
        self.assertIn("HARM: 0", text)
        self.assertIn("EXACT (days 5-7): 3 of 4", text)
        self.assertIn("VERDICT (S42 rules): FAIL", text)
        self.assertIn("LEARNING_ON = False", text)
        self.assertNotIn("RE-SCORE", text)

    def test_a_clean_week_reads_pass_and_a_re_score_says_it_is_one(self):              # G18
        passes, made = world(WEEK)
        text = report(passes, made, rescore=True)
        self.assertIn("VERDICT (S42 rules): PASS", text)
        self.assertNotIn("-> FAIL", text)
        self.assertIn("RE-SCORE of a saved world: no model was called", text)
        self.assertIn("LIFT within the memory-on pass (days 5-7): shown 100% vs his first look 0% = 100 points", text)
        self.assertIn("LIFT between the passes (days 5-7): ON 100% vs OFF 0% = 100 points", text)
        self.assertIn("\n  1 | 1, 0 | 1, 0, (0), 0\n", text)             # break-test fix: the day table is read too
        self.assertIn("\n  5 | 2, 0 | 2, 2, (0), 2\n", text)

    def test_exact_and_each_lift_line_say_what_they_counted(self):                     # G21, added after the breaks
        passes, made = world([(5, "pricing", "dribbble-pro-pricing-plans", "pricing-plans")] + CLEAN[1:])
        text = report(passes, made)
        self.assertIn("shown 100% vs his first look 0% = 100 points; bar 30 -> PASS", text)
        self.assertIn("EXACT (days 5-7): 3 of 4 shown names", text)    # four start with her word, three are hers
        self.assertIn("\n  5 | 2, 0 | 2, 2, (0), 1\n", text)
        passes, made = world([CLEAN[0]] + [(day, kind, first, None) for day, kind, first, _ in CLEAN[1:]])
        text = report(passes, made)
        self.assertIn("LIFT within the memory-on pass (days 5-7): shown 25% vs his first look 0% = 25 points; bar 30 -> FAIL", text)
        self.assertIn("LIFT between the passes (days 5-7): ON 25% vs OFF 0% = 25 points; bar 30 -> FAIL", text)
        self.assertIn("VERDICT (S42 rules): FAIL", text)

    def test_s41s_rule_is_printed_beside_it_for_the_record(self):
        off = [name for _, _, name, _ in EARLY] + [(name, "Another sentence.") for _, _, name, _ in CLEAN]
        passes, made = world(WEEK, off)
        text = report(passes, made)
        self.assertIn("S41's rule, kept for the record: LIFT 100 points against a bar of 130 -> FAIL", text)
        self.assertIn("VERDICT (S42 rules): PASS", text)               # the old raise no longer decides


class TestRescore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "world"
        self.passes, self.made = world(WEEK[:4] + [(5, "pricing", "honeybook-pricing-plans", "palette-pricing-plans")]
                                       + CLEAN[1:])
        save(self.folder, self.passes)

    def trace_of(self, name):
        return next((self.folder / name).rglob("trace.jsonl"))

    def test_a_saved_world_scores_the_same_as_the_run_that_made_it(self):              # G16
        loaded = rescore().load(self.folder)
        self.assertEqual([one["day"] for one in loaded["on"]], [1, 2, 3, 4, 5, 6, 7])
        live, again = guards().verdict(self.passes, self.made), guards().verdict(loaded, self.made)
        self.assertEqual({key: again[key] for key in COUNTS}, {key: live[key] for key in COUNTS})
        self.assertEqual([one["file"] for one in again["fit"]], ["Screenshot (5).png"])
        self.assertEqual(report(loaded, self.made), report(self.passes, self.made))

    def test_days_follow_the_run_ids_not_the_order_of_lines_in_the_file(self):         # G19
        path = self.trace_of("on")
        path.write_text("".join(reversed(path.read_text(encoding="utf-8").splitlines(keepends=True))), encoding="utf-8")
        again = guards().verdict(rescore().load(self.folder), self.made)
        self.assertEqual((again["late_named"], again["exact_on"], len(again["fit"])), (4, 3, 1))

    def test_a_re_score_only_reads(self):                                              # G16
        def state():
            return sorted((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in self.folder.rglob("*"))
        before = state()
        report(rescore().load(self.folder), self.made, rescore=True)
        self.assertEqual(state(), before)

    def test_a_world_that_is_not_a_whole_simulation_stops_in_plain_words(self):        # G19
        path = self.trace_of("on")
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        path.write_text("".join(lines[:-1]), encoding="utf-8")         # day 7 is gone from the memory-on pass
        with self.assertRaises(SystemExit) as stopped:
            rescore().load(self.folder)
        self.assertIn("7 days", str(stopped.exception))
        path.write_text("".join(lines), encoding="utf-8")
        self.trace_of("off").unlink()
        with self.assertRaises(SystemExit) as stopped:
            rescore().load(self.folder)
        self.assertIn("memory-off pass", str(stopped.exception))

    def test_passes_that_hold_different_screenshots_stop(self):                        # G22, added after the breaks
        path = self.trace_of("on")
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        self.assertIn("Screenshot (6).png", lines[5])                  # day 5 has two; drop one, seven days stay
        path.write_text("".join(lines[:5] + lines[6:]), encoding="utf-8")
        with self.assertRaises(SystemExit) as stopped:
            rescore().load(self.folder)
        self.assertIn("same screenshots", str(stopped.exception))

    def test_the_kinds_come_from_the_made_up_set_and_a_foreign_world_stops(self):      # G19
        with self.assertRaises(SystemExit) as stopped:
            rescore().made_for(rescore().load(self.folder))            # these are not the 91's file names
        self.assertIn("made-up set", str(stopped.exception))


class TestShippedState(unittest.TestCase):
    def test_a_live_simulation_ends_with_the_s42_report(self):                         # G23, added after the breaks
        text = (Path(__file__).resolve().parent.parent / "dev" / "simulate_learning.py").read_text(encoding="utf-8")
        self.assertIn("report += \"\\n\" + sim_verdict.report(passes, made, rehearsal=standing_in)", text)

    def test_learning_stays_off_after_the_s42_re_score(self):                          # S42 verdict
        text = (Path(__file__).resolve().parent.parent / "harness" / "memory.py").read_text(encoding="utf-8")
        line = next(one for one in text.splitlines() if one.startswith("LEARNING_ON"))
        self.assertTrue(line.startswith("LEARNING_ON = False"), "FIT, KEEP and HARM failed on runs 1 and 2")
        self.assertIn("S42", line)                                     # the reason is beside the switch


if __name__ == "__main__":
    unittest.main()
