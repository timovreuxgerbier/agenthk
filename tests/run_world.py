# tests/run_world.py — a whole run with stand-in buddies, for the S33 ending tests. Not a test itself.
# Built on tests/review_world.py: a temporary code folder, the made-up set marked as loaded, no home.
# Two screenshots. Zippy locks the one whose name holds `locked`; Rick answers with a pasta recipe.
# No model, no network. Nothing outside the temporary folder is read or written.

import io
import json
from contextlib import redirect_stdout
from unittest import mock

import run
from harness import pipeline, run_ending
from tests.review_world import PNG, World

DONE = "Done. Total "                                   # the app's "finished" today (app/jobs.py)
GONE = "Can't reach Ollama. Start it (ollama serve), then run this again."
PIP = json.dumps({"reason": "A pasta recipe.", "new_name": "pasta-recipe", "why_saved_guess": "To cook it later.",
                  "action": "keep_text", "confidence": 0.9})


class RunWorld(World):
    def go(self, limits=None, locked="(2)", zippy=None, pip=None, **how):
        """One run over two screenshots. Returns (the number run.propose hands back, the printed lines)."""
        for number in (1, 2):
            (self.shots / ("Screenshot (" + str(number) + ").png")).write_bytes(PNG + bytes([number]))

        def looks(model, instructions, image):
            kind = "bank_or_payment" if locked and locked in image.name else "none"
            return {"kind": kind, "confidence": 0.9}
        patches = [mock.patch.object(pipeline.gate, "ask", zippy or looks),
                   mock.patch.object(pipeline.router, "ask", pip or (lambda model, messages, shape=None: PIP)),
                   mock.patch.object(pipeline.context, "build_messages", lambda *a: []),
                   mock.patch.object(run.where_check, "report")]
        if limits:
            patches.append(mock.patch.object(run.caps, "RunCaps", lambda: limits))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        said = io.StringIO()
        with redirect_stdout(said):
            number = run.propose("rick", 10, zippy_model="zippy", **how)
        return number, said.getvalue().splitlines()

    def records(self):
        """Every line in the run record file, oldest first ([] when there is no file)."""
        path = run_ending.runs_file()
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def one_record(self):
        records = self.records()
        self.assertEqual(len(records), 1, records)
        return records[0]
