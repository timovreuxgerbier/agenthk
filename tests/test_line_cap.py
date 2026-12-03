# tests/test_line_cap.py — Lane: Sphinx. S34 (Dec 3), her ruling: the 150-line cap is a test, not a memory.
#   python3 -m unittest tests.test_line_cap
# Every Python file in harness/ (and its folders) and run.py stays at 150 lines or fewer.
# Why a test: the cap was only ever checked on files a session touched. harness/home.py reached 151
# (split in S34) and nobody saw it. A file at 140 or more should be split before anything is added.
#
# Known exceptions, outside the rule until Dec 8 by her ruling (named so nobody calls the whole repo capped):
#   dev/check_misses.py (283, born over the cap in S17), the test files, and Ana's app files
#   (app/jobs.py, app/shyft_app.py, app/checks.py).

import unittest
from pathlib import Path

CAP = 150
ROOT = Path(__file__).resolve().parent.parent
CAPPED = sorted((ROOT / "harness").rglob("*.py")) + [ROOT / "run.py"]


def lines_in(path):
    with open(path, encoding="utf-8") as text:
        return sum(1 for _ in text)


class TestLineCap(unittest.TestCase):
    def test_every_capped_file_is_at_most_150_lines(self):
        over = {str(p.relative_to(ROOT)): lines_in(p) for p in CAPPED if lines_in(p) > CAP}
        self.assertEqual(over, {}, "over the " + str(CAP) + "-line cap: split before adding anything")

    def test_the_rule_still_sees_its_files(self):
        """If harness/ moved or the search broke, the test above would pass on nothing."""
        names = {p.name for p in CAPPED}
        self.assertGreater(len(CAPPED), 30)
        self.assertTrue({"run.py", "pipeline.py", "home.py", "one_line.py"} <= names)


if __name__ == "__main__":
    unittest.main()
