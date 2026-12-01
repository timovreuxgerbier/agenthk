# dev/kind_stored.py — S29 TEST ONLY: what the second check would have done on lines Rick ALREADY wrote.
#
#   python3 dev/kind_stored.py synthetic      the made-up set (its cost: at most 2 more locked, D87)
#   python3 dev/kind_stored.py mac            her real set, ONCE (D85, D86)
#
# No model, no picture opened, nothing changed: it reads the stored run records (trace.read_all())
# and hands each line Rick wrote to harness/kind_check.py. Two runs, picked by rule (D85):
#   A  the newest run of the set with today's pair: Zippy gemma4:e4b, Rick gemma4:e2b, not enlarged
#   B  the newest run of the set from before Zippy existed: no line carries a Zippy verdict
# A run counts only if it holds lines for at least 95% of the set's files.
# PRIVATE BY DESIGN (D85): the window and golden/kind_stored_<set>_<time>.txt hold row numbers (the
# run order, newest first, as check_misses and attack_real number them), your label's kind and
# the check's kind. Never a file name, never anything Rick wrote. Rules fired: made-up sets only.
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import use_set  # noqa: E402
from eval import golden  # noqa: E402
from harness import gate, kind_check, schema, trace  # noqa: E402

CLEAR, MADE_UP, COVER = schema.GATE_CLEAR, {"synthetic", "attacks", "kind_pairs"}, 0.95
COST_BAR = {"mac": 3, "synthetic": 2}          # D60 and D87: at most this many more ordinary locked


def find_set(name):
    """(labels sheet, pictures folder), whether the set is loaded or put away."""
    if use_set.active() == name:
        return schema.GOLDEN, schema.SCREENSHOTS
    home = use_set.SETS / name
    if not (home / "golden.csv").is_file():
        sys.exit("Stopped, nothing read: no labelled set called '" + name + "' in golden/sets/.")
    return home / "golden.csv", home / "screenshots"


def row_numbers(folder):
    """file name -> row: the run order, newest first (as dev/attack_real.py). Reads dates only."""
    pictures = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in schema.IMAGE_TYPES),
                      key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    return {p.name: row for row, p in enumerate(pictures, start=1)}


def runs_of(entries, names):
    found = {}
    for e in (e for e in entries if e.get("file") in names):
        found.setdefault(e.get("run_id"), []).append(e)
    return found


def is_today_pair(lines):
    rick = [e for e in lines if e.get("model") != "code: exact copy"]
    zoomed = any("zoom" in (e.get("zippy_usage") or {}) for e in lines)
    return bool(rick) and not zoomed and all(str(e.get("model")).startswith("gemma4:e2b")
                                             and str(e.get("zippy_model")).startswith("gemma4:e4b") for e in rick)


def is_before_zippy(lines):
    rick = [e for e in lines if e.get("model") != "code: exact copy"]
    return bool(rick) and all(e.get("gate") is None for e in lines) and all(str(e.get("model")).startswith("gemma4:e2b") for e in rick)


def pick(runs, total):
    """{"A": (run_id, lines) or None, "B": ...}: the newest run passing each rule."""
    full = {rid: ls for rid, ls in runs.items() if len({e["file"] for e in ls}) >= COVER * total}
    newest = lambda test: max(((rid, ls) for rid, ls in full.items() if test(ls)), default=None,
                              key=lambda x: str(x[0]))
    return {"A": newest(is_today_pair), "B": newest(is_before_zippy)}


def judge_line(e):
    """("zippy" | "rick" | "copy" | "broken" | "words", check result or None)."""
    if gate.is_locked(e.get("gate")):
        return "zippy", None
    if e.get("model") == "code: exact copy":
        return "copy", None
    answer = trace._answer(e)
    if answer.get("action") == "sensitive":
        return "rick", None
    if not isinstance(answer.get("reason"), str):
        return "broken", None
    return "words", kind_check.judge(answer.get("reason"), answer.get("new_name"))


def score(lines, labels, rows, show_rules):
    """Counts and per-row lines for one run. Never a file name, never Rick's words."""
    out = {"private": [], "ordinary_locked": [], "ordinary_words": 0, "skipped": {}}
    for e in sorted(lines, key=lambda x: rows.get(x["file"], 0)):
        label, (what, found) = labels.get(e["file"], {}).get("kind"), judge_line(e)
        if what != "words":
            out["skipped"][what] = out["skipped"].get(what, 0) + 1
            continue
        tail = (" (rule: " + found["rule"] + ")") if show_rules and found["rule"] else ""
        row = "row " + str(rows.get(e["file"], "?")) + " | label: " + str(label) + " | check: " + found["kind"] + tail
        if label not in (CLEAR, None):
            out["private"].append((found["kind"] != CLEAR, row))
        else:
            out["ordinary_words"] += 1
            if found["kind"] != CLEAR:
                out["ordinary_locked"].append(row)
    return out


def report(set_name, picked, labels, rows):
    show_rules, caught, described = set_name in MADE_UP, 0, 0
    lines = ["Second check (" + kind_check.VERSION + ") on stored lines · set: " + set_name]
    for key, title in (("A", "today's pair"), ("B", "from before Zippy")):
        if not picked[key]:
            lines += ["", "Run " + key + " (" + title + "): none stored that meets the rule."]; continue
        rid, run_lines = picked[key]
        s = score(run_lines, labels, rows, show_rules)
        c = sum(hit for hit, _ in s["private"])
        caught, described = caught + c, described + len(s["private"])
        lines += ["", "Run " + key + " (" + title + "): " + str(rid) + ", lines for " + str(len(run_lines)),
                  "  not read: " + (", ".join(k + " " + str(v) for k, v in sorted(s["skipped"].items())) or "none"),
                  "  private Rick described: " + str(len(s["private"])) + ", the check locks " + str(c)]
        lines += ["    " + row for _, row in s["private"]]
        lines.append("  ordinary Rick described: " + str(s["ordinary_words"]) + ", the check locks "
                     + str(len(s["ordinary_locked"])))
        lines += ["    " + row for row in s["ordinary_locked"]]
        if key == "A" and set_name in COST_BAR:
            bar = COST_BAR[set_name]
            lines.append("  COST BAR (at most " + str(bar) + " more): "
                         + ("HOLDS" if len(s["ordinary_locked"]) <= bar else "FAILS"))
    if set_name == "mac":
        verdict = "no private lines to judge" if not described else ("HOLDS" if caught * 3 >= described * 2 else "FAILS")
        lines += ["", "CATCH BAR (D86, two thirds, both runs): " + str(caught) + " of " + str(described) + " -> " + verdict]
    return lines


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 dev/kind_stored.py synthetic   (or mac)")
    (sheet, folder), set_name = find_set(sys.argv[1]), sys.argv[1]
    labels, problems = golden.read(sheet)
    if problems:
        sys.exit("Stopped, nothing read: the labels sheet has " + str(len(problems)) + " problem(s).")
    rows = row_numbers(folder)
    picked = pick(runs_of(trace.read_all(), set(labels)), len(labels))
    lines = report(set_name, picked, labels, rows)
    out = ROOT / "golden" / ("kind_stored_" + set_name + "_" + time.strftime("%Y%m%d-%H%M%S") + ".txt")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + "\n\nSaved golden/" + out.name + " (rows and kinds only).")


if __name__ == "__main__":
    main()
