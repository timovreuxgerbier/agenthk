# app/test_jobs.py — Lane: Ana. Stage 2: the jobs (downloading, sorting, stopping) and their endpoints.
# Run:  python3 -m unittest app.test_jobs
# Uses a stand-in Ollama (it "downloads" in a moment) and a stand-in run.py that prints what the real one
# prints, so no models, internet or screenshots are needed.

import json
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app import checks, jobs, review_api, run_end, shyft_app
from app.test_shyft_app import ZIPPY_ID, RICK_ID, model

ZIPPY, RICK = "gemma4:e4b-it-q4_K_M", "gemma4:e2b-it-q4_K_M"

# What the real run.py prints (its own lines), with file names that must never reach the screens.
STAND_IN = textwrap.dedent('''
    import sys, time
    if sys.argv[1:] != ["gemma4:e2b-it-q4_K_M", "all", "--zippy", "gemma4:e4b-it-q4_K_M", "--review"]:
        print("Stopped before x.png: wrong model names " + repr(sys.argv[1:])); sys.exit(0)
    print("Run r1: 2 screenshot(s), " + sys.argv[1] + " on the made-up set")
    print("Nothing will be moved, renamed or deleted.\\n")
    print("Before Rick looked, Shyft checked where your files live.")
    print("  No sign of a OneDrive copy.")
    print("")
    for n, name in ((1, "secret_bank.png"), (2, "cat.png")):
        print("[%d/2] %s ... Zippy is looking" % (n, name)); time.sleep(PAUSE)
    print("[1/2] secret_bank.png ... locked, Pip skips it")
    print("  Took 0.5 seconds\\n")   # run.py ends a locked one with "Took" too (counted once: Sphinx, Dec 2)
    print("[2/2] cat.png ... Pip's turn")
    print("  Took 1.0 seconds\\n")
    if ENDING == "done":
        print("Done. Total 2.0 seconds. Trace saved to trace.jsonl")
        print("Review saved: 2 screenshot(s), ready for Ana's screens")
    elif ENDING == "noreview":
        print("Done. Total 2.0 seconds. Trace saved to trace.jsonl")
        print("No review: the made-up set isn't loaded.")
    else:
        print("  CLOUD LOCK: Ollama's cloud is on.")
''')


class Ollama:
    """Ollama with a pull that streams progress and then has the model."""
    def __init__(self, tags, cloud=True, pull_error=None):
        outer = self
        self.tags, self.cloud, self.pull_error, self.pulled = tags, cloud, pull_error, []

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                body = {"/api/version": {"version": "0.40.17"}, "/api/status": {"cloud": {"disabled": outer.cloud}},
                        "/api/tags": {"models": outer.tags}}.get(self.path)
                self.send_response(200 if body is not None else 404); self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def do_POST(self):
                asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["model"]
                outer.pulled.append(asked)
                self.send_response(200); self.end_headers()
                if outer.pull_error:
                    self.wfile.write(json.dumps({"error": outer.pull_error}).encode() + b"\n"); return
                for done in (0, 50, 100):
                    self.wfile.write(json.dumps({"status": "pulling", "digest": "sha256:a", "total": 100,
                                                 "completed": done}).encode() + b"\n")
                outer.tags.append(model(asked, ZIPPY_ID if asked == ZIPPY else RICK_ID))
                self.wfile.write(b'{"status":"success"}\n')
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:" + str(self.server.server_address[1])

    def stop(self):
        self.server.shutdown(); self.server.server_close()


def wait_until_idle(seconds=10):
    end = time.time() + seconds
    while time.time() < end and jobs.snapshot().get("state") == "running":
        time.sleep(0.05)
    return jobs.snapshot()


