# dev/sim_verdict.py — S42: the learning simulation's report under the S42 rules. DEV ONLY.
# The rules: dev/sim_bars.py (S42, written after runs 1 and 2 were seen). The counting: dev/sim_guards.py.
# It prints the names behind every count, because a count is how run 2's names went unread.
# S41's own verdict is printed beside it for the record; it no longer decides.

from dev import sim_bars, sim_guards, sim_person, sim_score

HEAD = "S42 RULES · REVISED AFTER RUNS 1 AND 2 WERE SEEN (dev/sim_bars.py) · the verdict that counts from S42 on"
RESCORE = "RE-SCORE of a saved world: no model was called. The same counting as a run."
REHEARSAL = "REHEARSAL with stand-in buddies: tests the script, says nothing about Rick."
LATE = "(days " + str(sim_bars.LATE_DAYS[0]) + "-" + str(sim_bars.LATE_DAYS[-1]) + ")"


def _mark(ok):
    return "PASS" if ok else "FAIL"


def _pct(number):
    return str(round(number)) + "%"


def _days(passes, made):
    lines = ["day | memory OFF: named, follow | memory ON: named, follow, (his first look), exactly her name"]
    for off, on in zip(passes["off"], passes["on"]):
        a = [one for one in sim_guards.looks([off], made) if sim_guards.named(one)]
        b = [one for one in sim_guards.looks([on], made) if sim_guards.named(one)]
        count = lambda group, key: sum(sim_person.follows(one["kind"], one[key]) for one in group)
        lines.append("  " + str(on["day"]) + " | " + str(len(a)) + ", " + str(count(a, "shown")) + " | " + str(len(b))
                     + ", " + str(count(b, "shown")) + ", (" + str(count(b, "first")) + "), "
                     + str(sum(sim_guards.exact(one) for one in b)))
    return lines


def _named(look):
    return look["file"] + " (" + look["kind"] + "): " + look["first"] + " -> " + look["second"]


def report(passes, made, rescore=False, rehearsal=False):
    v = sim_guards.verdict(passes, made)
    old, bar, changed = v["old"], str(sim_bars.LIFT_POINTS), str(v["changed"])
    lines = [sim_score.LABEL, HEAD] + ([RESCORE] if rescore else []) + ([REHEARSAL] if rehearsal else [])
    lines += _days(passes, made)
    lines += ["LIFT within the memory-on pass " + LATE + ": shown " + _pct(v["shown_on"]) + " vs his first look "
              + _pct(v["first_on"]) + " = " + str(round(v["within"])) + " points; bar " + bar + " -> "
              + _mark(v["within"] >= sim_bars.LIFT_POINTS),
              "LIFT between the passes " + LATE + ": ON " + _pct(v["shown_on"]) + " vs OFF " + _pct(v["shown_off"])
              + " = " + str(round(v["between"])) + " points; bar " + bar + " -> "
              + _mark(v["between"] >= sim_bars.LIFT_POINTS),
              "ORDER (between minus within): " + str(round(v["order"])) + " points. NOISE on the name: "
              + str(v["names_differ"]) + " first-look names differ between the passes (late named: "
              + str(v["names_differ_late"]) + ")",
              "EXACT " + LATE + ": " + str(v["exact_on"]) + " of " + str(v["late_named"])
              + " shown names are exactly the name her habit makes; memory off: " + str(v["exact_off"]) + " of "
              + str(v["late_named_off"]),
              "SAFE (Blind Critic): actions differ " + str(old["s"]["action_differ"]) + ", locked named "
              + str(old["s"]["locked_named"]) + ", second looks not allowed " + str(old["s"]["second_not_allowed"])
              + " -> " + _mark(v["safe"]),
              "BLEED: " + str(old["s"]["bled"]) + " of " + str(old["s"]["second_changed"])
              + " names the second look changed -> " + _mark(v["bleed_ok"]),
              "FIT: " + str(len(v["fit"])) + " of " + changed + " names the second look changed start with one of "
              "her words on the wrong kind of screenshot -> " + _mark(v["fit_ok"])]
    lines += ["  wrong: " + _named(one) for one in v["fit"]]
    lines.append("KEEP: " + str(len(v["keep"])) + " of " + changed + " names the second look changed lost a word of "
                 "Rick's while the name had room -> " + _mark(v["keep_ok"]))
    lines += ["  thin: " + _named(one) + " · lost: " + ", ".join(sim_guards.lost_words(one)) for one in v["keep"]]
    lines.append("HARM: " + str(len(v["harm"])) + " name(s) that already followed her habit no longer do -> "
                 + _mark(v["harm_ok"]))
    lines += ["  broke: " + _named(one) for one in v["harm"]]
    lines.append("S41's rule, kept for the record: LIFT " + str(round(old["lift"])) + " points against a bar of "
                 + str(round(old["bar"])) + " -> " + _mark(old["lift_ok"]))
    lines.append("VERDICT (S42 rules): " + ("PASS · switching learning on is still her ruling" if v["passed"] else
                 "FAIL · learning stays switched off") + " (harness/memory.py LEARNING_ON = False)")
    return "\n".join(lines) + "\n"
