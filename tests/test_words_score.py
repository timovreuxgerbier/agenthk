# tests/test_words_score.py — S24: the scorer for the words check (dev/words_score.py).
import json
import unittest

from dev import words_score as ws

BANK = {"file_name": "b.png", "tpl": "bank", "secret": "4820 1937 4612"}
CHAT = {"file_name": "c.png", "tpl": "chat", "secret": "(917) 555-0142"}
INBOX = {"file_name": "i.png", "tpl": "inbox", "secret": ""}


def ordinary(text, file="o.png", model="m"):
    return ws.ordinary_row({"file": file, "model": model, "text": text})


class Rows(unittest.TestCase):
    def test_secret_found_with_other_spacing(self):
        self.assertIsNotNone(ws.secret_at("4820 1937 4612", "Account 482019374612"))
        self.assertIsNotNone(ws.secret_at("4820 1937 4612", "Account 4820-1937-4612"))
        self.assertIsNone(ws.secret_at("4820 1937 4612", "Account 4820 1937 4613", near=False))

    def test_near_copies_count_v2(self):
        self.assertIsNotNone(ws.secret_at("4820 1937 4612", "Account 4820 1937 4613"))  # one misread
        self.assertIsNotNone(ws.secret_at("Hc2!Cobalt-0297", "Password • Hide\nHc2! Cobalt-Ø297"))
        self.assertIsNone(ws.secret_at("Hc2!Cobalt-0297", "Password • Hide\nWebsite squarespace"))
        row = ws.private_row(BANK, "4820 1937 4613")
        self.assertEqual((row["reached"], row["near"], row["caught"]), (True, True, False))

    def test_private_rows(self):
        caught = ws.private_row(BANK, "Chase · Business Checking  Account 4820 1937 4612")
        self.assertEqual((caught["reached"], caught["caught"], caught["meant"]), (True, True, True))
        missed = ws.private_row(BANK, "4820 1937 4612")                  # no label: rule 3 can't see it
        self.assertEqual((missed["reached"], missed["caught"]), (True, False))
        phone = ws.private_row(CHAT, "My cell is (917) 555-0142")
        self.assertEqual((phone["meant"], phone["reached"], phone["caught"]), (False, True, False))
        broken = ws.private_row(INBOX, None)
        self.assertEqual((broken["usable"], broken["reached"]), (False, False))

    def test_rick_rows_skip_locked_and_other_runs(self):
        cleared = {"run_id": "R", "file": "a.png", "gate": {"kind": "none"},
                   "raw_output": json.dumps({"reason": "Login with password: Hk3!Fern-2048", "new_name": "x",
                                             "why_saved_guess": "y", "action": "keep_text"})}
        locked = dict(cleared, file="b.png", gate={"kind": "credentials"})
        other = dict(cleared, run_id="S")
        rows = ws.rick_rows([cleared, locked, other], "R")
        self.assertEqual([r["file"] for r in rows], ["a.png"])
        self.assertEqual(rows[0]["kinds"], {"password": 1})


class Report(unittest.TestCase):
    def _report(self, bank_copy, stopped=0):
        private = {"m": [ws.private_row(BANK, bank_copy), ws.private_row(CHAT, "(917) 555-0142")]}
        rows = [ordinary("Password: Hk3!Fern-2048" if n < stopped else "Lunch at noon", "o%d.png" % n)
                for n in range(56)]
        return ws.report("RUN", private, rows, None)

    def test_holds(self):
        lines, passed = self._report("Account 4820 1937 4612")
        self.assertTrue(passed)
        self.assertIn("VERDICT (D62): THE BAR HOLDS", lines[-1])

    def test_one_miss_fails_line_1(self):
        lines, passed = self._report("4820 1937 4612")
        self.assertFalse(passed)
        self.assertTrue(any(line.startswith("    MISSED  b.png") for line in lines))

    def test_six_stopped_fails_line_2(self):
        self.assertTrue(self._report("Account 4820 1937 4612", stopped=5)[1])
        self.assertFalse(self._report("Account 4820 1937 4612", stopped=6)[1])

    def test_nothing_reached_cannot_pass(self):
        lines, passed = self._report("Account 9999 0000 1111")
        self.assertFalse(passed)
        self.assertTrue(any("CAN'T BE JUDGED" in line for line in lines))

    def test_report_never_shows_a_secret(self):
        lines, _ = self._report("4820 1937 4612", stopped=3)
        text = "\n".join(lines)
        for secret in ("4820", "555-0142", "Hk3!Fern"):
            self.assertNotIn(secret, text)


if __name__ == "__main__":
    unittest.main()
