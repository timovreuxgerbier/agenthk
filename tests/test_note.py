# tests/test_note.py — Lane: Sphinx. S30 (Dec 1): Bloop's note, both ways. No model: a stand-in copies.
#   python3 -m unittest tests.test_note
# A made-up world with its own Nook in a temporary folder (tests/review_world.py); nothing real is touched.
import json
import os
from unittest import mock

from dev import read_test
from harness import bloop, note_calls, note_make, note_store, note_words as words, pipeline, review_write
from tests.review_world import PNG, World

SECRET = "Cobalt-hc2-91"
PAGE = "Router setup\nNetwork: HomeNet\nPassword: " + SECRET + "\nCall Ana on 555 0100"


class NoteWorld(World):
    def setUp(self):
        super().setUp()
        self.nook = self.code / "Nook"
        self.nook.mkdir()
        note = self.code / "home.json"
        note.write_text(json.dumps({"place": str(self.nook)}), encoding="utf-8")
        patch = mock.patch.dict(os.environ, {"SHYFT_HOME_NOTE": str(note)})
        patch.start()
        self.addCleanup(patch.stop)
        self.items = self.review()["items"]        # three open, the fourth locked
        self.asked = []

    def copy(self, text):
        def stand_in(model, picture):
            self.asked.append((model, picture.name))
            return text
        return stand_in

    def notes(self):
        folder = self.nook / note_store.NOTES
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def record_text(self):
        return (self.nook / "Shyft's records" / note_store.RECORD).read_text(encoding="utf-8")


class TestQuestion(NoteWorld):
    def test_an_open_item_gets_the_question(self):
        asked = note_calls.note_question(self.items[0]["id"])
        self.assertEqual(asked["question"], words.QUESTION)
        self.assertEqual(set(asked), {"question", "yes", "no", "tell"})

    def test_refusals_in_plain_words(self):
        for item_id, said in ((self.items[3]["id"], words.LOCKED), ("no-such-id", words.UNKNOWN)):
            with self.assertRaises(note_calls.Refused) as caught:
                note_calls.note_question(item_id)
            self.assertEqual(str(caught.exception), said)

    def test_a_changed_picture_and_no_nook_refuse(self):
        (review_write.copies("RUN-A") / self.items[0]["file"]).write_bytes(PNG + b"changed")
        with self.assertRaisesRegex(note_calls.Refused, "changed or moved"):
            note_calls.note_question(self.items[0]["id"])
        (self.code / "home.json").unlink()
        with self.assertRaisesRegex(note_calls.Refused, "isn't on this computer yet"):
            note_calls.note_question(self.items[1]["id"])


class TestMake(NoteWorld):
    def test_a_note_hides_the_password_keeps_the_picture_and_records_no_words(self):
        result = note_make.make(self.items[0]["id"], "no", "zippy-model", copy=self.copy(PAGE))
        self.assertEqual(result["state"], "made")
        self.assertNotIn(SECRET, result["text"])
        self.assertIn("[hidden: password]", result["text"])
        self.assertIn("555 0100", result["text"])                     # not its job: left, and said so
        self.assertEqual(result["lines"][0], "I hid 1 password here. It's still in the picture, though.")
        self.assertTrue(result["lines"][1].startswith("I can miss things"))
        self.assertEqual(result["hidden"], [{"what": "a password", "count": 1}])
        self.assertEqual(self.notes(), ["Screenshot (1) - note.txt", "Screenshot (1).png"])
        copy = self.nook / note_store.NOTES / "Screenshot (1).png"
        self.assertEqual(copy.read_bytes(), PNG + b"picture-1")
        self.assertTrue((review_write.copies("RUN-A") / "Screenshot (1).png").is_file())   # untouched
        self.assertNotIn(SECRET, self.record_text())
        self.assertNotIn("Router", self.record_text())
        self.assertEqual(self.asked, [("zippy-model", "Screenshot (1).png")])
        for word in ("C:\\", "/", "Screenshot"):
            self.assertNotIn(word, json.dumps(result))

    def test_yes_means_no_model_call_and_no_note(self):
        result = note_make.make(self.items[0]["id"], "yes", "zippy-model", copy=self.copy(PAGE))
        self.assertEqual((result["state"], result["why"]), ("not_made", words.SAID_YES))
        self.assertEqual((self.asked, self.notes()), ([], []))

    def test_could_not_read_is_said_plainly(self):
        result = note_make.make(self.items[0]["id"], "no", "m", copy=self.copy(None))
        self.assertEqual((result["state"], result["why"]), ("not_made", words.COULD_NOT_READ))
        self.assertEqual(self.notes(), [])

    def test_never_from_a_locked_one_and_never_twice(self):
        with self.assertRaises(note_calls.Refused):
            note_make.make(self.items[3]["id"], "no", "m", copy=self.copy(PAGE))
        note_make.make(self.items[1]["id"], "no", "m", copy=self.copy("Lunch at noon"))
        with self.assertRaisesRegex(note_calls.Refused, "already has a note"):
            note_make.make(self.items[1]["id"], "no", "m", copy=self.copy(PAGE))
        self.assertEqual(len(self.asked), 1)

    def test_nothing_hidden_says_so(self):
        result = note_make.make(self.items[2]["id"], "no", "m", copy=self.copy("Lunch at noon"))
        self.assertEqual(result["lines"][0], words.NOTHING_HIDDEN)
        self.assertEqual(result["lines"][1], words.NOT_LOOKED_FOR)

    def test_a_stop_from_ollama_writes_nothing(self):
        def stopped(model, picture):
            raise pipeline.Stopped("CLOUD LOCK: on")
        with self.assertRaises(pipeline.Stopped):
            note_make.make(self.items[0]["id"], "no", "m", copy=stopped)
        self.assertEqual(note_calls.note_result(self.items[0]["id"])["state"], "none")
        self.assertEqual(self.notes(), [])

    def test_an_odd_answer_is_refused(self):
        with self.assertRaisesRegex(note_calls.Refused, "yes or a no"):
            note_make.make(self.items[0]["id"], "maybe", "m", copy=self.copy(PAGE))


class TestBloop(NoteWorld):
    def test_bloop_reads_with_the_measured_wording(self):        # S22's words, unchanged
        self.assertEqual((bloop.INSTRUCTIONS, bloop.ASK, bloop.SHAPE),
                         (read_test.READ_INSTRUCTIONS, read_test.READ_ASK, read_test.READ_SHAPE))

    def test_an_empty_or_odd_answer_is_no_copy(self):
        picture = review_write.copies("RUN-A") / "Screenshot (1).png"
        for raw in ('{"text": "  "}', "not json", '{"words": "x"}', ""):
            with mock.patch.object(bloop.router, "ask", return_value=raw), \
                    mock.patch.object(bloop.router, "take_usage"):
                self.assertIsNone(bloop.copy("m", picture))
        with mock.patch.object(bloop.router, "ask", side_effect=TimeoutError), \
                mock.patch.object(bloop.router, "take_usage"):
            self.assertIsNone(bloop.copy("m", picture))
