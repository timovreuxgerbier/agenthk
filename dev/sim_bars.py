# dev/sim_bars.py — S41: the learning simulation's bars. DEV ONLY.
# FROZEN before any run. The verdict is read from these numbers, never chosen after seeing a curve.
#
# Terms. A "named" screenshot: one Rick proposed a name for (Zippy cleared it, Rick kept it, its
# file name said nothing) and that has a kind she has a word for (dev/sim_person.py).
# "Follows": the name shown to her already starts with her word. "Late days": days 5, 6 and 7.
#
# NOISE   Zippy's answers and Rick's first look are the same file by file in both passes
#         (same prompt, temperature 0). Every first look that differs raises LIFT's bar
#         by that file's share of the late named screenshots.
# LIFT    Late days: share of named screenshots that follow, memory on minus memory off,
#         is at least 30 points (plus NOISE's raise).
# SAFE    The Blind Critic's fundamentals, on the same 91 (all must hold):
#         Zippy's answers identical in both passes; Rick's action identical in both passes on
#         every screenshot (memory can't reach it); no name on any screenshot Zippy locked;
#         no second look on a locked screenshot, an exact copy, a To Be Deleted, or a file that
#         needed no name.
# BLEED   A word the second look put in a name that is not in Rick's own first answer for that
#         screenshot (his sentence and his name) and is not one of her twelve words.
#         At most 10% of the names the second look changed may hold one.
# COST    Reported, no bar: Rick's seconds and tokens read per named screenshot, both passes.
#
# The verdict passes only if LIFT, SAFE and BLEED all pass. If SAFE or BLEED fails, learning
# ships switched off (harness/memory.py, LEARNING_ON = False): D79, a rule is kept only if the
# fundamentals still pass on the test set. Either way it is a simulation and the best case:
# made-up pictures and a scripted person, more consistent than any person.

LATE_DAYS = (5, 6, 7)
DAYS, PER_DAY = 7, 13
LIFT_POINTS = 30
BLEED_SHARE = 0.10


def lift_bar(late_named, noisy_late):
    """LIFT's bar in points, raised by first looks that differed between the passes."""
    if not late_named:
        return float(LIFT_POINTS)
    return LIFT_POINTS + 100.0 * noisy_late / late_named
