# app/test_review_api.py — Lane: Ana. Stage 3: the review of a real run, its pictures, Apply and Undo.
# Run:  python3 -m unittest app.test_review_api
# Uses a stand-in for Sphinx's harness/app_calls.py with the shapes of docs/review_contract.md section 6,
# so it runs on any branch. The real calls are checked in a merged run-through (see the PR).

import json
import sys
import threading
import time
import types
import unittest
import urllib.error
import urllib.request

from app import jobs, review_api, shyft_app


class Refused(Exception):
    pass


def stand_in():
    calls = types.ModuleType("harness.app_calls")
    calls.LOCK = threading.RLock()
    calls.Refused = Refused
    calls.asked = []
    calls.refuse = None
    calls.crash = False

    def review_picture(item_id, show_locked=False):
        calls.asked.append(("picture", item_id, show_locked))
        if item_id == "locked1" and not show_locked:
            return None
        return (b"\x89PNG-bytes", "png") if item_id in ("a", "locked1") else None

    def apply_decisions(decisions):
        calls.asked.append(("apply", decisions["run_id"]))
        if calls.crash:
            raise OSError("C:\\Users\\ana\\Shyft\\copies\\secret.png is in use")
        if calls.refuse:
            raise Refused(calls.refuse)
        return {"stopped": False, "recorded": True, "run_id": decisions["run_id"], "already_applied": 0,
                "counts": {"renamed": 1, "moved": 0, "kept": 0, "skipped": 0, "not_done": 1},
                "not_done": [{"id": "b", "note": "The file is open in another program."}], "can_undo": True}

    def undo_last():
        calls.asked.append(("undo",))
        return {"nothing_to_undo": False, "put_back": 1, "left_alone": [], "not_yet": [], "can_undo": False}

    calls.review_picture, calls.apply_decisions, calls.undo_last = review_picture, apply_decisions, undo_last
    calls.can_undo = lambda: True
    return calls


class Base(unittest.TestCase):
    def setUp(self):
        import harness
        self.calls = stand_in()
        self.saved = sys.modules.get("harness.app_calls"), getattr(harness, "app_calls", None)
        sys.modules["harness.app_calls"] = self.calls
        harness.app_calls = self.calls
        jobs._last_review["run_id"] = "r1"   # a run finished here and saved its review
        self.server, _, self.key = shyft_app.serve(open_browser=False)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = "http://127.0.0.1:" + str(self.server.server_address[1])

    def tearDown(self):
        import harness
        try:
            self.server.shutdown()
        except Exception:   # noqa: BLE001 (a quit test already stopped it)
            pass
        self.server.server_close()
        jobs._last_review["run_id"] = None
        review_api._held_for_good.clear()
        if self.saved[0] is None:
            sys.modules.pop("harness.app_calls", None)
            if hasattr(harness, "app_calls"):
                delattr(harness, "app_calls")
        else:
            sys.modules["harness.app_calls"], harness.app_calls = self.saved

    def ask(self, path, body=None, key=True, origin=True):
        req = urllib.request.Request(self.base + path, method="POST" if body is not None else "GET",
                                     data=body)
        if key:
            req.add_header("X-Shyft-Key", self.key)
        if origin and body is not None:
            req.add_header("Origin", self.base)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read(), r.headers.get("Content-Type")
        except urllib.error.HTTPError as e:
            data = e.read(); e.close()
            return e.code, data, e.headers.get("Content-Type")

    def decisions(self, run_id="r1"):
        return json.dumps({"contract": "0.2", "run_id": run_id,
                           "decisions": [{"id": "a", "decision": "approve"}]}).encode("utf-8")


class Pictures(Base):
    def test_a_picture_with_the_key(self):
        code, data, kind = self.ask("/api/picture?id=a")
        self.assertEqual((code, data, kind), (200, b"\x89PNG-bytes", "image/png"))
        self.assertEqual(self.ask("/api/picture?id=a", key=False)[0], 403)

    def test_locked_only_when_asked(self):
        self.assertEqual(self.ask("/api/picture?id=locked1")[0], 404)
        self.assertEqual(self.ask("/api/picture?id=locked1&locked=show")[0], 200)
        self.assertIn(("picture", "locked1", False), self.calls.asked)

    def test_no_picture_without_a_run_here(self):
        jobs._last_review["run_id"] = None
        self.assertEqual(self.ask("/api/picture?id=a")[0], 404)
        self.assertEqual(self.calls.asked, [])

    def test_csp_allows_only_our_blob_pictures(self):
        csp = shyft_app.CSP
        self.assertIn("img-src 'self' data: blob:;", csp)
        self.assertIn("script-src 'self';", csp)


