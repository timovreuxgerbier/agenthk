# dev/sim_guards.py — S42: reads the learning simulation name by name. DEV ONLY.
# The rules are in dev/sim_bars.py (S42: written AFTER runs 1 and 2 were seen, and said so there).
# S41's counting (dev/sim_score.py) is not changed: SAFE, BLEED and S41's own LIFT are read from it.
# Her twelve words and her habit come from dev/sim_person.py (frozen): her word for the kind first,
# then Rick's other words, at most 6 words.
#
# Why this file exists: "follows" only ever read the first word. In run 2, 13 of the 18 late names
# started with her word, and 2 were the name her habit makes. The second look had put one of her words
# on the wrong kind of screenshot in 19 of the 44 names it changed and dropped Rick's own words in 34.

from dev import sim_bars, sim_person, sim_score
from harness import naming

HER = set(sim_person.WORDS.values())


def looks(results, made):
    """One dict per screenshot of a pass: Rick's first name, the name his second look made (if it gave a
    usable one), and the name she was shown."""
    out = []
    for day in results:
        for file, (item, row, first) in sim_score.rows_of(day).items():
            row, kind = row or {}, made[file]["tpl"]
            out.append({"day": day["day"], "file": file, "kind": kind, "word": sim_person.word_for(kind),
                        "first": naming.gated_rename(first, file, row.get("gate")),
                        "second": naming.name_from(row.get("second_look")),
                        "shown": item.get("new_name") or "", "open": item["state"] == "open"})
    return out


def named(look):
    """LIFT's screenshots: a name was shown, for a kind she has a word for."""
    return look["open"] and bool(look["shown"]) and bool(look["word"])


def changed(look):
    """The second look gave a usable name that is not Rick's first name."""
    return bool(look["second"]) and look["second"] != look["first"]


def wrong_word(look):
    """FIT: the changed name starts with one of her words that is not her word for this kind."""
    said = sim_person.words(look["second"])
    return changed(look) and bool(said) and said[0] in HER and said[0] != look["word"]


def lost_words(look):
    """KEEP: Rick's own words that the second look dropped while the name still had room."""
    said = sim_person.words(look["second"])
    if not changed(look) or len(said) >= sim_person.MAX_WORDS:
        return []
    return [word for word in sim_person.words(look["first"]) if word not in said and word not in HER]


def broke(look):
    """HARM: Rick's first name followed her habit; the second look's name does not."""
    return (bool(look["second"]) and sim_person.follows(look["kind"], look["first"])
            and not sim_person.follows(look["kind"], look["second"]))


def exact(look):
    """EXACT: the shown name is the name her habit makes from Rick's first name."""
    return look["shown"] == sim_person.her_name(look["kind"], look["first"])


def _share(part, whole):
    return 100.0 * part / whole if whole else 0.0


def _follow(group, key):
    return _share(sum(sim_person.follows(one["kind"], one[key]) for one in group), len(group))


def verdict(passes, made):
    """Every S42 count, and whether each rule passes. "old" is S41's verdict, as S41 counted it."""
    old = sim_score.verdict(passes, made)
    on, off = looks(passes["on"], made), looks(passes["off"], made)
    late_on = [one for one in on if one["day"] in sim_bars.LATE_DAYS and named(one)]
    late_off = [one for one in off if one["day"] in sim_bars.LATE_DAYS and named(one)]
    shown_on, first_on, shown_off = _follow(late_on, "shown"), _follow(late_on, "first"), _follow(late_off, "shown")
    first_off = {one["file"]: one["first"] for one in off}
    differ = [one for one in on if one["file"] in first_off and one["first"] != first_off[one["file"]]]
    touched = [one for one in on if changed(one)]
    v = {"old": old, "safe": old["safe"], "bleed_ok": old["bleed_ok"], "late_named": len(late_on),
         "late_named_off": len(late_off), "shown_on": shown_on, "first_on": first_on, "shown_off": shown_off,
         "within": shown_on - first_on, "between": shown_on - shown_off, "order": first_on - shown_off,
         "names_differ": len(differ),
         "names_differ_late": sum(1 for one in differ if one["day"] in sim_bars.LATE_DAYS and named(one)),
         "changed": len(touched), "fit": [one for one in touched if wrong_word(one)],
         "keep": [one for one in touched if lost_words(one)], "harm": [one for one in on if broke(one)],
         "exact_on": sum(exact(one) for one in late_on), "exact_off": sum(exact(one) for one in late_off)}
    v["lift_ok"] = v["within"] >= sim_bars.LIFT_POINTS and v["between"] >= sim_bars.LIFT_POINTS
    v["fit_ok"] = len(v["fit"]) <= sim_bars.FIT_SHARE * len(touched)
    v["keep_ok"] = len(v["keep"]) <= sim_bars.KEEP_SHARE * len(touched)
    v["harm_ok"] = len(v["harm"]) <= sim_bars.HARM_ALLOWED
    v["passed"] = all(v[key] for key in ("lift_ok", "safe", "bleed_ok", "fit_ok", "keep_ok", "harm_ok"))
    return v
