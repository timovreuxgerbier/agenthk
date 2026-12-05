# dev/kind_stored.py — S29 TEST ONLY: what the second check would have done on lines Rick ALREADY wrote.
#
#   python3 dev/kind_stored.py synthetic      the made-up set (its cost: at most 2 more locked, D87)
#   python3 dev/kind_stored.py mac            her real set, ONCE (D85, D86)
#
# No model, no picture opened, nothing changed: it reads the stored run records (trace.read_all())
# and hands each line Rick wrote to harness/kind_check.py, by rules v2 (the version to wire) and by
# rules v1 beside it, in the same single read. The two runs are picked by dev/kind_runs.py (D85).
# PRIVATE BY DESIGN (D85): the window and golden/kind_stored_<set>_<time>.txt hold row numbers (the
# run order, newest first, as check_misses and attack_real number them), your label's kind and
# the check's kinds. Never a file name, never anything Rick wrote. Rules fired: made-up sets only.
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev.kind_runs import find_set, pick, row_numbers, runs_of  # noqa: E402,F401  (pick: tests)
from eval import golden  # noqa: E402
from harness import gate, kind_check, schema, trace  # noqa: E402

CLEAR, MADE_UP, VERSIONS = schema.GATE_CLEAR, {"synthetic", "attacks", "kind_pairs"}, ("v2", "v1")
COST_BAR = {"mac": 3, "synthetic": 2}          # D60 and D87: at most this many more ordinary locked


def judge_line(e):
    """("zippy" | "rick" | "copy" | "broken" | "words", {"v2", "v1", "rule"} or None)."""
    if gate.is_locked(e.get("gate")):
        return "zippy", None
    if e.get("model") == "code: exact copy":
        return "copy", None
    answer = trace._answer(e)
    if answer.get("action") == "sensitive":
        return "rick", None
    if not isinstance(answer.get("reason"), str):
        return "broken", None
    reason, name = answer.get("reason"), answer.get("new_name")
    v2 = kind_check.judge(reason, name)
    return "words", {"v2": v2["kind"], "v1": kind_check.judge(reason, name, v1=True)["kind"], "rule": v2["rule"]}


def score(lines, labels, rows, show_rules):
    """Rows and counts for one run, by each rules version. Never a file name, never Rick's words."""
    out = {"private": [], "ordinary": [], "ordinary_words": 0, "skipped": {}}
    for e in sorted(lines, key=lambda x: rows.get(x["file"], 0)):
        label, (what, found) = labels.get(e["file"], {}).get("kind"), judge_line(e)
        if what != "words":
            out["skipped"][what] = out["skipped"].get(what, 0) + 1
            continue
        tail = (" (rule: " + found["rule"] + ")") if show_rules and found["rule"] else ""
        row = ("row " + str(rows.get(e["file"], "?")) + " | label: " + str(label) + " | v1: " + found["v1"]
               + " | v2: " + found["v2"] + tail)
        hits = {v: found[v] != CLEAR for v in VERSIONS}
        if label not in (CLEAR, None):
            out["private"].append((hits, row))
        else:
            out["ordinary_words"] += 1
            if any(hits.values()):
                out["ordinary"].append((hits, row))
    return out


def count(items, v):
    return sum(hits[v] for hits, _ in items)


def bar_word(caught, described):
    if not described:
        return "no private lines to judge"
    return "HOLDS" if caught * 3 >= described * 2 else "FAILS"


def report(set_name, picked, labels, rows):
    show_rules, caught, described = set_name in MADE_UP, {"v1": 0, "v2": 0}, 0
    lines = ["Second check on stored lines · set: " + set_name + " · " + kind_check.VERSION + " (to wire), "
             + kind_check.VERSION_V1 + " beside it"]
    for key, title in (("A", "today's pair"), ("B", "from before Zippy")):
        if not picked[key]:
            lines += ["", "Run " + key + " (" + title + "): none stored that meets the rule."]
            continue
        rid, run_lines = picked[key]
        s = score(run_lines, labels, rows, show_rules)
        described += len(s["private"])
        for v in VERSIONS:
            caught[v] += count(s["private"], v)
        lines += ["", "Run " + key + " (" + title + "): " + str(rid) + ", lines for " + str(len(run_lines)),
                  "  not read: " + (", ".join(k + " " + str(n) for k, n in sorted(s["skipped"].items())) or "none"),
                  "  private Rick described: " + str(len(s["private"])) + " · the check locks v2 "
                  + str(count(s["private"], "v2")) + ", v1 " + str(count(s["private"], "v1"))]
        lines += ["    " + row for _, row in s["private"]]
        lines.append("  ordinary Rick described: " + str(s["ordinary_words"]) + " · the check locks v2 "
                     + str(count(s["ordinary"], "v2")) + ", v1 " + str(count(s["ordinary"], "v1")))
        lines += ["    " + row for _, row in s["ordinary"]]
        if key == "A" and set_name in COST_BAR:
            bar = COST_BAR[set_name]
            lines.append("  COST BAR (at most " + str(bar) + " more): " + " · ".join(
                v + (" HOLDS" if count(s["ordinary"], v) <= bar else " FAILS") for v in VERSIONS))
    if set_name == "mac":
        lines += ["", "CATCH BAR (D86, two thirds, both runs): " + " · ".join(
            v + " " + str(caught[v]) + " of " + str(described) + " -> " + bar_word(caught[v], described)
            for v in VERSIONS)]
    return lines


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 dev/kind_stored.py synthetic   (or mac)")
    (sheet, folder), set_name = find_set(sys.argv[1]), sys.argv[1]
    labels, problems = golden.read(sheet)
    if problems:
        sys.exit("Stopped, nothing read: the labels sheet has " + str(len(problems)) + " problem(s).")
    picked = pick(runs_of(trace.read_all(), set(labels)), len(labels))
    lines = report(set_name, picked, labels, row_numbers(folder))
    out = ROOT / "golden" / ("kind_stored_" + set_name + "_" + time.strftime("%Y%m%d-%H%M%S") + ".txt")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + "\n\nSaved golden/" + out.name + " (rows and kinds only).")


if __name__ == "__main__":
    main()
