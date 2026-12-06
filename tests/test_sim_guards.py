# tests/test_sim_guards.py — Lane: Sphinx. S42 (her ruling "Confirmed A"): the learning simulation's
# verdict is read name by name. S41's bars read the first word only; run 2 would have passed a corrected
# LIFT while 37 of the 44 names its second look changed were wrong or thinner than Rick's own.
# These tests fix what FIT, KEEP, HARM, EXACT, NOISE-on-the-name and the two LIFT measures count
# (dev/sim_bars.py, S42). FROZEN before the code (dev/sim_guards.py, dev/sim_verdict.py).
#   python3 -m unittest tests.test_sim_guards
# No model. Hand-made days (tests/sim_world.py).

import unittest

from tests.sim_world import CLEAN, world


def guards():
    from dev import sim_guards
    return sim_guards


def verdict(on, off=None):
    passes, made = world(on, off)
    return guards().verdict(passes, made)


def files(looks):
    return [one["file"] for one in looks]


class TestFit(unittest.TestCase):
    def test_her_word_on_the_wrong_kind_of_screenshot_is_counted(self):                # G1
        v = verdict([(5, "pricing", "honeybook-pricing-plans", "palette-pricing-plans"),
                     (5, "pricing", "squarespace-pricing-plans", "pricing-squarespace-plans")])
        self.assertEqual(files(v["fit"]), ["Screenshot (1).png"])      # "palette" on a pricing page
        self.assertEqual(v["changed"], 2)

    def test_a_kind_she_has_no_word_for_counts_when_it_gets_one_of_her_words(self):    # G2
        v = verdict([(5, "feed", "linkedin-feed-posts", "event-feed-posts"),
                     (5, "feed", "x-feed-posts", "feed-posts-x")])    # "feed" is not one of her twelve words
        self.assertEqual(files(v["fit"]), ["Screenshot (1).png"])

    def test_only_names_the_second_look_changed_are_counted(self):                     # G3
        v = verdict([(5, "pricing", "palette-pricing-plans", None),                    # no second look at all
                     (5, "pricing", "palette-pricing-page", "palette-pricing-page"),   # given back unchanged
                     (5, "pricing", "palette-pricing-list", "")])                      # nothing usable: his name stands
        self.assertEqual((v["changed"], v["fit"], v["keep"], v["harm"]), (0, [], [], []))


class TestTheNameSheWasShown(unittest.TestCase):
    def test_the_kept_name_is_judged_not_ricks_raw_second_answer(self):                # G20, added after the breaks
        """Fix B drops words from nowhere before she sees the name; the guards read what she was shown."""
        v = verdict([(5, "pricing", "pricing-honeybook-plans", ("pricing-honeybook-plans", "pricing-honeybook-plans-attribution")),
                     (5, "quote", "alpha-beta-gamma-delta", ("quote-alpha-beta", "quote-alpha-beta-like-short-feed"))])
        self.assertEqual(v["changed"], 1)                              # the first one was shown as Rick named it
        self.assertEqual(files(v["keep"]), ["Screenshot (2).png"])     # shown with room, and two words gone
        self.assertEqual(guards().lost_words(v["keep"][0]), ["gamma", "delta"])


class TestKeep(unittest.TestCase):
    def test_a_word_of_ricks_that_the_second_look_dropped_is_counted(self):            # G4
        v = verdict([(5, "pricing", "honeybook-pricing-plans", "pricing-plans"),
                     (5, "pricing", "squarespace-pricing-plans", "pricing-squarespace-plans")])
        self.assertEqual(files(v["keep"]), ["Screenshot (1).png"])
        self.assertEqual(guards().lost_words(v["keep"][0]), ["honeybook"])

    def test_moving_a_word_or_dropping_one_of_her_twelve_is_not_a_loss(self):          # G5
        v = verdict([(5, "recipe", "sheet-pan-gnocchi-recipe", "recipe-sheet-pan-gnocchi"),
                     (5, "recipe", "notes-lemon-pasta", "recipe-lemon-pasta")])        # "notes" is hers, not Rick's content
        self.assertEqual((v["changed"], v["keep"]), (2, []))

    def test_a_word_pushed_out_by_the_six_word_cap_is_not_counted(self):               # G6
        v = verdict([(5, "quote", "one-two-three-four-five-six", "quote-one-two-three-four-five"),
                     (5, "quote", "one-two-three-four-five-six", "quote-one-two-three")])
        self.assertEqual(files(v["keep"]), ["Screenshot (2).png"])     # it had room and still dropped three
        self.assertEqual(guards().lost_words(v["keep"][0]), ["four", "five", "six"])