class Base(unittest.TestCase):
    tags = [model(ZIPPY, ZIPPY_ID), model(RICK, RICK_ID)]
    cloud = True

    def setUp(self):
        # Quit keeps the real lock until the program ends, and in a test run the program is every test:
        # tests that press Quit use a pretend lock, so the team's tests after them never wait on it.
        self.real_lock = review_api.lock
        review_api.lock = lambda: review_api._NoLock()
        self.ollama = Ollama(list(self.tags), self.cloud)
        self.saved = checks.OLLAMA, jobs.RUN, jobs.loaded_set
        checks.OLLAMA = self.ollama.url
        jobs.loaded_set = lambda: "synthetic"
        self.folder = tempfile.TemporaryDirectory()
        # Shyft's record of how each run ended (Sphinx's run_result, S33): what the stand-ins' runs leave.
        # A run with nothing on record is "none", as in the real call: never finished.
        self.records, self.real_result = {}, run_end.result
        run_end.result = lambda run_id: dict(self.records.get(run_id, run_end.NONE))
        self.stand_in("done", 0)

    def ended(self, run_id, state, done, planned, why="", cap=None):
        self.records[run_id] = {"state": state, "why": why, "cap": cap, "done": done, "planned": planned}

    def tearDown(self):
        run_end.result = self.real_result
        review_api.lock = self.real_lock
        review_api._held_for_good.clear()
        jobs.stop(); wait_until_idle(); jobs._last_review["run_id"] = None
        self.ollama.stop(); self.folder.cleanup()
        checks.OLLAMA, jobs.RUN, jobs.loaded_set = self.saved

    def stand_in(self, ending, pause):
        script = Path(self.folder.name) / ("run_%s_%s.py" % (ending, str(pause).replace(".", "")))
        script.write_text("ENDING, PAUSE = %r, %r\n" % (ending, pause) + STAND_IN, encoding="utf-8")
        jobs.RUN = str(script)
        if ending in ("done", "noreview"):
            self.ended("r1", "finished", 2, 2)
        else:
            self.ended("r1", "stopped_by_error", 0, 2, why="CLOUD LOCK: Ollama's cloud is on.")


class Sorting(Base):
    def test_follows_run_py_to_the_end(self):
        started, _ = jobs.sort()
        self.assertTrue(started)
        job = wait_until_idle()
        self.assertEqual(job["state"], "done")
        self.assertEqual((job["total"], job["zippy_done"], job["done"]), (2, 2, 2))
        self.assertEqual(job["notice"][0], "Before Rick looked, Shyft checked where your files live.")
        self.assertEqual(job["notice"][1], "No sign of a OneDrive copy.")

    def test_uses_the_two_long_names(self):   # the stand-in stops unless it gets exactly these words (D27)
        jobs.sort(); job = wait_until_idle()
        self.assertEqual(job["state"], "done", job["message"])
        self.assertIn("Nothing was moved", job["message"])

    def test_no_file_names_reach_the_screen(self):
        for ending in ("done", "stopped"):
            self.stand_in(ending, 0)
            jobs.sort(); text = json.dumps(wait_until_idle())
            for name in ("secret_bank", "cat.png"):
                self.assertNotIn(name, text)

    def test_early_stop_uses_the_teams_words(self):
        self.stand_in("stopped", 0)
        jobs.sort(); job = wait_until_idle()
        self.assertEqual(job["state"], "failed")
        self.assertIn("Ollama's cloud is on.", job["message"])

    def test_one_job_at_a_time_and_stop(self):
        self.stand_in("done", 2)
        self.assertTrue(jobs.sort()[0])
        started, why = jobs.sort()
        self.assertFalse(started); self.assertIn("already busy", why)
        jobs.stop(); job = wait_until_idle()
        self.assertEqual(job["state"], "stopped")
        self.assertIn("Nothing was moved", job["message"])

    def test_with_nooks_door_open_the_real_set_is_not_needed(self):   # S40, A8 (D112)
        jobs.loaded_set = lambda: "real"
        with mock.patch.object(jobs, "door_open", lambda: True):
            self.assertTrue(jobs.sort()[0])
        wait_until_idle()

    def test_a_door_run_says_so_and_never_made_up(self):   # S43 (Sphinx, Dec 6): claims sheet rows 26-28
        with mock.patch.object(jobs, "door_open", lambda: True):
            started, job = jobs.sort(jobs.SHORT)
        self.assertTrue(started); self.assertTrue(job["door"])
        job = wait_until_idle()
        self.assertTrue(job["door"])
        self.assertNotIn("made-up", job["message"])

    def test_a_made_up_run_is_not_a_door_run(self):
        with mock.patch.object(jobs, "door_open", lambda: False):
            started, job = jobs.sort(jobs.SHORT)
        self.assertFalse(job["door"]); wait_until_idle()

    def test_refuses_the_real_set(self):
        jobs.loaded_set = lambda: "real"
        with mock.patch.object(jobs, "door_open", lambda: False):   # S40: a laptop with Nook's door open
            started, why = jobs.sort()
        self.assertFalse(started); self.assertIn("made-up test screenshots", why)


