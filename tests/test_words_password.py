# tests/test_words_password.py — S25/S26: rule 5 (passwords), rules version 4, both ways.
# Hides: every layout on the job list agreed with Sphinx (5a same line, 5b under a label, 5c in a
# sentence). Hides nothing: headings and sentences that only mention password or PIN (bar line 3).
# D70: under a real label, a line of plain words is hidden too (the accepted cost).
# Values are made up here and are not the values on any test page.
import unittest

from harness import words_check as wc

PW = "Tq7!Birch-5310"


def hidden(text):
    """The exact strings the check hides, password kind only."""
    return [text[h["start"]:h["end"]] for h in wc.find(text) if h["kind"] == "password"]


class SameLine5a(unittest.TestCase):
    def test_separators(self):
        for text in ("Password: " + PW, "Password = " + PW, "Password - " + PW, "Password | " + PW,
                     "| Password | " + PW + " |", "Password    " + PW, "Password\t" + PW,
                     "Password " + PW, "Wi-Fi password: " + PW, "**Password:** " + PW,
                     "Password · Show  " + PW, "1. Password: " + PW):
            self.assertEqual(hidden(text), [PW], text)

    def test_mid_line_and_glued(self):
        self.assertEqual(hidden("Network: Casa-5G   Password: " + PW), [PW])
        self.assertEqual(hidden("DB_PASSWORD=" + PW), [PW])
        self.assertEqual(hidden('{"password": "' + PW + '", "user": "jo"}'), [PW])
        self.assertEqual(hidden("| Site | Password | " + PW + " |"), [PW])
        self.assertEqual(hidden("PIN 4821"), ["4821"])

    def test_spaces_inside_stay_whole(self):
        self.assertEqual(hidden("Password: Tq7 ! Birch-5310"), ["Tq7 ! Birch-5310"])
        self.assertEqual(hidden("Wi-Fi password: lantern meadow"), ["lantern meadow"])


class UnderLabel5b(unittest.TestCase):
    def test_label_then_value(self):
        for label in ("Password", "Wi-Fi password", "New password", "Network password", "Master password",
                      "Admin passcode", "PIN", "Password · Hide", "**Password**", "Password:", "Password 👁"):
            self.assertEqual(hidden(label + "\n" + PW), [PW], label)

    def test_ui_lines_skipped_and_two_fields(self):
        self.assertEqual(hidden("Password\n· Show\nCopy\n" + PW), [PW])
        text = "New password\n" + PW + "\nConfirm password\n" + PW
        self.assertEqual(hidden(text), [PW, PW])

    def test_plain_words_hidden_when_unsure_D70(self):
        self.assertEqual(hidden("Wi-Fi password\nlantern meadow"), ["lantern meadow"])
        self.assertEqual(hidden("Password\nWebsite\nSquarespace"), ["Website"])   # the accepted cost

    def test_nothing_to_hide_under_a_label(self):
        for text in ("Password\n••••••••\nWebsite", "Password\n********", "Password\nChange\nTwo-factor",
                     "Password\nLast changed 3 days ago\nTwo-factor authentication",
                     "Password\nMust be at least 8 characters", "Enter password\nSign in",
                     "Password\nUsername: jordan", "Password\nConfirm password\n••••"):
            self.assertEqual(hidden(text), [], text)


class Sentence5c(unittest.TestCase):
    def test_the_password_is(self):
        self.assertEqual(hidden("the wifi password is " + PW + "\nsee you at 7!"), [PW])
        self.assertEqual(hidden("ok the password is lanternmeadow, call me if it fails"), ["lanternmeadow"])
        self.assertEqual(hidden("My PIN is 4821."), ["4821"])

    def test_sentences_that_are_not_values(self):
        for text in ("Your password is too weak", "The password is incorrect", "Password is required",
                     "the pin is in the drawer", "Your password was changed yesterday"):
            self.assertEqual(hidden(text), [], text)


class HeadingsHideNothing(unittest.TestCase):
    """Bar line 3: a heading or sentence that only mentions password or PIN hides nothing."""

    def test_v2_false_alarms_fixed(self):
        for text in ("Pin to taskbar\nWindows 11 Home\nOpen file location", "Password manager\n3 items saved\nAdd new",
                     "Password reset requested\nLunch Thursday?\nRe: invoice #2041",
                     "Password: must be at least 8 characters", "PIN: 4 digits required"):
            self.assertEqual(wc.find(text), [], text)

    def test_more_headings_and_sentences(self):
        for text in ("Forgot your password?\nReset it at example.com/reset", "Your password expires in 3 days",
                     "Passwords\n12 saved", "Change password\nTwo-factor authentication", "Password-protected PDF\n2 pages",
                     "Password strength: Strong", "Sign-in options\nPIN (Windows Hello)\nFingerprint",
                     "Spin: 3 classes left", "Pinterest board 24", "Pinned\n3 chats",
                     "Password must be at least 8 characters\nUse a number & a symbol",
                     "Reset password\nWe sent a link to j***@reyes.studio"):
            self.assertEqual(wc.find(text), [], text)


class NeverRepeats(unittest.TestCase):
    def test_hits_hold_no_text(self):
        found = wc.find("Wi-Fi password\n" + PW + "\nthe pin is 4821")
        self.assertEqual({h["rule"] for h in found}, {"5b", "5c"})
        for secret in (PW, "4821"):
            self.assertNotIn(secret, repr(found))

    def test_hide_says_what(self):
        self.assertEqual(wc.hide("Wi-Fi password: " + PW), "Wi-Fi password: [hidden: password]")


if __name__ == "__main__":
    unittest.main()


class Version4(unittest.TestCase):
    """S26: the run-20261129-174648 miss, and "pw" (Sphinx's notes)."""
    def test_label_then_only_hide_or_show(self):
        for label in ("Password - Hide", "Password – Show", "Password | Copy", "Password: Hide", "Password - Hide 👁"):
            self.assertEqual(hidden(label + "\n" + PW + "\nWebsite"), [PW], label)

    def test_pw(self):
        for text in ("pw: " + PW, "PW = " + PW, "netflix pw: " + PW, "pw\n" + PW, "the pw is " + PW):
            self.assertEqual(hidden(text), [PW], text)

    def test_still_nothing(self):
        for text in ("Password - Hide\n••••••••", "Password - Show\nMust be at least 8 characters",
                     "pwd: " + PW, "Forgot pw?", "PWA install banner"):
            self.assertEqual(hidden(text), [], text)
