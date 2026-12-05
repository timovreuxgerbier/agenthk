# tests/learning_world.py — S41 (C, D114, D116): a made-up world where a person has already changed
# some of Rick's names through Nook's door. Not a test itself. Builds on tests/door_world.py:
# temporary folders only; never the real home, trace.jsonl, screenshots/ or demo/.

import json
from unittest import mock

from harness import app_calls, memory
from tests.door_world import DoorWorld
from tests.review_world import PIP

# Rick's FIRST look, one answer per screenshot (4 is locked by Zippy; 6 is an exact copy).
ANSWERS = {1: dict(PIP, action="keep_text", new_name="lemon-pasta-dinner", reason="A lemon pasta recipe."),
           2: dict(PIP, action="keep_image", new_name="bakery-colours", reason="A bakery colour palette."),
           3: dict(PIP, action="keep_text", new_name="salad-bowl", reason="A salad recipe."),
           5: dict(PIP, action="to_be_deleted", new_name="blurry-photo", reason="A blurry photo.")}
KINDS = ("open", "open", "open", "locked", "open", "copy")
# What she decided. 1 and 2: her own names (the two lessons). 3: Rick's name as it was.
# 4: locked, kept. 5: To Be Deleted, as Rick proposed. 6: the copy, To Be Deleted.
WANTS = [("keep_text", "recipe-lemon-pasta-dinner"), ("keep_image", "palette-bakery-colours"),
         ("keep_text", "salad-bowl"), ("keep_image", None), ("to_be_deleted", None),
         ("to_be_deleted", None)]
LESSONS = [("lemon-pasta-dinner", "recipe-lemon-pasta-dinner"), ("bakery-colours", "palette-bakery-colours")]


def decisions(review, wants=None):
    made = []
    for item, want in zip(review["items"], wants or WANTS):
        if want == "skip":
            made.append({"id": item["id"], "decision": "skip"})
        else:
            made.append({"id": item["id"], "decision": "approve", "action": want[0], "new_name": want[1]})
    return {"contract": "0.2", "run_id": review["run_id"], "decisions": made}


def lesson(rick, hers, action="keep_text", run_id="R"):
    """One remembered change, as harness/memory.py keeps it."""
    return {"action": action, "rick": rick, "hers": hers, "run_id": run_id}


class LearningWorld(DoorWorld):
    def setUp(self):
        super().setUp()
        on = mock.patch.object(memory, "LEARNING_ON", True)   # S41 verdict: shipped OFF; the mechanism is tested ON
        on.start()
        self.addCleanup(on.stop)
        self.review = self.door_review(run_id="DOOR-A", kinds=KINDS, answers=ANSWERS)

    def apply(self, wants=None):
        return app_calls.apply_decisions(decisions(self.review, wants))

    def second_look_in_trace(self, number, raw):
        """Pretend Rick's second look happened for one screenshot of DOOR-A (rewrites its trace line)."""
        lines = [json.loads(line) for line in self.trace.read_text(encoding="utf-8").splitlines() if line]
        for row in lines:
            if row["run_id"] == "DOOR-A" and row["file"] == "Screenshot (" + str(number) + ").png":
                row["second_look"] = raw
        self.trace.write_text("".join(json.dumps(row) + "\n" for row in lines), encoding="utf-8")
