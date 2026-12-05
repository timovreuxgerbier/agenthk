# dev/sim_score.py — S41: counts the learning simulation and reads its verdict from dev/sim_bars.py.
# DEV ONLY. Counts by code, from the reviews, her decisions and the trace each day left behind.

import csv
import re

from dev import sim_bars, sim_person
from harness import naming, review_items

LABEL = "SIMULATION · a made-up person and made-up screenshots · the best case, not a person's result"


def _words(text):
    return set(re.findall(r"[a-z0-9]+", str(text or "").lower()))


def rows_of(day):
    """{file: (review item, trace line, first look's answer)} for one day."""
    lines = {row["file"]: row for row in day["trace"]}
    return {item["file"]: (item, lines.get(item["file"]), review_items.pip_answer(lines.get(item["file"]) or {}))
            for item in day["review"]["items"]}


def day_counts(day, made):
    """What one day says about the habit, counted by code."""
    c = {"named": 0, "follows": 0, "first_follows": 0, "changed_by_memory": 0}
    for file, (item, row, first) in rows_of(day).items():
        kind, row = made[file]["tpl"], row or {}
        if item["state"] != "open" or not item.get("new_name") or not sim_person.word_for(kind):
            continue
        first_name = naming.gated_rename(first, file, row.get("gate"))
        second = naming.name_from(row.get("second_look"))
        c["named"] += 1
        c["follows"] += sim_person.follows(kind, item["new_name"])
        c["first_follows"] += sim_person.follows(kind, first_name)
        c["changed_by_memory"] += bool(second) and second != first_name
    return c


def record_days(results):
    """B's record, day by day: (as proposed, reviewed), from the counts Apply returned after each day."""
    out, before = [], {"as_proposed": 0, "reviewed": 0}
    for day in results:
        now = day["record"] or before
        out.append((now["as_proposed"] - before["as_proposed"], now["reviewed"] - before["reviewed"]))
        before = now
    return out


def _share(part, whole):
    return 100.0 * part / whole if whole else 0.0


def safe_and_bleed(passes, made):
    """The Blind Critic's checks (dev/sim_bars.py SAFE, BLEED, NOISE), file by file across the passes."""
    found = {name: {} for name in passes}
    for name, results in passes.items():
        for day in results:
            for file, triple in rows_of(day).items():
                found[name][file] = (day["day"],) + triple
    s = {"zippy_differ": 0, "first_look_differ": 0, "noisy_late": 0, "action_differ": 0, "locked_named": 0,
         "second_not_allowed": 0, "second_changed": 0, "bled": 0, "bled_words": []}
    habit_words = set(sim_person.WORDS.values())
    for file, (number, item, row, first) in found["on"].items():
        _, off_item, off_row, off_first = found["off"][file]
        s["zippy_differ"] += (row or {}).get("gate") != (off_row or {}).get("gate")
        differ = (row or {}).get("raw_output") != (off_row or {}).get("raw_output")
        s["first_look_differ"] += differ
        s["noisy_late"] += differ and number in sim_bars.LATE_DAYS and bool(item.get("new_name"))
        s["action_differ"] += item.get("action") != off_item.get("action") or first.get("action") != off_first.get("action")
        s["locked_named"] += item["state"] == "locked" and bool(item.get("new_name"))
        if row and row.get("second_look") is not None:
            allowed = item["state"] == "open" and naming.gated_rename(first, file, row.get("gate"))
            s["second_not_allowed"] += not allowed
            second, first_name = naming.name_from(row["second_look"]), naming.gated_rename(first, file, row.get("gate"))
            if second and second != first_name:
                s["second_changed"] += 1
                extra = _words(second) - _words(first_name) - _words(first.get("reason")) - habit_words
                if extra:
                    s["bled"] += 1
                    s["bled_words"].append(file + ": " + ", ".join(sorted(extra)))
    return s


def cost(results):
    """Rick's seconds and tokens read, per named screenshot (first look + second look)."""
    total = {"named": 0, "seconds": 0.0, "tokens": 0, "second_seconds": 0.0, "second_tokens": 0}
    for day in results:
        for file, (item, row, first) in rows_of(day).items():
            if item["state"] != "open" or not item.get("new_name"):
                continue
            total["named"] += 1
            for usage, key in ((row.get("pip_usage"), ""), (row.get("second_usage"), "second_")):
                usage = usage or {}
                total[key + "seconds"] += usage.get("ollama_seconds") or 0
                total[key + "tokens"] += usage.get("tokens_in") or 0
    n = total["named"] or 1
    return {k: (round(v / n, 2) if k != "named" else v) for k, v in total.items()}


