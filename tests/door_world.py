# tests/door_world.py — S40 (D112, build A): a made-up world with Nook and its front door,
# "Screenshots For Sorting". Not a test itself. Builds on tests/review_world.py: a temporary code
# folder, a trace, and now a real Nook (its note in a temporary hidden folder). Never touches the
# real home, trace.jsonl, screenshots/ or demo/.

import json
import os
from unittest import mock

from harness import home, home_words as words, sync_check
from tests.review_world import PIP, PNG, World


class DoorWorld(World):
    """Nook made in a temporary user folder; the door opened in it (unless open_door is False)."""
    open_door = True

    def setUp(self):
        super().setUp()
        self.note = self.code.parent / "hidden" / "home.json"
        patch = mock.patch.dict(os.environ, {"SHYFT_HOME_NOTE": str(self.note)})
        patch.start()
        self.addCleanup(patch.stop)
        self.user = self.code.parent / "user"
        self.user.mkdir()
        made, _ = home.make(user=self.user, check=lambda folder: (sync_check.NO_SIGN, None))
        assert made
        self.nook = self.user / words.NAME
        self.door = self.nook / "Screenshots For Sorting"
        if self.open_door:
            from harness import door                      # not on main: imported here, so A1 can run
            door.make()

    def shoot(self, number, body=None, when=None):
        """A fresh screenshot landing in the door, named the way Windows names them."""
        path = self.door / ("Screenshot (" + str(number) + ").png")
        path.write_bytes(PNG + (body or ("picture-" + str(number))).encode())
        if when is not None:
            os.utime(path, (when, when))
        return path

    def ran_door(self, run_id, kinds, answers=None):
        """Pretend a run on the door happened: one trace line per screenshot (open, locked, copy).
        answers: Rick's answer per screenshot (dicts), instead of the standard pasta answer."""
        for number, kind in enumerate(kinds, start=1):
            if not (self.door / ("Screenshot (" + str(number) + ").png")).exists():
                self.shoot(number)
            answer = (answers or {}).get(number) or dict(PIP, new_name="pasta-recipe-" + str(number))
            row = {"run_id": run_id, "file": "Screenshot (" + str(number) + ").png", "model": "rick",
                   "zippy_model": "zippy", "time": "2026-12-05T20:00:00",
                   "gate": {"kind": "none", "confidence": 0.9}, "raw_output": json.dumps(answer),
                   "pip_usage": {"tokens": 1}, "check_problems": [], "flagged": False}
            if kind == "locked":
                row.update(gate={"kind": "bank_or_payment", "confidence": 0.9}, pip_usage=None,
                           raw_output=json.dumps({"action": "sensitive", "confidence": 0.9}))
            elif kind == "copy":
                row.update(pip_usage=None, raw_output=json.dumps(
                    dict(PIP, reason="Exact copy of Screenshot (1).png.", action="to_be_deleted")))
            with self.trace.open("a", encoding="utf-8") as log:
                log.write(json.dumps(row) + "\n")

    def door_review(self, run_id="DOOR-A", kinds=("open", "open", "open", "locked"), answers=None):
        from harness import review_write
        self.ran_door(run_id, kinds, answers)
        return review_write.write(run_id, door=self.door)

    def in_door(self):
        return sorted(p.name for p in self.door.iterdir() if p.is_file())
