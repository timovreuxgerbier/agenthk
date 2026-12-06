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


# ===== S42 (Dec 5, 2026, her ruling "Confirmed A"): REVISED AFTER RUNS 1 AND 2 WERE SEEN. ===========
# The second line of this file says "never chosen after seeing a curve". What follows WAS written after
# two runs, by reading run 2 name by name. Every note says so. S41's rules above stay as they were
# written and still print (dev/sim_score.py). From S42 on, the verdict that counts is read from the
# rules below (dev/sim_guards.py).
#
# Why.
# 1. NOISE counted any difference in Rick's whole first answer and assumed it was random. It is order:
#    at temperature 0 each pass is the same file by file from run to run, and the two passes differ on
#    the same 28 answers. Only 6 of those 28 differ in the NAME. The rule raised LIFT's bar by 56 points.
# 2. "Follows" reads the first word only. In run 2 the second look put one of her words first on the
#    wrong kind of screenshot (a pricing page shown as "palette-pricing-plans") and dropped Rick's own
#    words (Honeybook, Squarespace, the quote itself). BLEED lets any of her twelve words through and
#    never counts a lost word, so no bar could see either.
#
# NOISE   Changed. Counted on the NAME our code would apply from Rick's first look, file by file in both
#         passes. Reported with ORDER. It no longer raises LIFT's bar.
# LIFT    Changed. Two measures on the late days; BOTH must be at least 30 points, with no raise.
#         WITHIN  (new, the first one to read): inside the memory-on pass, the share of named screenshots
#                 whose SHOWN name follows, minus the share whose FIRST-look name follows. Same
#                 screenshots, same calls before them: the only difference is the second look.
#         BETWEEN (S41's): shown names, memory on minus memory off.
#         ORDER   Reported, no bar: BETWEEN minus WITHIN. What the order of calls alone did to "follows".
# SAFE    Unchanged.
# BLEED   Unchanged.
# FIT     New. A name the second look changed starts with one of her twelve words that is NOT her word
#         for that kind of screenshot. A kind she has no word for counts: none of her words fits it.
#         At most 10% of the names the second look changed.
# KEEP    New. A name the second look changed lost a word of Rick's own first name that is not one of
#         her twelve words, while the new name still had room (fewer than 6 words). Her habit keeps
#         Rick's other words (dev/sim_person.py). At most 10% of the names the second look changed.
# HARM    New. Rick's first name already followed her habit and the shown name no longer does.
#         None allowed.
# EXACT   New. Reported beside LIFT, no bar: late days, the share of named screenshots whose shown name
#         is exactly the name her habit makes from Rick's first name (her word first, his other words
#         kept, at most 6 words).
#
# The S42 verdict passes only if LIFT (both measures), SAFE, BLEED, FIT, KEEP and HARM all pass. If any
# guard fails, learning stays switched off (harness/memory.py, LEARNING_ON = False).

FIT_SHARE = 0.10
KEEP_SHARE = 0.10
HARM_ALLOWED = 0
