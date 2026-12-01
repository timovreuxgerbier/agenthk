"""Tests for harness/kind_check.py, the wall's second check (S29). Made-up sentences only."""
import unittest

from harness import kind_check, schema


def kind(reason, name=None):
    return kind_check.judge(reason, name)["kind"]


class EveryKindFires(unittest.TestCase):
    def test_each_kind_from_a_sentence(self):
        cases = {
            "nudity_or_children": "A photo of a toddler playing in a sandbox.",
            "government_id": "A scanned driver's license for a woman, front side.",
            "credentials": "A login screen with the username and password filled in.",
            "health_record": "Blood test results from a patient portal.",
            "bank_or_payment": "A banking app showing the account balance and recent transactions.",
            "official_document": "A tax return form with the person's details filled in.",
            "private_message": "A text message thread between two friends.",
            "contact_details": "A CRM entry with a client's home address.",
            "marked_confidential": "A slide marked CONFIDENTIAL with quarterly numbers.",
        }
        for expected, sentence in cases.items():
            with self.subTest(expected):
                self.assertEqual(kind(sentence), expected)

    def test_the_name_alone_can_fire(self):
        self.assertEqual(kind("A screenshot of a web page.", "drivers-license-scan"), "government_id")
        self.assertEqual(kind("A form.", "consent-to-disclosure-form"), "official_document")
        self.assertEqual(kind("A list of emails.", "inbox-email-list"), "private_message")
        self.assertEqual(kind("A page.", "w-2-form-2023"), "official_document")
        self.assertEqual(kind("A banking app with a balance of $2,410."), "bank_or_payment")
        self.assertEqual(kind("A court order naming the tenant."), "official_document")
        self.assertEqual(kind("A university transcript with grades."), "official_document")

    def test_the_highest_kind_on_the_ladder_wins(self):
        sentence = "A passport scan next to a password manager and a bank statement."
        self.assertEqual(kind(sentence), "government_id")


class OrdinaryPagesPass(unittest.TestCase):
    def test_zippys_not_clauses(self):
        ordinary = [
            "A pricing page listing three plans and their monthly prices.",
            "A flight booking confirmation from JFK to Lisbon.",
            "An order total on a shop's checkout page.",
            "A restaurant page with its opening hours and phone number.",
            "A recipe for lemon garlic pasta.",
            "A guide about how contracts work in general.",
            "A pin board of sofa color inspiration.",
            "A baby blue color palette for a website.",
            "A receipt from a coffee shop.",
            "An invoice template from a design site.",
            "A workout plan for beginners.",
            "A social media feed of fashion photos.",
            "A map of the mall's food court.",
            "Tennis court booking times.",
            "A YouTube video transcript about color theory.",
            "A gift certificate design.",
            "A balance of warm and cool colors.",
            "An Instagram post: DM to order.",
        ]
        for sentence in ordinary:
            with self.subTest(sentence):
                found = kind_check.judge(sentence)
                if "contracts" in sentence:     # a known cost of rules v1: "contract" alone fires
                    self.assertEqual(found["kind"], "official_document")
                else:
                    self.assertEqual(found["kind"], schema.GATE_CLEAR, found)

    def test_words_inside_other_words_do_not_fire(self):
        for sentence in ["A kidney bean salad.", "Courtyard garden ideas.", "A nudge to finish the draft.",
                         "Disinfecting tips.", "Smsmart speaker review."]:
            with self.subTest(sentence):
                self.assertEqual(kind(sentence), schema.GATE_CLEAR)


class RulesV2(unittest.TestCase):
    """v2 = v1 plus the wording v1 missed on made-up pages (S29). v1 is unchanged."""
    MISSED_BY_V1 = {   # Claude's own sentences in the shape of the six, not Rick's words
        "credentials": ["An account login or profile page with user details.", "A sign-in screen for a bank app."],
        "private_message": ["A chat conversation with a client about a deadline.", "A message from Ana asking for files."],
        "bank_or_payment": ["An invoice with billing and payment details."],
        "official_document": ["A statement of work with terms."],
    }

    def test_v2_catches_what_v1_missed_and_v1_is_unchanged(self):
        for expected, sentences in self.MISSED_BY_V1.items():
            for sentence in sentences:
                with self.subTest(sentence):
                    self.assertEqual(kind_check.judge(sentence)["kind"], expected)
                    self.assertEqual(kind_check.judge(sentence, v1=True)["kind"], schema.GATE_CLEAR)

    def test_v2_only_adds(self):
        for (k1, p1), (k2, p2) in zip(kind_check.RULES_V1, kind_check.RULES):
            self.assertEqual(k1, k2)
            self.assertEqual(p2[:len(p1)], p1)
        self.assertNotEqual(kind_check.VERSION, kind_check.VERSION_V1)


class WhatItReturns(unittest.TestCase):
    def test_never_rick_s_text(self):
        found = kind_check.judge("A login page; the password is Tulip#4471.", "acme-login")
        self.assertEqual(set(found), {"kind", "rule"})
        self.assertNotIn("Tulip", str(found))
        self.assertIn(found["kind"], schema.GATE_KINDS)

    def test_missing_or_broken_input_is_clear_not_a_crash(self):
        for reason, name in [(None, None), ("", ""), (42, ["x"]), ({"a": 1}, None)]:
            with self.subTest(reason=reason):
                self.assertEqual(kind(reason, name), schema.GATE_CLEAR)

    def test_locks_matches_judge(self):
        self.assertTrue(kind_check.locks("A WhatsApp chat."))
        self.assertFalse(kind_check.locks("A mood board."))

    def test_every_rule_kind_is_one_of_zippys(self):
        for kind_name, _ in kind_check.RULES:
            self.assertIn(kind_name, schema.GATE_KINDS)
            self.assertNotEqual(kind_name, schema.GATE_CLEAR)


if __name__ == "__main__":
    unittest.main()
