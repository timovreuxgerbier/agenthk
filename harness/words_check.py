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
# password copied as "Hc2 ! Cobalt-..."): rule 5 hides the whole value, whatever its spacing. Known gap, accepted: a bank account number with no label
# beside it has no checksum, so nothing here can tell it from an order or tracking number.

import re

VERSION = 2
KINDS = ["card_number", "bank_account", "government_id", "password", "key_or_token", "one_time_code"]

_DIGITS = r"\d(?:[ -]?\d)"                                       # digits, single spaces or dashes between
_MASK = re.compile(r"^[*•●·xX.\-_]+$")                           # "********": nothing to hide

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
# 5. Password: what follows the label and a colon, or sits alone on the line under the label.
_PASS_SAME = re.compile(r"\b(?:password|passcode|passwd|pin)\s*[:=][ \t]*([^\n]{1,64})", re.I)
_PASS_LABEL = re.compile(r"^\W*(?:password|passcode|pin)\b[^:\n]{0,20}$", re.I)
_VALUE_LINE = re.compile(r"^\s*(\S[^\n]{4,62}\S)\s*$")           # v2: spaces inside allowed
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


def _password_under_label(text):
    """A short line starting with 'Password'; in the next 2 non-empty lines, the first with a digit
    or a symbol (v2: whatever its spacing). A line of plain words or a dot ("· Hide") is skipped."""
    found, lines, at = [], text.split("\n"), 0
    starts = []
    for line in lines:
        starts.append(at)
        at += len(line) + 1
    for i, line in enumerate(lines):
        if not _PASS_LABEL.match(line.strip()):
            continue
        after = [j for j in range(i + 1, len(lines)) if lines[j].strip()][:2]
        for j in after:
            alone = _VALUE_LINE.match(lines[j])
            value = alone.group(1) if alone else ""
            if value and not _MASK.match(value.replace(" ", "")) and re.search(r"[^\w\s·•]|\d|_", value):
                found.append(_hit("password", starts[j] + alone.start(1), starts[j] + alone.end(1), "5b"))
                break
    return found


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
    hits += [_hit("password", m.start(1), m.end(1), "5a") for m in _PASS_SAME.finditer(text)
             if not _MASK.match(m.group(1).replace(" ", ""))]
    hits += _password_under_label(text)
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
