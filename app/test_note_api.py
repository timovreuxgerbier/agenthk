# app/test_note_api.py — Lane: Ana. Bloop's note and the Nook, through the server (app/note_api.py).
# Run:  python3 -m unittest app.test_note_api
# Stand-ins for Sphinx's harness/note_calls.py and harness/nook_calls.py (the shapes of
# docs/note_contract.md) and for note.py, so this runs on any branch. The real ones are checked in a
# merged run-through (see the PR).

import json
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from app import checks, jobs, note_api, review_api, shyft_app
from app.test_jobs import Ollama, wait_until_idle
from app.test_shyft_app import ZIPPY_ID, RICK_ID, model


class Refused(Exception):
    pass


def stand_ins():
    note = types.ModuleType("harness.note_calls")
    note.Refused = Refused
    note.refuse = None

    def note_question(item_id):
        if note.refuse:
            raise Refused(note.refuse)
        return {"question": "Does this show a password?", "yes": "Yes, it does", "no": "No, it doesn't",
                "tell": "Bloop will try to copy the text."}
    note.note_question = note_question
    note.note_result = lambda item_id: {"state": "made", "why": "", "text": "<b>Lisbon</b> [hidden: password]",
                                        "hidden": [{"what": "a password", "count": 1}], "lines": ["One line."],
                                        "where": "In your Nook, in the Notes folder."}
    nook = types.ModuleType("harness.nook_calls")
    nook.made = []
    nook.nook_state = lambda: {"state": "offer", "words": "Nook is Shyft's home.", "question": "Make it?",
                               "yes": "Make Nook", "no": "Not now"}

    def make_nook():
        nook.made.append(True)
        return {"made": True, "lines": ["Made Nook in your user folder."]}
    nook.make_nook = make_nook
    return note, nook


# What note.py gets, written where the test can read it; it waits PAUSE seconds (for Stop).
NOTE_STAND_IN = 'import sys, time, pathlib\npathlib.Path(OUT).write_text(" ".join(sys.argv[1:]))\ntime.sleep(PAUSE)\n'


class Base(unittest.TestCase):
    tags = [model("gemma4:e4b", ZIPPY_ID), model("gemma4:e2b", RICK_ID)]
    cloud = True

    def setUp(self):
        import harness
        self.note, self.nook = stand_ins()
        self.saved = {n: sys.modules.get("harness." + n) for n in ("note_calls", "nook_calls")}
        sys.modules["harness.note_calls"], sys.modules["harness.nook_calls"] = self.note, self.nook
        harness.note_calls, harness.nook_calls = self.note, self.nook
        self.real_lock = review_api.lock
        review_api.lock = lambda: review_api._NoLock()   # tests that press Quit never hold the real lock
        self.ollama = Ollama(list(self.tags), self.cloud)
        self.old_ollama, self.old_note = checks.OLLAMA, note_api.NOTE
        checks.OLLAMA = self.ollama.url
        self.folder = tempfile.TemporaryDirectory()
        self.out = Path(self.folder.name) / "asked.txt"
        self.stand_in(0)
        jobs._last_review["run_id"] = "r1"
        self.server, _, self.key = shyft_app.serve(open_browser=False)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = "http://127.0.0.1:" + str(self.server.server_address[1])

    def tearDown(self):
        import harness
        jobs.stop(); wait_until_idle()
        self.server.shutdown(); self.server.server_close()
        self.ollama.stop(); self.folder.cleanup()
        checks.OLLAMA, note_api.NOTE = self.old_ollama, self.old_note
        review_api.lock = self.real_lock
        review_api._held_for_good.clear()
        jobs._last_review["run_id"] = None
        for n, mod in self.saved.items():
            if mod is None:
                sys.modules.pop("harness." + n, None)
                if hasattr(harness, n):
                    delattr(harness, n)
            else:
                sys.modules["harness." + n] = mod
                setattr(harness, n, mod)

    def stand_in(self, pause):
        script = Path(self.folder.name) / ("note_%s.py" % str(pause).replace(".", ""))
        script.write_text("OUT, PAUSE = %r, %r\n" % (str(self.out), pause) + NOTE_STAND_IN, encoding="utf-8")
        note_api.NOTE = str(script)

    def ask(self, path, body=None, key=True, origin=True):
        req = urllib.request.Request(self.base + path, method="POST" if body is not None else "GET", data=body)
        if key:
            req.add_header("X-Shyft-Key", self.key)
        if origin and body is not None:
            req.add_header("Origin", self.base)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            data = e.read(); e.close()
            return e.code, json.loads(data or b"{}")

    def start(self, item="a", answer="no"):
        return self.ask("/api/note", json.dumps({"id": item, "answer": answer}).encode("utf-8"))


