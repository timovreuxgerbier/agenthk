# harness/review_items.py — Lane: Sphinx. S28 (stage 0.4): one trace line becomes one review item
# (docs/review_contract.md v0.2). Moved here from dev/make_review.py, so a run and the dev tool
# build items the same way. Nothing is written here.

import json
from datetime import date

from harness import ids, naming, schema


def pip_answer(row):
    try:
        answer = json.loads(row.get("raw_output") or "")
        return answer if isinstance(answer, dict) else {}
    except ValueError:
        return {}


def proposed(row):
    """What Shyft proposed for one trace line, from the trace alone: no file is opened.
    S40 (build B): harness/record_count.py reads Rick's proposals through this, so the review
    and the record can never disagree on what he proposed.
    S41 (C): when his second look gave a usable name, that is the name proposed (what she is shown)."""
    file = row["file"]
    gate = row.get("gate") or {}
    kind = gate.get("kind")
    answer = pip_answer(row)
    base = {"kind": "none", "action": None, "new_name": None, "reason": None,
            "why_saved": None, "confidence": None, "needs_ok": False, "copy_of": None}
    if kind not in schema.GATE_KINDS and kind != schema.GATE_CLEAR:
        base.update(state="locked", kind="gate_error", needs_ok=True)          # broken answer: locked
    elif kind != schema.GATE_CLEAR:
        base.update(state="locked", kind=kind, confidence=gate.get("confidence"), needs_ok=True)
    elif not row.get("pip_usage") and str(answer.get("reason", "")).startswith("Exact copy of"):
        original = answer["reason"][len("Exact copy of"):].strip().rstrip(".")
        base.update(state="copy", action="to_be_deleted", confidence=1.0, copy_of=original)
    else:
        action = answer.get("action")
        confidence = answer.get("confidence")
        second = naming.name_from(row.get("second_look"))                       # S41: his second look
        answer = dict(answer, new_name=second) if second else answer             # changes the name only
        unsure = (row.get("flagged") or row.get("check_problems")
                  or not isinstance(confidence, (int, float)) or confidence < schema.CONFIDENCE_FLOOR)
        if action not in ("keep_image", "keep_text", "to_be_deleted"):
            action, unsure = "keep_image", True                                  # odd answer: ask
        base.update(state="open", action=action, reason=answer.get("reason"),
                    why_saved=answer.get("why_saved_guess"), confidence=confidence,
                    needs_ok=bool(unsure),
                    new_name=naming.gated_rename(answer, file, gate) or None)    # D18: what code applies
    return base


def item(row, copy, folder):
    """The review item for one trace line. copy: this run's copy of the screenshot, inside folder.
    The id comes from the file's place INSIDE that folder and its bytes, so the same file has
    the same id in every run (contract 0.2), wherever the folder itself sits.
    S40: the folder may be Nook's door, and `copy` the original in it (D112)."""
    base = {"id": ids.stable_id(copy, folder), "file": row["file"],
            "file_date": date.fromtimestamp(copy.stat().st_mtime).isoformat()}
    base.update(proposed(row))
    return base