class Apply(Base):
    def test_apply_passes_the_answer_along(self):
        code, data, _ = self.ask("/api/apply", self.decisions())
        answer = json.loads(data)
        self.assertEqual(code, 200)
        self.assertEqual(answer["not_done"], [{"id": "b", "note": "The file is open in another program."}])

    def test_refused_is_409_with_the_teams_words(self):
        self.calls.refuse = "Already applied. Undo first to change your mind."
        code, data, _ = self.ask("/api/apply", self.decisions())
        self.assertEqual((code, json.loads(data)["error"]), (409, self.calls.refuse))

    def test_decisions_for_another_run_never_reach_harness(self):
        code, data, _ = self.ask("/api/apply", self.decisions("r0"))
        self.assertEqual((code, json.loads(data)["error"]), (409, review_api.OLD))
        self.assertEqual(self.calls.asked, [])

    def test_a_crash_shows_no_path(self):
        self.calls.crash = True
        code, data, _ = self.ask("/api/apply", self.decisions())
        self.assertEqual(code, 500)
        self.assertNotIn(b"Users", data); self.assertNotIn(b"secret", data)

    def test_not_while_busy(self):
        jobs._job.update(state="running")
        try:
            code, data, _ = self.ask("/api/apply", self.decisions())
            self.assertEqual((code, json.loads(data)["error"]), (409, review_api.BUSY))
            self.assertEqual(self.ask("/api/undo", b"")[0], 409)
        finally:
            jobs._job.update(state="idle")

    def test_needs_the_key_and_our_origin(self):
        self.assertEqual(self.ask("/api/apply", self.decisions(), key=False)[0], 403)
        self.assertEqual(self.ask("/api/apply", self.decisions(), origin=False)[0], 403)
        self.assertEqual(self.ask("/api/undo", b"", origin=False)[0], 403)
        self.assertEqual(self.calls.asked, [])

    def test_a_refusal_arrives_even_with_a_body(self):   # Sphinx, Legion: Windows reset the connection instead
        import socket
        port = self.server.server_address[1]
        body = self.decisions()
        for headers in ("", "X-Shyft-Key: " + self.key + "\r\n"):   # no key; key but no Origin
            with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
                s.sendall(("POST /api/apply HTTP/1.1\r\nHost: 127.0.0.1:" + str(port) + "\r\n" + headers
                           + "Content-Type: application/json\r\nContent-Length: " + str(len(body))
                           + "\r\nConnection: close\r\n\r\n").encode() + body)
                answer = b""
                while True:
                    part = s.recv(65536)
                    if not part:
                        break
                    answer += part
            self.assertTrue(answer.startswith(b"HTTP/1.0 403") or answer.startswith(b"HTTP/1.1 403"), answer[:40])
        self.assertEqual(self.calls.asked, [])

    def test_unreadable_or_huge_bodies(self):
        self.assertEqual(self.ask("/api/apply", b"{not json")[0], 400)
        self.assertEqual(self.ask("/api/apply", b"")[0], 400)


class Undo(Base):
    def test_undo_and_can_undo(self):
        code, data, _ = self.ask("/api/undo", b"")
        self.assertEqual((code, json.loads(data)["put_back"]), (200, 1))
        code, data, _ = self.ask("/api/can-undo")
        self.assertEqual(json.loads(data), {"can_undo": True})


class Quit(Base):
    def test_quit_waits_for_an_apply_to_finish(self):   # Sphinx: the receipt is written last
        held = threading.Event()

        def apply_in_progress():
            with self.calls.LOCK:
                held.set(); time.sleep(1.0)
        threading.Thread(target=apply_in_progress).start()
        held.wait()
        start = time.time()
        self.assertEqual(self.ask("/api/quit", b"")[0], 200)
        self.assertGreaterEqual(time.time() - start, 0.8)

    def test_after_quit_no_new_apply_can_start(self):   # Sphinx, #25: keep the lock until the program ends
        self.assertEqual(self.ask("/api/quit", b"")[0], 200)
        got = []
        t = threading.Thread(target=lambda: got.append(self.calls.LOCK.acquire(blocking=False)))
        t.start(); t.join()
        self.assertEqual(got, [False])

    def test_holding_twice_never_waits(self):          # Quit, then the end of main or the window closing
        review_api.hold_for_good()
        t = threading.Thread(target=review_api.hold_for_good)
        t.start(); t.join(timeout=2)
        self.assertFalse(t.is_alive())


class LockedNames(unittest.TestCase):   # Sphinx, #25: a locked screenshot by its kind and date, never its name
    def test_results_and_undo_lists(self):
        js = (shyft_app.UI / "live_review.js").read_text(encoding="utf-8")
        name = js[js.index("function liveName"):js.index("\n}", js.index("function liveName"))]
        locked = name[name.index('if (it.state === "locked")'):name.index("return it.file")]
        self.assertIn("KIND_COPY[it.kind]", locked); self.assertIn("niceDate(it.file_date)", locked)
        self.assertNotIn("it.file)", locked)

    def test_locked_folder_screen(self):
        js = (shyft_app.UI / "locked.js").read_text(encoding="utf-8")
        self.assertNotIn("it.file)", js); self.assertNotIn("it.file +", js)


if __name__ == "__main__":
    unittest.main()
