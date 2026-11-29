# harness/words_check.py — S24, convert-to-text part 1 (D59-D62). Lane: Sphinx.
# A check on WORDS, before Shyft writes them anywhere (a note, a name, a description).
# Plain code: no model, no network, no files. Text goes in; what it found comes out as
# (kind, start, end, rule): never the thing itself, so no report or log can leak it.
# hide() replaces what it found with "[hidden: kind]".
#
# What it stops (D61, the ladder: what can't be changed, or opens an account): card numbers,
# bank account and routing numbers, government ID numbers, passwords, keys and tokens,
# one-time codes. What it lets through by design: phone numbers, addresses, names, private
# messages, health records (no shape to find). A pass means "none of these shapes", never
# "nothing private".
#
# Rules version 1, written Nov 28 before any run (S24 brief). A rule changed after a run is
# a new version and says so. Version 2 (Nov 28, after run 20261128-144941 failed by one
# password copied as "Hc2 ! Cobalt-..."): rule 5 hides the whole value, whatever its spacing.
# Version 3 (S25, Nov 28, frozen before any run): rule 5 moves to harness/words_password.py and
# is rebuilt for more layouts both ways (D69, D70). Version 4 (S26, Nov 29, after run
# 20261129-174648 failed by 4): rule 5 only, in harness/words_password.py. Rules 1-4, 6 and 7 are unchanged, and were
# measured on one layout each (a known limit). Known gap, accepted: a bank account number with
# no label beside it has no checksum, so nothing here can tell it from an order or tracking number.

import re

from harness import words_password

VERSION = 4
KINDS = ["card_number", "bank_account", "government_id", "password", "key_or_token", "one_time_code"]

_DIGITS = r"\d(?:[ -]?\d)"                                       # digits, single spaces or dashes between

# 1. Card number: 13 to 19 digits that pass the card checksum (Luhn).
_CARD = re.compile(r"(?<![\d-])" + _DIGITS + r"{12,18}(?![\d])")
# 2. International bank account number: passes its own checksum (mod 97).
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}\b")
# 3. Bank account or routing number: 6 or more digits right after a bank label.
_BANK = re.compile(r"\b(?:account|acct|a/c|routing|aba|sort code|bsb|iban)"
                   r"(?:\s*(?:number|no\.?|num|#))?\s*[:#]?\s*(" + _DIGITS + r"{5,})(?!\d)", re.I)
# 4. Government ID: the US Social Security shape, or a code right after an ID label.
_SSN = re.compile(r"(?<![\d-])(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\d-])")
_ID = re.compile(r"\b(?:ssn|social security(?: number| no\.?)?|passport(?: number| no\.?| #)?|"
                 r"driver'?s?\s+licen[cs]e(?: number| no\.?| #)?|licen[cs]e (?:number|no\.?|#)|"
                 r"national id(?: number)?|tax id|itin|ein)\s*[:#]?\s*"
                 r"((?=[A-Z0-9-]*\d)[A-Z0-9][A-Z0-9-]{3,18}[A-Z0-9])(?![A-Z0-9])", re.I)   # no spaces: one code
# 5. Password: harness/words_password.py (v3).
# 6. Key or token: the prefixes services put on their keys, or a long code after a key label.
_KEY_PREFIX = re.compile(r"(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{16,}|(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{10,}|"
                         r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|"
                         r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|glpat-[A-Za-z0-9_-]{20,}|"
                         r"-----BEGIN [A-Z ]*PRIVATE KEY-----)")
_KEY_LABEL = re.compile(r"\b(?:api[ _-]?key|secret(?:[ _-]?key)?|client[ _-]?secret|access[ _-]?token|"
                        r"auth[ _-]?token|bearer|token)\s*[:=]?\s*[\"']?((?=[A-Za-z0-9_\-./+=]*\d)"
                        r"[A-Za-z0-9_\-./+=]{16,})", re.I)
# 7. One-time code: 4 to 8 digits right after a code label.
_OTP = re.compile(r"\b(?:(?:verification|security|one[- ]time|login|sign[- ]in|two[- ]factor|2fa|"
                  r"auth(?:entication)?)\s+(?:code|passcode|pin)|2fa|otp)\b(?:\s+is)?\s*[:#]?\s*"
                  r"(" + _DIGITS + r"{3,7})(?!\d)", re.I)


def _luhn(number):
    total = 0
    for n, ch in enumerate(reversed(number)):
        d = int(ch)
        if n % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def _iban_ok(code):
    code = code.replace(" ", "")
    moved = code[4:] + code[:4]
    return int("".join(str(int(ch, 36)) for ch in moved)) % 97 == 1


def _hit(kind, start, end, rule):
    return {"kind": kind, "start": start, "end": end, "rule": rule}


def find(text):
    """Everything this check stops, as [{"kind", "start", "end", "rule"}], in text order.
    Overlaps are merged into the first finding. Never contains the text it found."""
    if not isinstance(text, str) or not text:
        return []
    hits = []
    for m in _CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and len(set(digits)) > 1 and _luhn(digits):
            hits.append(_hit("card_number", m.start(), m.end(), "1"))
    hits += [_hit("bank_account", m.start(), m.end(), "2") for m in _IBAN.finditer(text) if _iban_ok(m.group(0))]
    hits += [_hit("bank_account", m.start(1), m.end(1), "3") for m in _BANK.finditer(text)]
    hits += [_hit("government_id", m.start(), m.end(), "4a") for m in _SSN.finditer(text)]
    hits += [_hit("government_id", m.start(1), m.end(1), "4b") for m in _ID.finditer(text)]
    hits += words_password.find(text)
    hits += [_hit("key_or_token", m.start(), m.end(), "6a") for m in _KEY_PREFIX.finditer(text)]
    hits += [_hit("key_or_token", m.start(1), m.end(1), "6b") for m in _KEY_LABEL.finditer(text)]
    hits += [_hit("one_time_code", m.start(1), m.end(1), "7") for m in _OTP.finditer(text)]
    merged = []
    for h in sorted(hits, key=lambda h: (h["start"], -h["end"])):
        if merged and h["start"] < merged[-1]["end"]:
            merged[-1]["end"] = max(merged[-1]["end"], h["end"])
            continue
        merged.append(h)
    return merged


def hide(text, findings=None):
    """The text with everything found replaced by "[hidden: kind]"."""
    findings = find(text) if findings is None else findings
    for h in sorted(findings, key=lambda h: h["start"], reverse=True):
        text = text[:h["start"]] + "[hidden: " + h["kind"] + "]" + text[h["end"]:]
    return text


def counts(findings):
    """{kind: how many}, for reports: kinds and numbers only."""
    out = {}
    for h in findings:
        out[h["kind"]] = out.get(h["kind"], 0) + 1
    return out