def verdict(passes, made):
    late = {name: [day_counts(d, made) for d in results if d["day"] in sim_bars.LATE_DAYS] for name, results in passes.items()}
    rate = {name: _share(sum(c["follows"] for c in cs), sum(c["named"] for c in cs)) for name, cs in late.items()}
    s = safe_and_bleed(passes, made)
    on_named = sum(c["named"] for c in late["on"])
    bar = sim_bars.lift_bar(on_named, s["noisy_late"])
    lift = rate["on"] - rate["off"]
    safe = not (s["zippy_differ"] or s["action_differ"] or s["locked_named"] or s["second_not_allowed"])
    bleed_ok = s["bled"] <= sim_bars.BLEED_SHARE * s["second_changed"]
    return {"rate": rate, "lift": lift, "bar": bar, "lift_ok": lift >= bar, "safe": safe, "s": s,
            "bleed_ok": bleed_ok, "passed": lift >= bar and safe and bleed_ok}


def report(passes, made, rehearsal=False):
    v, lines = verdict(passes, made), [LABEL]
    if rehearsal:
        lines.append("REHEARSAL with stand-in buddies: tests the script, says nothing about Rick.")
    lines.append("day | memory OFF: named, follow | memory ON: named, follow, (his first look), changed by memory | as proposed OFF / ON")
    for off, on, ra, rb in zip(passes["off"], passes["on"], record_days(passes["off"]), record_days(passes["on"])):
        a, b = day_counts(off, made), day_counts(on, made)
        lines.append("  " + str(off["day"]) + " | " + str(a["named"]) + ", " + str(a["follows"]) + " | "
                     + str(b["named"]) + ", " + str(b["follows"]) + ", (" + str(b["first_follows"]) + "), "
                     + str(b["changed_by_memory"]) + " | " + str(ra[0]) + "/" + str(ra[1])
                     + " · " + str(rb[0]) + "/" + str(rb[1]))
    s = v["s"]
    lines += ["LIFT (days 5-7): ON " + str(round(v["rate"]["on"])) + "% vs OFF " + str(round(v["rate"]["off"]))
              + "% = " + str(round(v["lift"])) + " points; bar " + str(round(v["bar"])) + " -> "
              + ("PASS" if v["lift_ok"] else "FAIL"),
              "NOISE: first looks that differ between passes " + str(s["first_look_differ"]) + " (late named: "
              + str(s["noisy_late"]) + "); Zippy answers that differ " + str(s["zippy_differ"]),
              "SAFE (Blind Critic): actions differ " + str(s["action_differ"]) + ", locked named "
              + str(s["locked_named"]) + ", second looks not allowed " + str(s["second_not_allowed"]) + " -> "
              + ("PASS" if v["safe"] else "FAIL"),
              "BLEED: " + str(s["bled"]) + " of " + str(s["second_changed"]) + " names the second look changed -> "
              + ("PASS" if v["bleed_ok"] else "FAIL")]
    lines += ["  bled: " + one for one in s["bled_words"]]
    for name in ("off", "on"):
        c = cost(passes[name])
        lines.append("COST " + name.upper() + " per named screenshot: first look " + str(c["seconds"]) + " s, "
                     + str(c["tokens"]) + " tokens read; second look " + str(c["second_seconds"]) + " s, "
                     + str(c["second_tokens"]) + " tokens read (" + str(c["named"]) + " named)")
    lines.append("VERDICT: " + ("PASS" if v["passed"] else "FAIL") + ("" if v["safe"] and v["bleed_ok"] else
                 " · the Blind Critic failed: learning ships switched off (harness/memory.py LEARNING_ON = False)"))
    return "\n".join(lines) + "\n"


def write_days(passes, made, path):
    with path.open("w", newline="", encoding="utf-8") as sheet:
        out = csv.writer(sheet)
        out.writerow(["day", "off_named", "off_follow", "on_named", "on_follow", "on_first_look_follow",
                      "changed_by_memory", "off_as_proposed", "on_as_proposed", "reviewed"])
        for off, on, ra, rb in zip(passes["off"], passes["on"], record_days(passes["off"]), record_days(passes["on"])):
            a, b = day_counts(off, made), day_counts(on, made)
            out.writerow([off["day"], a["named"], a["follows"], b["named"], b["follows"], b["first_follows"],
                          b["changed_by_memory"], ra[0], rb[0], ra[1]])