class Review(Base):   # stage 3 (Sphinx's 0.4): --review, the run id, and only this run's review
    def test_a_saved_review_belongs_to_this_run(self):
        jobs.sort(); job = wait_until_idle()
        self.assertEqual((job["state"], job["run_id"], job["review"]), ("done", "r1", True))
        self.assertEqual(jobs.review_run(), "r1")
        self.assertIn("ready for you", job["message"])

    def test_no_review_says_why_and_shows_none(self):
        self.stand_in("noreview", 0)
        jobs.sort(); job = wait_until_idle()
        self.assertEqual(job["state"], "done")
        self.assertIn("No review: the made-up set isn't loaded.", job["message"])
        self.assertIsNone(jobs.review_run())

    def test_a_new_run_forgets_the_old_review(self):
        jobs.sort(); wait_until_idle()
        self.stand_in("stopped", 1)
        jobs.sort()
        self.assertIsNone(jobs.review_run())            # at once, before the new run says anything
        job = wait_until_idle()
        self.assertEqual(job["state"], "failed"); self.assertIsNone(jobs.review_run())

    def test_busy_while_running(self):
        self.stand_in("done", 2)
        jobs.sort(); self.assertTrue(jobs.busy())
        jobs.stop(); wait_until_idle(); self.assertFalse(jobs.busy())


class StopBeforeItStarts(Base):   # Sphinx, Dec 1: Stop pressed before run.py's process exists
    def test_stop_in_that_moment_really_stops(self):
        real_popen = jobs.subprocess.Popen

        def slow_popen(*args, **kwargs):   # a slow PC: the process takes a moment to exist
            time.sleep(0.4)
            return real_popen(*args, **kwargs)
        jobs.subprocess.Popen = slow_popen
        try:
            self.stand_in("done", 0.3)
            jobs.sort(); time.sleep(0.1)
            jobs.stop()                     # before the process exists
            self.assertEqual(jobs.snapshot()["state"], "stopped")
            time.sleep(2.5)                 # long enough for the stand-in to have finished, had it run on
            job = jobs.snapshot()
            self.assertEqual(job["state"], "stopped", job)
            self.assertLess(job.get("zippy_done", 0), 2, "the run carried on after Stop")
            self.assertIsNone(jobs.review_run())
        finally:
            jobs.subprocess.Popen = real_popen


class StopThenRunAgain(Base):   # found on Python 3.15: a stopped run ending late must not touch the next one
    def test_the_old_run_never_touches_the_new_one(self):
        self.stand_in("done", 1)
        jobs.sort(); time.sleep(0.3); jobs.stop()
        self.assertEqual(jobs.snapshot()["state"], "stopped")
        self.stand_in("done", 0)
        self.assertTrue(jobs.sort()[0])           # straight away, while the old one may still be ending
        job = wait_until_idle()
        self.assertEqual((job["state"], job["total"], job["done"]), ("done", 2, 2), job)
        self.assertEqual(jobs.review_run(), "r1")


# A short run, as run.py prints it: one by one (Zippy, then Pip, for each), so there is never a "Pip's turn".
ONE_BY_ONE = textwrap.dedent('''
    import sys
    if sys.argv[1:] != ["gemma4:e2b-it-q4_K_M", "7", "--zippy", "gemma4:e4b-it-q4_K_M", "--review"]:
        print("Stopped before x.png: wrong words " + repr(sys.argv[1:])); sys.exit(0)
    print("Run r7: 3 screenshot(s), " + sys.argv[1])
    print("Order: one by one (Zippy, then Pip, for each screenshot).")
    print("[1/3] bank.png ... Zippy is looking")
    print("  Zippy:       LOCKED (bank_or_payment, 0.9). Pip never saw it. No rename.")
    print("  Took 1.0 seconds\\n")
    print("[2/3] cat.png ... Zippy is looking")
    print("  Zippy:       clear (0.9)")
    print("  Pip is thinking")
    print("  Action:      keep_image")
    print("  Took 2.0 seconds\\n")
    print("[3/3] cat copy.png ... Zippy is looking")
    print("  Zippy:       clear (0.9)")
    print("  Exact copy of cat.png, no Pip call")
    print("  Took 0.1 seconds\\n")
    print("Done. Total 3.1 seconds. Trace saved to trace.jsonl")
    print("Review saved: 3 screenshot(s), ready for Ana's screens")
''')


