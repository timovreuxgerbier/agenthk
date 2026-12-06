# tests/review_world.py — a made-up world for the stage 0.4 tests (S28). Not a test itself.
# A temporary code folder with a screenshots folder, the made-up set marked as loaded, a
# trace, and no home. Never touches the real home, trace.jsonl, screenshots/ or demo/.

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from harness import records, review_write, schema

PNG = b"\x89PNG\r\n\x1a\n"
START = ["Screenshot (1).png", "Screenshot (2).png", "Screenshot (3).png", "Screenshot (4).png"]
WANTS = ["rent-receipt", "flight-booking", "team-notes", None]      # the fourth is locked: kept
PIP = {"reason": "A pasta recipe.", "new_name": "pasta-recipe", "why_saved_guess": "To cook it later.",
       "action": "keep_text", "confidence": 0.9}


class World(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.code = Path(self.tmp.name) / "code"
        self.shots = self.code / "screenshots"
        self.shots.mkdir(parents=True)
        (self.code / "golden").mkdir()
        self.load("synthetic")
        self.trace = self.code / "trace.jsonl"
        for patch in (mock.patch.dict(os.environ, {"SHYFT_HOME_NOTE": str(self.code / "no" / "home.json")}),
                      mock.patch.object(schema, "ROOT", self.code),
                      mock.patch.object(schema, "SCREENSHOTS", self.shots),
                      mock.patch.object(schema, "TRACE", self.trace),
                      mock.patch.object(records, "OLD_REVIEW", self.code / "demo" / "review.json"),
                      mock.patch.object(review_write, "WAIT", 0),
                      mock.patch("sys.stdout", new_callable=io.StringIO)):   # S40: lines Shyft prints stay
                                                                             # out of her test output
            patch.start()
            self.addCleanup(patch.stop)

    def load(self, name):
        (self.code / "golden" / "active_set.txt").write_text(name, encoding="utf-8")

    def ran(self, run_id, kinds):
        """Pretend a run happened. kinds: one word per screenshot: open, locked or copy."""
        for number, kind in enumerate(kinds, start=1):
            file = "Screenshot (" + str(number) + ").png"
            if not (self.shots / file).exists():
                (self.shots / file).write_bytes(PNG + b"picture-" + str(number).encode())
            answer = dict(PIP, new_name="pasta-recipe-" + str(number))
            row = {"run_id": run_id, "file": file, "model": "rick", "zippy_model": "zippy",
                   "time": "2026-11-30T09:00:00", "gate": {"kind": "none", "confidence": 0.9},
                   "raw_output": json.dumps(answer), "pip_usage": {"tokens": 1},
                   "check_problems": [], "flagged": False}
            if kind == "locked":
                row.update(gate={"kind": "bank_or_payment", "confidence": 0.9}, pip_usage=None,
                           raw_output=json.dumps({"action": "sensitive", "confidence": 0.9}))
            elif kind == "copy":
                row.update(pip_usage=None, raw_output=json.dumps(
                    dict(PIP, reason="Exact copy of Screenshot (1).png.", action="to_be_deleted")))
            with self.trace.open("a", encoding="utf-8") as log:
                log.write(json.dumps(row) + "\n")

    def review(self, run_id="RUN-A", kinds=("open", "open", "open", "locked")):
        self.ran(run_id, kinds)
        return review_write.write(run_id)

    def names(self, run_id="RUN-A"):
        return sorted(p.name for p in review_write.copies(run_id).iterdir() if p.is_file())


def decide(review, wants):
    """A decisions file. wants: per item, a new name, None (keep as it is) or "bin"."""
    made = []
    for item, want in zip(review["items"], wants):
        action = "to_be_deleted" if want == "bin" else "keep_image"
        made.append({"id": item["id"], "decision": "approve", "action": action,
                     "new_name": None if want == "bin" else want})
    return {"contract": "0.2", "run_id": review["run_id"], "decisions": made}


def held(name):
    """os.rename, but one file is "open in another app"."""
    real = os.rename

    def rename(old, new):
        if Path(old).name == name:
            raise PermissionError(13, "The process cannot access the file")
        return real(old, new)
    return mock.patch.object(os, "rename", rename)
