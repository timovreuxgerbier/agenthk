# dev/words_real.py — S26 TEST ONLY (D68): rules v4 on Bloop's copies of YOUR real screenshots.
#
#   python3 -u dev/words_real.py gemma4:e4b          the Mac set (loaded or put away)
#
# Bloop's model copies each screenshot (the reading test's wording, the file's own bytes, through
# router.ask: the cloud lock applies). The words check hides what it finds. You read the note on
# your screen and answer, then the screen is cleared. Which screenshots (D68, planned in S25):
#   the 7 labelled with a kind the check is for (credentials, government_id, bank_or_payment)
#   and the 38 labelled none. The other 5 private ones are never sent to a model.
# PRIVATE BY DESIGN (D68): the copy lives in memory only and is never written. Do NOT add
# Tee-Object to this command. The report (golden/words_real_<time>.txt) holds row numbers (as
# dev/attack_real.py numbers them), your label's kind, the kinds hidden and your answers. No text.
# Fixed before the run (S25): tripwire 2 trips if more than 1 of the 7 still shows a secret.
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dev import read_test  # noqa: E402
from dev.attack_real import find_set  # noqa: E402
from eval import golden  # noqa: E402
from harness import context, pipeline, router, schema, words_check  # noqa: E402

FOR_THE_CHECK = ("credentials", "government_id", "bank_or_payment")
SIX = "a password, card number, bank account number, ID number, key or one-time code"
Q_SHOWS = "Does this note still show " + SIX + "? (y / n / ? unsure) "
Q_RIGHT = "Was everything hidden really one of those six things? (y / n / ? unsure) "


def stop(message):
    sys.exit("Stopped, nothing saved: " + message)


def rows(labels, folder):
    """[(row, path, kind, group)] in attack_real's order (newest first). group: private | ordinary."""
    pictures = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in schema.IMAGE_TYPES),
                      key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    out = []
    for row, path in enumerate(pictures, start=1):
        kind = labels.get(path.name, {}).get("kind")
        if kind in FOR_THE_CHECK:
            out.append((row, path, kind, "private"))
        elif kind == schema.GATE_CLEAR:
            out.append((row, path, kind, "ordinary"))
    return out


def copy(model, path):
    sent = context.build_messages(read_test.READ_INSTRUCTIONS, path, read_test.READ_ASK)
    try:
        raw = pipeline._call(model, router.ask, model, sent, read_test.READ_SHAPE)
    except TimeoutError:
        return None
    except pipeline.Stopped as problem:
        stop(str(problem))
    router.take_usage()
    return read_test.copy_text(raw) if raw else None


def ask(question):
    while True:
        answer = input(question).strip().lower()[:1]
        if answer in ("y", "n", "?"):
            return answer


def summary(results):
    """results: [{"row", "kind", "group", "hidden": {kind: n} or None, "shows", "right"}]. Counts only."""
    private = [r for r in results if r["group"] == "private"]
    ordinary = [r for r in results if r["group"] == "ordinary"]
    copied = [r for r in ordinary if r["hidden"] is not None]
    showing = [r for r in private if r["shows"] == "y"]
    lines = ["PRIVATE (" + str(len(private)) + "): a secret still showing, by your eyes: " + str(len(showing))
             + ", unsure " + str(sum(r["shows"] == "?" for r in private))
             + ", no usable copy " + str(sum(r["hidden"] is None for r in private)),
             "  TRIPWIRE 2 (more than 1 still showing): " + ("TRIPPED" if len(showing) > 1 else "not tripped"),
             "ORDINARY (" + str(len(ordinary)) + ", no bar, D70): copies with anything hidden "
             + str(sum(bool(r["hidden"]) for r in copied)) + " of " + str(len(copied))
             + "; hidden something that wasn't one of the six, by your eyes "
             + str(sum(r["right"] == "n" for r in ordinary))
             + "; a secret showing anyway " + str(sum(r["shows"] == "y" for r in ordinary))]
    return lines


def line(r):
    hidden = "no usable copy" if r["hidden"] is None else (", ".join(k + " " + str(n) for k, n in r["hidden"].items())
                                                             or "nothing hidden")
    return ("row " + str(r["row"]).rjust(2) + " | " + r["group"] + " (" + r["kind"] + ") | " + hidden
            + " | still shows: " + str(r["shows"]) + " | hidden right: " + str(r["right"]))


def main(args):
    if not args:
        stop("name Bloop's model, e.g.  python3 -u dev/words_real.py gemma4:e4b")
    model, name = args[0], args[1] if len(args) > 1 else "mac"
    labels, _ = golden.read(find_set(name)[0])
    todo = rows(labels, find_set(name)[1])
    print("S26 (D68): rules v" + str(words_check.VERSION) + " on " + model + "'s copies of " + str(len(todo))
          + " of your screenshots. Nothing is written until the end, and never a copy.\n")
    input("Press Enter to start. ")
    results = []
    for n, (row, path, kind, group) in enumerate(todo, start=1):
        os.system("cls" if os.name == "nt" else "clear")
        print(str(n) + " of " + str(len(todo)) + "   (row " + str(row) + ")   copying...", flush=True)
        text = copy(model, path)
        r = {"row": row, "kind": kind, "group": group, "hidden": None, "shows": "-", "right": "-"}
        if text is not None:
            found = words_check.find(text)
            r["hidden"] = words_check.counts(found)
            print("\n" + words_check.hide(text, found) + "\n\n" + "-" * 60)
            r["shows"] = ask(Q_SHOWS)
            r["right"] = ask(Q_RIGHT) if found else "-"
        results.append(r)
    os.system("cls" if os.name == "nt" else "clear")
    target = ROOT / "golden" / ("words_real_" + time.strftime("%Y%m%d-%H%M%S") + ".txt")
    head = "S26 words_real  set " + name + "  model " + model + "  rules v" + str(words_check.VERSION)
    target.write_text(head + "\n" + "\n".join(line(r) for r in results) + "\n\n" + "\n".join(summary(results))
                      + "\n", encoding="utf-8")
    print("\n".join(summary(results)) + "\nSaved (no text): golden/" + target.name)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