class Nook(Base):
    def test_state_and_make(self):
        self.assertEqual(self.ask("/api/nook")[1]["state"], "offer")
        code, answer = self.ask("/api/nook", b"")
        self.assertEqual((code, answer["made"]), (200, True))

    def test_make_needs_the_key_and_our_origin(self):
        self.assertEqual(self.ask("/api/nook", b"", key=False)[0], 403)
        self.assertEqual(self.ask("/api/nook", b"", origin=False)[0], 403)
        self.assertEqual(self.nook.made, [])

    def test_not_while_busy(self):
        jobs._job.update(state="running")
        try:
            self.assertEqual(self.ask("/api/nook", b""), (409, {"error": review_api.BUSY}))
        finally:
            jobs._job.update(state="idle")


class Question(Base):
    def test_question_and_refusal_in_the_teams_words(self):
        self.assertEqual(self.ask("/api/note-question?id=a")[1]["yes"], "Yes, it does")
        self.note.refuse = "Zippy locked this one, so Bloop leaves it alone."
        self.assertEqual(self.ask("/api/note-question?id=a"), (409, {"error": self.note.refuse}))

    def test_only_the_review_of_a_run_here(self):
        jobs._last_review["run_id"] = None
        self.assertEqual(self.ask("/api/note-question?id=a"), (409, {"error": review_api.NO_RUN}))
        self.assertEqual(self.ask("/api/note-result?id=a")[0], 409)

    def test_result_passes_the_text_along_untouched(self):   # the screen shows it as text, never markup
        self.assertEqual(self.ask("/api/note-result?id=a")[1]["text"], "<b>Lisbon</b> [hidden: password]")


class Start(Base):
    def test_no_starts_note_py_with_zippys_name(self):
        code, job = self.start("a", "no")
        self.assertEqual((code, job["kind"], job["item"]), (200, "note", "a"))
        self.assertEqual(wait_until_idle()["state"], "done")
        self.assertEqual(self.out.read_text(), "a no --bloop gemma4:e4b")   # the name the measured build is under

    def test_the_answer_is_the_persons_never_a_default(self):
        for body in (b"{}", json.dumps({"id": "a"}).encode(), json.dumps({"id": "a", "answer": "maybe"}).encode()):
            self.assertEqual(self.ask("/api/note", body)[0], 400)
        self.assertFalse(self.out.exists())

    def test_one_job_at_a_time_and_stop(self):
        self.stand_in(3)
        self.assertEqual(self.start()[0], 200)
        self.assertEqual(self.start()[0], 409)
        self.assertEqual(self.ask("/api/apply", b'{"run_id": "r1"}')[0], 409)   # Apply waits too
        start = time.time()
        self.ask("/api/stop", b"")
        self.assertEqual(wait_until_idle()["state"], "stopped")
        self.assertLess(time.time() - start, 2.5)

    def test_needs_the_key_and_our_origin(self):
        self.assertEqual(self.ask("/api/note", b'{"id": "a", "answer": "no"}', key=False)[0], 403)
        self.assertEqual(self.ask("/api/note", b'{"id": "a", "answer": "no"}', origin=False)[0], 403)
        self.assertFalse(self.out.exists())


class CloudOn(Base):
    cloud = False

    def test_no_needs_the_cloud_off_but_yes_reads_nothing(self):
        code, answer = self.start("a", "no")
        self.assertEqual(code, 409); self.assertIn("cloud is on", answer["error"])
        self.assertEqual(self.start("a", "yes")[0], 200)   # "yes": no model call, so it may go ahead
        wait_until_idle()
        self.assertEqual(self.out.read_text(), "a yes --bloop gemma4:e4b")


if __name__ == "__main__":
    unittest.main()