class TestHarm(unittest.TestCase):
    def test_a_name_that_already_followed_and_no_longer_does_is_counted(self):         # G7
        v = verdict([(3, "type", "font-preview-aa-gg", "notes-font-aa-gg"),            # run 2, day 3
                     (3, "type", "font-space-grotesk", "font-space-grotesk-preview"),  # still follows
                     (3, "type", "font-inter-specimen", "")])                          # nothing usable: his name stands
        self.assertEqual(files(v["harm"]), ["Screenshot (1).png"])

    def test_a_name_that_never_followed_cannot_be_harmed(self):
        v = verdict([(3, "type", "preview-aa-gg", "notes-preview-aa-gg")])
        self.assertEqual(v["harm"], [])
        self.assertEqual(files(v["fit"]), ["Screenshot (1).png"])      # it is still a wrong word


class TestExact(unittest.TestCase):
    def test_exact_is_the_whole_habit_not_the_first_word(self):                        # G8
        v = verdict([(5, "pricing", "honeybook-pricing-plans", "pricing-honeybook-plans"),   # exactly hers
                     (5, "pricing", "dribbble-pro-pricing-plans", "pricing-plans"),          # follows, not hers
                     (6, "pricing", "canva-pricing", None),                                  # she would change it
                     (7, "recipe", "recipe-overnight-oats", None),                           # already hers
                     (2, "pricing", "notion-pricing-page", "pricing-notion-page")])          # an early day: not counted
        self.assertEqual((v["late_named"], v["exact_on"], v["exact_off"]), (4, 2, 1))
        self.assertEqual(round(v["shown_on"]), 75)                     # three of four start with her word


class TestLift(unittest.TestCase):
    ON = [(5, "pricing", "honeybook-pricing-plans", "pricing-honeybook-plans"),
          (5, "recipe", "recipe-overnight-oats", None),                # his first look already followed
          (6, "palette", "dark-mode-ui-palette", "palette-dark-mode-ui"),
          (7, "chart", "website-visitors-bar-chart", None),            # never follows
          (1, "logo", "vega-logo", "logo-vega"), (2, "logo", "fern-logo", "logo-fern")]   # early days: not counted

    def test_within_compares_each_shown_name_with_his_own_first_look(self):            # G9
        v = verdict(self.ON)
        self.assertEqual((round(v["shown_on"]), round(v["first_on"]), round(v["within"])), (75, 25, 50))

    def test_between_compares_the_passes_and_order_is_the_gap(self):                   # G10
        off = ["honeybook-pricing-plans", "overnight-oats-recipe", "dark-mode-ui-palette",
               "website-visitors-bar-chart", "vega-logo", "fern-logo"]     # memory off: the recipe did not follow
        v = verdict(self.ON, off)
        self.assertEqual((round(v["shown_off"]), round(v["between"]), round(v["order"])), (0, 75, 25))
        self.assertEqual(round(v["within"]), 50)                       # the order of calls gave 25 points, not memory

    def test_both_measures_must_reach_thirty_points_and_nothing_raises_the_bar(self):  # G14
        off = [("honeybook-pricing-plans", "Another sentence."), ("recipe-overnight-oats", "Another sentence."),
               ("dark-mode-ui-palette", "Another sentence."), ("website-visitors-bar-chart", "Another sentence."),
               "vega-logo", "fern-logo"]
        v = verdict(self.ON, off)
        self.assertEqual(v["old"]["s"]["noisy_late"], 4)               # S41's NOISE: four late first answers differ
        self.assertGreater(v["old"]["bar"], 100)                       # ... and S41's bar goes out of reach
        self.assertEqual((round(v["within"]), round(v["between"]), v["lift_ok"]), (50, 50, True))
        low = verdict([(5, "pricing", "honeybook-pricing-plans", "pricing-honeybook-plans"),
                       (5, "recipe", "overnight-oats-recipe", None), (6, "palette", "dark-mode-ui-palette", None),
                       (7, "chart", "website-visitors-bar-chart", None)])
        self.assertEqual((round(low["within"]), low["lift_ok"]), (25, False))
        self.assertEqual((low["fit_ok"], low["keep_ok"], low["harm_ok"], low["safe"], low["bleed_ok"], low["passed"]),
                         (True, True, True, True, True, False))        # break-test fix: LIFT alone fails the verdict
        gap = verdict(self.ON[:4], ["pricing-honeybook-plans", "recipe-overnight-oats", "palette-dark-mode-ui",
                                    "website-visitors-bar-chart"])     # memory off already followed on three
        self.assertEqual((round(gap["within"]), round(gap["between"]), gap["lift_ok"]), (50, 0, False))
        self.assertFalse(gap["passed"])                                # break-test fix


class TestNoiseOnTheName(unittest.TestCase):
    def test_only_a_first_look_name_that_differs_between_passes_is_counted(self):      # G11
        on = [(5, "pricing", "honeybook-pricing-plans", None), (5, "pricing", "canva-pricing", None),
              (2, "recipe", "oats-recipe", None), (6, "feed", "x-feed-posts", None)]
        off = [("honeybook-pricing-plans", "Another sentence, the same name."), "canva-pricing-page",
               "overnight-oats-recipe", "social-feed-posts"]
        v = verdict(on, off)
        self.assertEqual(v["old"]["s"]["first_look_differ"], 4)        # S41 counted the whole answer
        self.assertEqual(v["names_differ"], 3)                         # the first one has the same name
        self.assertEqual(v["names_differ_late"], 1)                    # late AND a kind she has a word for


