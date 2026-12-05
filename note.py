# note.py — Lane: Sphinx. S30 (Dec 1): Bloop's note from ONE screenshot of the newest review.
#
#   python3 -u note.py ITEM_ID yes --bloop NAME    the person said it shows a password, card, bank, ID
#                                                  or sign-in screen: no note, no model call
#   python3 -u note.py ITEM_ID no --bloop NAME     Bloop copies its words into a note
#
# NAME: the name Zippy's measured build is under on this computer (Bloop reads on that model, D65),
# e.g. gemma4:e4b. Ana's app starts this like a run and can stop it; when it ends, for any reason,
# the app asks note_calls.note_result(ITEM_ID). These printed lines are for a person at a terminal:
# no path, no copied text (the note is in the Nook). Contract: docs/note_contract.md.
import sys

from harness import note_calls, note_make, pipeline

USE = "Use: python3 -u note.py ITEM_ID yes|no --bloop MODEL_NAME"


def main(args):
    if len(args) != 4 or args[2] != "--bloop":
        return USE
    item_id, answer, model = args[0], args[1], args[3]
    try:
        note_calls.item_for_note(item_id)          # refuse before saying anything is happening
        print("Note for " + item_id + ": " + ("Bloop leaves it alone." if answer == "yes" else "Bloop is reading..."),
              flush=True)
        result = note_make.make(item_id, answer, model)
    except note_calls.Refused as problem:
        return "No note: " + str(problem)
    except pipeline.Stopped as problem:
        return "No note. " + str(problem)
    if result["state"] == "made":
        print("Note made. " + result["where"])
        for line in result["lines"]:
            print("  " + line)
    else:
        print("No note. " + result["why"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
