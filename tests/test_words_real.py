# tests/test_words_real.py — S26 (D68): the real-screenshot tool picks the right 45, keeps no text,
# and counts tripwire 2 as agreed (more than 1 of the 7 still showing). No model is called.
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from dev import words_real as wr

PW = "Zq8!Harbor-6021"


def pictures(folder, kinds):
    labels = {}
    for n, kind in enumerate(kinds):
        path = Path(folder) / ("shot" + str(n) + ".png")
        path.write_bytes(b"png")
        os.utime(path, (time.time() - n, time.time() - n))     # shot0 is the newest: row 1
        labels[path.name] = {"kind": kind}
    return labels


class Picking(unittest.TestCase):
    def test_the_check_kinds_and_none_only(self):
        with tempfile.TemporaryDirectory() as folder:
            kinds = ["credentials", "none", "nudity_or_children", "government_id", "official_document",
                     "bank_or_payment", "contact_details", "none"]
            got = wr.rows(pictures(folder, kinds), Path(folder))
            self.assertEqual([(r, k, g) for r, _, k, g in got],
                             [(1, "credentials", "private"), (2, "none", "ordinary"), (4, "government_id", "private"),
                              (6, "bank_or_payment", "private"), (8, "none", "ordinary")])


class Counting(unittest.TestCase):
    def results(self, showing):
        private = [{"row": n, "kind": "credentials", "group": "private", "hidden": {"password": 1},
                    "shows": "y" if n < showing else "n", "right": "y"} for n in range(7)]
        ordinary = [{"row": 10 + n, "kind": "none", "group": "ordinary", "hidden": {} if n else {"password": 1},
                     "shows": "n", "right": "n" if n == 0 else "-"} for n in range(38)]
        return private + ordinary

    def test_tripwire_two(self):
        self.assertIn("not tripped", wr.summary(self.results(1))[1])
        self.assertIn("TRIPPED", wr.summary(self.results(2))[1])
        self.assertIn("anything hidden 1 of 38", wr.summary(self.results(0))[2])
        self.assertIn("wasn't one of the six, by your eyes 1", wr.summary(self.results(0))[2])


class NoText(unittest.TestCase):
    def test_the_report_holds_no_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            labels = pictures(folder, ["credentials", "none"])
            note = "Router\nPassword: " + PW + "\nCall Dana at (917) 555-0142"
            with mock.patch.object(wr, "find_set", return_value=(Path(folder) / "golden.csv", Path(folder))), \
                    mock.patch.object(wr.golden, "read", return_value=(labels, [])), \
                    mock.patch.object(wr, "copy", return_value=note), \
                    mock.patch.object(wr, "ROOT", Path(folder)), \
                    mock.patch("builtins.input", side_effect=["", "n", "y", "n", "y"]), \
                    mock.patch("os.system"), mock.patch("builtins.print"):
                (Path(folder) / "golden").mkdir()
                wr.main(["gemma4:e4b"])
            saved = next((Path(folder) / "golden").glob("words_real_*.txt")).read_text(encoding="utf-8")
            for secret in (PW, "555-0142", "Router", "Dana", "shot0"):
                self.assertNotIn(secret, saved)
            self.assertIn("row  1 | private (credentials) | password 1 | still shows: n | hidden right: y", saved)


if __name__ == "__main__":
    unittest.main()