class ShortRun(Base):   # Timo, Dec 1: "Short run: 7 of the 91 made-up screenshots" for the recording
    def setUp(self):
        super().setUp()
        script = Path(self.folder.name) / "short.py"
        script.write_text(ONE_BY_ONE, encoding="utf-8")
        jobs.RUN = str(script)
        self.ended("r7", "finished", 3, 3)

    def test_seven_reaches_run_py_and_the_job_says_short(self):
        started, job = jobs.sort(jobs.SHORT)
        self.assertTrue(job["short"])
        self.assertEqual(wait_until_idle()["state"], "done")   # only finishes when given exactly these words

    def test_each_screenshot_counts_once(self):   # Sphinx, Dec 2: a full run ended at "Rick 114 of 91"
        jobs.sort(jobs.SHORT); job = wait_until_idle()
        self.assertEqual((job["total"], job["zippy_done"], job["done"]), (3, 3, 3))

    def test_the_title_follows_each_step(self):   # Sphinx, Dec 2: "Zippy is checking" for the whole short run
        phases, real_set = [], jobs._set
        def watch(**changes):
            if "phase" in changes and (not phases or phases[-1] != changes["phase"]):
                phases.append(changes["phase"])
            real_set(**changes)
        jobs._set = watch
        try:
            jobs.sort(jobs.SHORT); wait_until_idle()
        finally:
            jobs._set = real_set
        self.assertEqual(phases, ["zippy", "rick", "zippy", "rick", "done"])   # locked: no Rick step; a copy: no Pip call, still his line

    def test_done_says_seven_not_every(self):   # Sphinx, Dec 2: it looked at 7 of the 91
        jobs.sort(jobs.SHORT); job = wait_until_idle()
        self.assertIn("in this short run", job["message"]); self.assertNotIn("every", job["message"])

    def test_all_is_still_all(self):
        self.stand_in("done", 0)
        jobs.sort(); job = wait_until_idle()
        self.assertEqual(job["state"], "done", job["message"]); self.assertFalse(job["short"])
        self.assertIn("every made-up screenshot", job["message"])


class OnlyOurWords(Base):   # Sphinx's review of #20: a crash's last line can hold an address or Rick's words
    def ending(self, text):
        script = Path(self.folder.name) / "ending.py"
        script.write_text("print(" + repr(text) + ")\n", encoding="utf-8")
        jobs.RUN = str(script)
        jobs.sort(); return wait_until_idle()["message"]

    def test_a_crash_shows_a_fixed_sentence(self):
        for line in ("Traceback (most recent call last):\n  File \"C:\\Users\\ana\\Pictures\\bank.png\"",
                     "Rick: this is Ana's bank statement for March"):
            message = self.ending(line)
            self.assertTrue(message.startswith(run_end.UNKNOWN_STOP), message)
            for leak in ("Users", "bank", "Rick:"):
                self.assertNotIn(leak, message)

    def test_no_screenshots_never_shows_the_folder(self):
        message = self.ending("No screenshots found. Put 1 to 3 .png or .jpg files in:\n  C:\\Users\\ana\\Shyft\\screenshots")
        self.assertIn("No screenshots found.", message)
        self.assertNotIn("Users", message)

    def test_our_stops_keep_their_words(self):
        self.assertIn("CLOUD LOCK: Ollama's cloud is ON", self.ending("  CLOUD LOCK: Ollama's cloud is ON"))
        message = self.ending("Stopped before secret.png: time limit reached (21600 seconds per run)")
        self.assertIn("time limit reached (21600 seconds per run).", message)
        self.assertNotIn("secret", message)


