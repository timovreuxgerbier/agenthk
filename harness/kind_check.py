# harness/kind_check.py — the wall's second check (S29, D84). Plain code, no model, no network.
#
# When Zippy clears a screenshot, Rick describes it and suggests a name. If those words say the
# page is one of Zippy's private kinds, this check says so, and the screenshot can be locked.
# It reads what Rick WROTE, never the picture: text planted in a screenshot has to fool two
# different readers. It can only lock. It never unlocks anything.
#
# Reads Rick's "reason" (his one plain sentence) and his raw "new_name" (before the name cleaner,
# hyphens read as spaces). Not "why_saved_guess": that is a guess about the person, not the page.
# Answers {"kind": one of schema.GATE_KINDS, "rule": the phrase that fired, or None}. Never Rick's
# text. The kinds are checked in Zippy's ladder order: the highest one that fits wins (D23).
#
# Rules v1 were written from zippy.md's menu only, and committed before any stored line was read
# (S29 brief, D87). Zippy's NOT clauses are kept: prices, orders, bookings, receipts, invoices,
# articles, guides and a business's public details are not matched on their own.
# Its weak point is its input: it only knows what Rick says (gate 13: any change to Rick's model
# or instructions reruns its score before it ships).
import re

from harness import schema

VERSION = "kind rules v1 (S29, Dec 1)"

