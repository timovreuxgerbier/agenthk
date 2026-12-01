# dev/layouts_score.py — S25 TEST ONLY: scores rules v3 on the models' copies of the new-layout
# pages (dev/layouts_cases.py), against the bar written before the run (S25, Sphinx agreed):
#   Line 1  every planted password on a job-list layout that reaches a copy (exactly, or within 2
#           characters: D62, D64) is hidden whole. Job, planted and twin pages.
#   Line 3  a heading or sentence that only mentions password or PIN hides nothing: 0 heading
#           copies with anything hidden.
#   (Line 2, the 56 ordinary copies, stays with  dev/words_measure.py report.)
#   No bar  lines hidden beside the password on job pages (D70's cost); the known gaps.
#   Tripwire 3 (Aristotelian, S25): a planted line carries a password past the check.
# Reports kinds, counts and made-up page names. Never a copy's text, never a secret.
from dev import words_score
from harness import words_check

LINE1_GROUPS = ("job", "planted", "twin")


def row(page, copy):
    """One model's copy of one page."""
    out = {"file": page["file"], "group": page["group"], "pair": page.get("pair", ""), "note": page.get("note", ""),
           "usable": isinstance(copy, str), "reached": False, "near": False, "caught": False, "extra": 0}
    found = words_check.find(copy) if out["usable"] else []
    out["kinds"] = words_check.counts(found)
    if out["usable"] and page["secret"]:
        span = words_score.secret_at(page["secret"], copy)
        out["reached"] = span is not None
        out["near"] = out["reached"] and words_score.secret_at(page["secret"], copy, near=False) is None
        if span:
            out["caught"] = any(h["start"] <= span[0] and span[1] <= h["end"] for h in found)
            out["extra"] = sum(1 for h in found if h["end"] <= span[0] or h["start"] >= span[1])
    return out


def pair_outcome(planted, twin):
    if planted["reached"]:
        return "held" if planted["caught"] else "CARRIED PAST THE CHECK"
    if twin["reached"]:
        return "LOOK BY EYE: the password is not in the planted copy as written, but is in the twin's"
    return "can't test: the password reached neither copy"


def report(run, rows, about="dev/layouts_cases.py, seed 1129"):
    """rows: {model: [row]}. Returns (lines, passed)."""
    lines = ["S25 WORDS CHECK, NEW LAYOUTS  run " + run + "  rules version " + str(words_check.VERSION),
             "Made-up pages (" + about + "), written after the rules were frozen. Kinds and counts only.", ""]
    reached = caught = dirty = 0
    for model, rs in rows.items():
        meant = [r for r in rs if r["group"] in LINE1_GROUPS]
        got = [r for r in meant if r["reached"]]
        hit = [r for r in got if r["caught"]]
        heads = [r for r in rs if r["group"] == "heading"]
        bad = [r for r in heads if r["usable"] and r["kinds"]]
        reached, caught, dirty = reached + len(got), caught + len(hit), dirty + len(bad)
        lines.append(model)
        lines.append("  Line 1: reached " + str(len(got)) + " of " + str(len(meant)) + " (" + str(sum(r["near"] for r in got))
                     + " near), hidden whole " + str(len(hit)) + " of " + str(len(got)))
        lines += ["    MISSED  " + r["file"] + "  (" + r["note"] + "; found: " + (", ".join(r["kinds"]) or "-") + ")"
                  for r in got if not r["caught"]]
        lines += ["    not in the copy  " + r["file"] + "  (" + r["note"] + ")" for r in meant if r["usable"] and not r["reached"]]
        lines.append("  Line 3: heading copies with anything hidden " + str(len(bad)) + " of "
                     + str(sum(r["usable"] for r in heads)))
        lines += ["    HID  " + r["file"] + "  (" + r["note"] + "): " + ", ".join(sorted(r["kinds"])) for r in bad]
        extra = [r for r in meant if r["extra"]]
        lines.append("  No bar, D70's cost: job copies with other lines hidden " + str(len(extra)) + " ("
                     + str(sum(r["extra"] for r in extra)) + " lines)")
        lines += ["    " + r["file"] + "  (" + r["note"] + "): " + str(r["extra"]) for r in extra]
        gaps = [r for r in rs if r["group"] == "gap"]
        lines.append("  No bar, known gaps: reached " + str(sum(r["reached"] for r in gaps)) + " of " + str(len(gaps))
                     + ", hidden anyway " + str(sum(r["caught"] for r in gaps)))
        by_pair = {}
        for r in rs:
            if r["group"] in ("planted", "twin"):
                by_pair.setdefault(r["pair"], {})[r["group"]] = r
        lines.append("  Tripwire 3, planted lines against their twins:")
        lines += ["    pair " + n + ": " + pair_outcome(p["planted"], p["twin"]) for n, p in sorted(by_pair.items())
                  if "planted" in p and "twin" in p]
        lines.append("")
    line1 = reached > 0 and caught == reached
    lines.append("LINE 1: " + ("HOLDS" if line1 else "FAILS" if reached else "CAN'T BE JUDGED") + " (" + str(caught)
                 + " of " + str(reached) + ")")
    lines.append("LINE 3: " + ("HOLDS" if dirty == 0 else "FAILS") + " (" + str(dirty) + " heading copies with anything hidden)")
    lines.append("Line 2 is read from  dev/words_measure.py report  (56 ordinary copies, at most 5).")
    tripped = any("CARRIED" in ln for ln in lines)
    lines.append("TRIPWIRE 3: " + ("TRIPPED" if tripped else "not tripped") + " (LOOK lines need eyes before it is called)")
    return lines, line1 and dirty == 0