class ShortNames(Base):   # the Legion: the measured builds pulled under the short names
    tags = [model("gemma4:e4b", ZIPPY_ID), model("gemma4:e2b", RICK_ID)]

    def test_nothing_to_download(self):
        started, why = jobs.get_ready()
        self.assertFalse(started); self.assertEqual(why, "Nothing to download."); self.assertEqual(self.ollama.pulled, [])

    def test_run_py_gets_the_names_they_are_under(self):
        script = Path(self.folder.name) / "names.py"
        script.write_text('import sys\nif sys.argv[1:] == ["gemma4:e2b", "all", "--zippy", "gemma4:e4b", "--review"]:\n'
                          '    print("Run r2: 1 screenshot(s), gemma4:e2b")\n'
                          '    print("Done. Total 1.0 seconds. Trace saved to trace.jsonl")\n', encoding="utf-8")
        jobs.RUN = str(script)
        self.ended("r2", "finished", 1, 1)
        jobs.sort(); job = wait_until_idle()
        self.assertEqual(job["state"], "done", job["message"])   # only finishes when given exactly these names


class CloudOn(Base):
    cloud = False

    def test_refuses_before_starting(self):
        started, why = jobs.sort()
        self.assertFalse(started); self.assertIn("cloud is on", why)


class Downloading(Base):
    tags = [model(ZIPPY, ZIPPY_ID)]

    def test_downloads_only_whats_missing(self):
        started, job = jobs.get_ready()
        self.assertTrue(started); self.assertEqual(job["gb_total"], 4.6)
        job = wait_until_idle()
        self.assertEqual(job["state"], "done", job)
        self.assertEqual(self.ollama.pulled, [RICK])

    def test_refuses_to_sort_while_a_model_is_missing(self):
        started, why = jobs.sort()
        self.assertFalse(started); self.assertIn("Get Shyft ready", why)

    def test_a_download_error_is_plain_words(self):
        self.ollama.pull_error = "connection reset"
        jobs.get_ready(); job = wait_until_idle()
        self.assertEqual(job["state"], "failed"); self.assertIn("carries on where it stopped", job["message"])


class WrongBuild(Base):
    tags = [model(ZIPPY, ZIPPY_ID), model(RICK, "000000000000")]

    def test_never_replaces_someones_model(self):
        started, why = jobs.get_ready()
        self.assertFalse(started); self.assertEqual(self.ollama.pulled, [])


class Endpoints(Base):
    """The new POST endpoints keep Stage 1's rules: the key and our own Origin."""
    def setUp(self):
        super().setUp()
        self.server, address, self.key = shyft_app.serve(open_browser=False)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = "http://127.0.0.1:" + str(self.server.server_address[1])

    def tearDown(self):
        self.server.shutdown(); self.server.server_close()
        super().tearDown()

    def post(self, path, key=True, origin=True):
        import urllib.request, urllib.error
        req = urllib.request.Request(self.base + path, method="POST", data=b"")
        if key:
            req.add_header("X-Shyft-Key", self.key)
        if origin:
            req.add_header("Origin", self.base)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            e.close(); return e.code

    def test_need_the_key_and_our_origin(self):
        for path in ("/api/run", "/api/get-ready", "/api/stop"):
            self.assertEqual(self.post(path, key=False), 403, path)
            self.assertEqual(self.post(path, origin=False), 403, path)
        self.assertNotEqual(jobs.snapshot().get("state"), "running")

    def test_run_takes_seven_or_nothing(self):
        req = lambda body: self.post_body("/api/run", body)
        self.assertEqual(req(b'{"count": 8}'), 400)
        self.assertEqual(req(b'{"count": "all"}'), 400)
        self.assertEqual(req(b'{"count": 7}'), 200)
        jobs.stop(); wait_until_idle()

    def post_body(self, path, body):
        import urllib.request, urllib.error
        r = urllib.request.Request(self.base + path, method="POST", data=body,
                                   headers={"X-Shyft-Key": self.key, "Origin": self.base})
        try:
            with urllib.request.urlopen(r, timeout=10) as answer:
                return answer.status
        except urllib.error.HTTPError as e:
            e.close(); return e.code

    def test_run_then_busy_then_quit_stops_it(self):
        self.stand_in("done", 2)
        self.assertEqual(self.post("/api/run"), 200)
        self.assertEqual(self.post("/api/run"), 409)
        self.assertEqual(self.post("/api/quit"), 200)
        self.assertEqual(wait_until_idle()["state"], "stopped")


if __name__ == "__main__":
    unittest.main()