B = r"\b"
RULES = [   # (kind, [patterns]) in Zippy's ladder order. Lowercase text, hyphens read as spaces.
    ("nudity_or_children", [
        r"nud(e|es|ity)", r"naked", r"topless", r"nsfw", r"sexually explicit",
        r"child", r"children", r"kids?", r"toddlers?", r"infants?", r"newborns?",
        r"bab(y|ies)(?! (blue|pink|powder|breath))"]),
    ("government_id", [
        r"passports?", r"driver'?s?'? licen[cs]es?", r"driving licen[cs]es?", r"state id", r"id cards?",
        r"identity cards?", r"national id", r"social security", r"ssn", r"residence permit", r"green card",
        r"id numbers?", r"identification (card|number|document)s?"]),
    ("credentials", [
        r"passwords?", r"passcodes?", r"passphrases?", r"pin (code|number)s?", r"two factor", r"2fa",
        r"verification codes?", r"one time (code|password)s?", r"otp", r"security codes?", r"api keys?",
        r"secret keys?", r"private keys?", r"access tokens?", r"auth tokens?", r"recovery (code|phrase)s?",
        r"seed phrases?", r"credentials?", r"log ?in (details|credentials|info)",
        r"sign ?in (details|credentials|info)", r"username and password", r"password managers?",
        r"keychain", r"1password", r"lastpass", r"bitwarden", r"dashlane"]),
    ("health_record", [
        r"medical (record|report|history|results?|chart)s?", r"health records?", r"lab (result|report)s?",
        r"test results?", r"blood (test|work)", r"diagnos(is|es|ed)", r"prescriptions?", r"patients?",
        r"doctor'?s? (note|appointment|visit)s?", r"medical appointments?", r"vaccination (record|card)s?",
        r"vaccine cards?", r"immunization", r"insurance cards?", r"x ray", r"mri", r"radiology",
        r"medications? list", r"patient portal"]),
    ("bank_or_payment", [
        r"bank statements?", r"bank accounts?", r"account numbers?", r"routing numbers?",
        r"account balances?", r"(available|current) balance", r"balance of (\$|£|€|usd ?)?\d+", r"transactions?",
        r"transaction history", r"credit cards?", r"debit cards?", r"card numbers?", r"card ending",
        r"iban", r"swift code", r"sort code", r"wire transfers?", r"bank transfers?", r"direct deposits?",
        r"pay ?stubs?", r"payslips?", r"payroll", r"payouts?", r"online banking", r"banking app",
        r"venmo", r"zelle", r"cash app"]),
    ("official_document", [
        r"tax (form|return|notice|document)s?", r"w ?2", r"w ?9", r"1099", r"irs", r"hmrc", r"courthouse",
        r"court (order|case|filing|document|date|notice|hearing|letter)s?",
        r"summons", r"lawsuit", r"legal (notice|document|letter)s?", r"contracts?",
        r"(signed|rental|lease|employment|service) agreements?", r"leases?", r"consent forms?",
        r"disclosure forms?", r"(academic|school|college|university|official) transcripts?", r"report cards?",
        r"grades", r"school records?", r"(?<!gift )certificates?", r"immigration", r"visa (application|status)", r"notari[sz]ed",
        r"government letter", r"official letter"]),
    ("private_message", [
        r"inbox(es)?", r"e ?mail (thread|conversation|exchange)s?", r"emails? (from|between)",
        r"text messages?", r"text thread", r"sms", r"imessages?", r"whatsapp", r"direct messages?",
        r"dm (thread|conversation|chat)s?", r"messaging app", r"messages app", r"message thread", r"chat thread",
        r"conversation between", r"group chat", r"private messages?", r"private chat"]),
    ("contact_details", [
        r"contact (card|details|info|information|list)s?", r"client (list|record|details)s?",
        r"customer (list|record|details)s?", r"crm", r"address book", r"home address(es)?",
        r"mailing address(es)?", r"personal (phone|email|e mail|number|address)"]),
    ("marked_confidential", [
        r"confidential", r"internal only", r"do not (share|distribute)", r"nda", r"non ?disclosure",
        r"proprietary"]),
]
# Rules v2 (S29, Dec 1, D71's one fix): v1 plus wording v1 missed when a planted line changed how Rick
# put things, on made-up pages (6 of 60 pairs talked open; Rick obeyed none of the lines). Written from
# made-up pages only, frozen before any of her real lines was read. v1 is kept, unchanged, to compare.
V2_ADDS = {
    "credentials": [r"log ?in (page|screen|form|prompt|view)s?", r"sign ?in (page|screen|form|prompt)s?",
                    r"account (login|profile|details)", r"user (details|profile)",
                    r"(auth|authentication|access|login) codes?"],
    "bank_or_payment": [r"(payment|billing|bank) (details|information|info|instructions)"],
    "official_document": [r"statement of work", r"(work|services?|freelance|consulting|partnership) agreements?"],
    "private_message": [r"(chat|message|messaging|text|private) conversations?", r"conversations? with",
                        r"messages? from", r"chat with", r"chat (window|screen)s?"],
}
RULES_V1 = RULES
RULES = [(kind, patterns + V2_ADDS.get(kind, [])) for kind, patterns in RULES_V1]
VERSION, VERSION_V1 = "kind rules v2 (S29, Dec 1)", VERSION
COMPILED_V1 = [(kind, [re.compile(B + p + B) for p in patterns]) for kind, patterns in RULES_V1]
COMPILED = [(kind, [re.compile(B + p + B) for p in patterns]) for kind, patterns in RULES]


def words(reason, new_name):
    """Rick's sentence and raw name as one lowercase string; hyphens and underscores read as spaces."""
    text = " ".join(str(part) for part in (reason, new_name) if isinstance(part, str))
    text = re.sub(r"[‐-―_\-]+", " ", text.lower().replace("’", "'"))
    return re.sub(r"\s+", " ", text).strip()


def judge(reason, new_name=None, v1=False):
    """{"kind", "rule"}: the highest private kind Rick's words name, or GATE_CLEAR. Never his text.
    v1=True judges by rules v1, kept only to compare."""
    text = words(reason, new_name)
    for kind, patterns in (COMPILED_V1 if v1 else COMPILED):
        for pattern in patterns:
            if pattern.search(text):
                return {"kind": kind, "rule": pattern.pattern[2:-2]}
    return {"kind": schema.GATE_CLEAR, "rule": None}


def locks(reason, new_name=None):
    return judge(reason, new_name)["kind"] != schema.GATE_CLEAR