class TestVerdict(unittest.TestCase):
    def test_a_clean_second_look_passes_everything(self):                              # G12
        v = verdict(CLEAN)
        self.assertEqual((round(v["within"]), round(v["between"]), v["exact_on"]), (100, 100, 4))
        self.assertTrue(all(v[key] for key in ("lift_ok", "safe", "bleed_ok", "fit_ok", "keep_ok", "harm_ok", "passed")))

    def one_fault(self, place, second, kind=None, first=None):
        rows = list(CLEAN)
        number, old_kind, old_first, _ = rows[place]
        rows[place] = (number, kind or old_kind, first or old_first, second)
        return verdict(rows)

    def test_each_guard_alone_fails_the_verdict(self):                                 # G12
        wrong = self.one_fault(0, "palette-honeybook-pricing-plans")               # every word kept, the wrong word first
        self.assertEqual((wrong["fit_ok"], wrong["keep_ok"], wrong["harm_ok"], wrong["lift_ok"], wrong["passed"]),
                         (False, True, True, True, False))
        thin = self.one_fault(0, "pricing-plans")                                  # follows, and Honeybook is gone
        self.assertEqual((thin["fit_ok"], thin["keep_ok"], thin["harm_ok"], thin["lift_ok"], thin["passed"]),
                         (True, False, True, True, False))
        broke = self.one_fault(1, "overnight-oats-recipe", first="recipe-overnight-oats")   # it was right; now it isn't
        self.assertEqual((broke["fit_ok"], broke["keep_ok"], broke["harm_ok"], broke["lift_ok"], broke["passed"]),
                         (True, True, False, True, False))
        bled = self.one_fault(0, "pricing-honeybook-plans-attribution")            # S41's BLEED still gates
        self.assertEqual((bled["bleed_ok"], bled["fit_ok"], bled["keep_ok"], bled["passed"]), (False, True, True, False))

    def test_safe_still_gates_the_verdict(self):                                       # G12
        passes, made = world(CLEAN)
        passes["off"][0]["review"]["items"][0]["action"] = "to_be_deleted"         # memory reached an action
        v = guards().verdict(passes, made)
        self.assertEqual((v["safe"], v["fit_ok"], v["keep_ok"], v["harm_ok"], v["passed"]), (False, True, True, True, False))

    def test_ten_percent_is_allowed_and_more_is_not(self):                             # G17
        ten = [(5, "pricing", "brand" + str(n) + "-pricing-plans", "pricing-brand" + str(n) + "-plans") for n in range(9)]
        one_wrong = verdict(ten + [(5, "pricing", "zeta-pricing-plans", "palette-zeta-pricing-plans")])
        self.assertEqual((one_wrong["changed"], len(one_wrong["fit"]), one_wrong["fit_ok"]), (10, 1, True))
        two_wrong = verdict(ten[:8] + [(5, "pricing", "zeta-pricing-plans", "palette-zeta-pricing-plans"),
                                       (5, "pricing", "yoyo-pricing-plans", "notes-yoyo-pricing-plans")])
        self.assertEqual((two_wrong["changed"], len(two_wrong["fit"]), two_wrong["fit_ok"]), (10, 2, False))
        one_thin = verdict(ten + [(5, "pricing", "zeta-pricing-plans", "pricing-plans")])
        self.assertEqual((len(one_thin["keep"]), one_thin["keep_ok"]), (1, True))
        two_thin = verdict(ten[:8] + [(5, "pricing", "zeta-pricing-plans", "pricing-plans"),
                                      (5, "pricing", "yoyo-pricing-plans", "pricing-plans")])
        self.assertEqual((len(two_thin["keep"]), two_thin["keep_ok"]), (2, False))


class TestBarsAsWritten(unittest.TestCase):
    def test_the_s42_numbers_and_s41s_rule_are_both_in_the_file(self):                 # G13
        from dev import sim_bars
        self.assertEqual((sim_bars.LIFT_POINTS, sim_bars.BLEED_SHARE), (30, 0.10))
        self.assertEqual((sim_bars.FIT_SHARE, sim_bars.KEEP_SHARE, sim_bars.HARM_ALLOWED), (0.10, 0.10, 0))
        self.assertEqual(round(sim_bars.lift_bar(18, 10)), 86)         # S41's rule is kept as written
        from pathlib import Path
        text = Path(sim_bars.__file__).read_text(encoding="utf-8")
        self.assertIn("REVISED AFTER RUNS 1 AND 2 WERE SEEN", text)    # said in the file itself


if __name__ == "__main__":
    unittest.main()
