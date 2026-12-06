# tests/test_where_check.py — S19: the notice Shyft prints before a run (harness/where_check.py)

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness import disk_check as d, sync_check as s, where_check  # noqa: E402

SHOTS, OWN = "Screenshots folder", "Shyft's own folder"


def notice(shots, own, disk):
    return "\n".join(where_check.lines([(SHOTS, shots), (OWN, own)], disk))


class Words(unittest.TestCase):   # Dec 4 words (Sphinx): one calm line, or each folder named
    def test_inside_onedrive_names_the_folder_and_the_cloud(self):
        text = notice((s.INSIDE, None), (s.NO_SIGN, None), (d.ENCRYPTED, None))
        self.assertIn("Screenshots folder is inside your OneDrive folder", text)
        self.assertIn("Microsoft's cloud", text)
        self.assertNotIn("\n  " + where_check.CLEAR, text)           # never a single "no sign" then
        self.assertIn("No sign of a OneDrive copy: Shyft's own folder.", text)

    def test_all_clear_is_one_line(self):
        text = notice((s.NO_SIGN, None), (s.NO_SIGN, None), (d.NOT_ENCRYPTED, None))
        self.assertEqual(where_check.lines([(SHOTS, (s.NO_SIGN, None)), (OWN, (s.NO_SIGN, None))], (d.ENCRYPTED, None))[1],
                         "  " + where_check.CLEAR)
        self.assertIn(where_check.SCOPE, text)
        self.assertNotIn("not synced", text.lower())
        self.assertNotIn("safe", text.lower())
        self.assertNotIn("code folder", text); self.assertNotIn("records", text.lower())

    def test_unknown_gives_the_reason(self):
        text = notice((s.UNKNOWN, "x reason"), (s.UNKNOWN, "x reason"), (d.UNKNOWN, "y reason"))
        self.assertIn("couldn't check (x reason)", text)
        self.assertIn("Couldn't tell whether this laptop's disk is encrypted (y reason)", text)
        self.assertNotIn(where_check.CLEAR, text)

    def test_the_nook_is_checked_and_named_when_inside(self):
        text = "\n".join(where_check.lines([(SHOTS, (s.NO_SIGN, None))], (d.ENCRYPTED, None), ("made", (s.INSIDE, None))))
        self.assertIn("My Monster Den is inside your OneDrive folder", text)

    def test_encrypted_only_when_windows_says(self):
        for disk in ((d.NOT_ENCRYPTED, None), (d.UNKNOWN, "r")):
            text = notice((s.NO_SIGN, None), (s.NO_SIGN, None), disk)
            self.assertNotIn("Windows says this laptop's disk is encrypted.", text)
        self.assertIn("Windows says this laptop's disk is encrypted.",
                      notice((s.NO_SIGN, None), (s.NO_SIGN, None), (d.ENCRYPTED, None)))
        self.assertIn("Windows says this laptop's disk isn't encrypted. Someone with the laptop in hand could read these files.",
                      notice((s.NO_SIGN, None), (s.NO_SIGN, None), (d.NOT_ENCRYPTED, None)))

    def test_always_says_the_run_goes_on(self):
        text = notice((s.INSIDE, None), (s.INSIDE, None), (d.UNKNOWN, "r"))
        self.assertTrue(text.startswith(where_check.HEADING)); self.assertTrue(text.endswith(where_check.GOES_ON))


class Report(unittest.TestCase):
    def printed(self, places):
        out = io.StringIO()
        with redirect_stdout(out):
            where_check.report(places)
        return out.getvalue()

    def test_no_paths_or_user_names_printed(self):
        secret = Path.cwd() / "jordan-private-folder"
        text = self.printed([(SHOTS, secret), (OWN, secret)])
        self.assertNotIn("jordan-private-folder", text)
        self.assertNotIn(str(Path.home()), text)

    def test_a_broken_check_never_stops_the_run(self):
        with mock.patch.object(s, "check", side_effect=RuntimeError("boom")):
            text = self.printed([(SHOTS, Path.cwd())])
        self.assertTrue(text.startswith(where_check.HEADING)); self.assertIn("Couldn't check this time (RuntimeError)", text)
        self.assertIn("The run goes on", text)

    def test_disk_is_asked_about_the_screenshots_folder(self):
        with mock.patch.object(d, "check", return_value=(d.ENCRYPTED, None)) as asked:
            self.printed([(SHOTS, Path("shots-here")), (OWN, Path("own-here"))])
        asked.assert_called_once_with(Path("shots-here"))


if __name__ == "__main__":
    unittest.main()
