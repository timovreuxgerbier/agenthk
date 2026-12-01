# harness/words_password.py — rule 5 of the words check (passwords). Rules v3 (S25, Nov 28), v4 (S26).
# Plain code, no model, no files. Called by harness/words_check.find(). Its hits hold no text.
# v3: v2 was measured on one layout only. D69: hide what is found and say so. D70: unsure under a real
# label, hide. A LABEL is password, passcode, passwd, pw (v4) or PIN, with at most two words before it
# (Wi-Fi, New, Master), nothing after it but Hide/Show/Copy, on a line that is not a question or a
# sentence ("Password manager", "Pin to taskbar", "Forgot your password?" are not labels).
# v4 (S26, after run 20261129-174648 failed line 1 by 4; frozen before its pages): "Password - Hide" (a
# model's copy of "Password · Hide") is a label alone; "pw" is a label word (Sphinx's notes used it).
# The job, agreed with Sphinx. 5a: label and value on one line (":" "=" " - " a bar, a tab, two spaces; one
# space if the value starts with a digit or symbol; db_password=...). 5b: label alone, value within 3 lines.
# 5c: "the password is ...". Never hidden: a mask, help text. Known gaps: "Password sunshine" (one space,
# a plain word); a column heading Password; no label word near it (a password under an email).
import re
_WORD = r"(?:password|passcode|passwd|pw|pin)"
_STOP = {"forgot", "forgotten", "reset", "change", "changed", "update", "updated", "manage", "save",
         "saved", "show", "hide", "view", "copy", "generate", "generated", "strong", "weak", "create",
         "choose", "remember", "recover", "lost", "wrong", "incorrect", "invalid", "no", "the", "a"}
_NOT_VALUE = {"the", "a", "an", "not", "still", "too", "same", "now", "also", "on", "in", "at", "for",
              "very", "so", "just", "required", "incorrect", "wrong", "invalid", "correct", "weak",
              "strong", "expired", "changed", "saved", "reset", "hidden", "set", "my", "your", "below",
              "above", "here", "there", "attached", "different", "case-sensitive", "sent", "what"}
_BUTTONS = {"change", "edit", "manage", "update", "reset", "add", "set up", "on", "off", "not set", "none"}
_UI = r"(?:[·•()\[\]]|\b(?:hide|show|reveal|copy)\b|👁️?)"
_UI_TAIL = re.compile(r"(?:\s*" + _UI + r")*", re.I)
_UI_ONLY = re.compile(r"^(?:[\s|*_\-]|" + _UI + r")*$", re.I)
_LEAD = re.compile(r"[\s>#*_•·●|\-]*(?:\d+[.)]\s+)?[*_]*")
_LABEL = re.compile(r"(?P<mods>(?:[\w'’.\-]+\s+){0,2}?)(?P<word>" + _WORD + r")\b(?P<rest>.*)$", re.I)
_SEP = re.compile(r"(?:\s*[:=]|\s+[-–—→]|\s*\||\t|\s{2,})\s*")
_GLUED = re.compile(r"(?<![\w.\-])(?:[A-Za-z0-9]+[_.\-])*" + _WORD + r"[\"']?\s*[:=]\s*", re.I)
_FIELD = re.compile(r"^[A-Za-z][\w '’\-]{0,23}:\s")
_SENTENCE = re.compile(r"\b" + _WORD + r"\s+(?:is|was)\s+:?\s*(?P<v>[^\n]*?)(?=[,;.]\s|[.,;?]?[ \t]*$)",
                       re.I | re.M)
_MASK = re.compile(r"^[*•●·∙◦xX.\-_]+$")
_HELP = re.compile(r"\b(?:characters?|digits?|letters?|symbols?|numbers?|required|at least|minimum|"
                   r"maximum|must|should|expires?|expired|incorrect|invalid|wrong|strength|reset|changed|"
                   r"updated|saved|copied|forgot|hint|match(?:es)?|set up|sign in|log in|create|choose)\b",
                   re.I)


def _not_a_value(value):
    """A mask, help text, or nothing: never hidden."""
    bare = re.sub(_UI, "", value, flags=re.I).replace(" ", "")
    return not bare or bool(_MASK.match(bare)) or (len(value.split()) >= 2 and bool(_HELP.search(value)))


def _trim(line, s, e):
    while s < e and line[s] in " \t\"'*_":
        s += 1
    while e > s and line[e - 1] in " \t*_|,;\"'}":
        e -= 1
    return s, e


def _judge(line, s, e):
    s, e = _trim(line, s, e)
    return ("skip", None) if _not_a_value(line[s:e]) else ("value", (s, e))


def parse(line):
    """What a line is, read from its start: ("label", None), ("value", (start, end)), ("skip", None)
    for a mask or help text after a label, or None when the line is not a password label at all."""
    m = _LABEL.match(line, _LEAD.match(line).end())
    if not m or {w.lower() for w in m.group("mods").split()} & _STOP:
        return None
    at = m.start("rest")
    at += _UI_TAIL.match(line, at).end() - at
    rest = line[at:]
    sep = _SEP.match(rest)
    if sep:
        s = at + sep.end()
        bar = line.find("|", s) if "|" in sep.group(0) else -1
        e = bar if bar >= 0 else len(line)
        value = line[s:e]
        if not re.sub(_UI, "", value, flags=re.I).strip(" \t*_|-–—"):
            return ("label", None)                       # v4: "Password - Hide" is a label alone
        return _judge(line, s, e)
    if line.rstrip(" \t*_").endswith(("?", "!", ".")):
        return None
    if not rest.strip(" \t*_"):
        return ("label", None)
    first = rest.split()[0].rstrip(":,.;") if rest.startswith(" ") else ""
    if first and re.search(r"[^\w]|\d|_", first):
        return _judge(line, at, len(line))
    return None


def _hit(start, end, rule):
    return {"kind": "password", "start": start, "end": end, "rule": rule}


def _same_line(line, base):
    found = []
    for m in _GLUED.finditer(line):
        s = m.end()
        quote = line[s] if line[s:s + 1] in ("\"", "'") else ""
        e = line.find(quote, s + 1) if quote else -1
        what = _judge(line, s, e if e >= 0 else len(line))
        if what[0] == "value":
            found.append(_hit(base + what[1][0], base + what[1][1], "5a"))
    what = parse(line)
    if what and what[0] == "value":
        found.append(_hit(base + what[1][0], base + what[1][1], "5a"))
    if line.count("|") >= 2:
        cells = list(re.finditer(r"[^|]+", line))
        for cell, after in zip(cells, cells[1:]):
            if parse(cell.group(0)) == ("label", None):
                what = _judge(line, after.start(), after.end())
                if what[0] == "value":
                    found.append(_hit(base + what[1][0], base + what[1][1], "5a"))
    return found


def _under(lines, starts, i):
    """D70: after a label alone, hide the first line that isn't Hide/Show/Copy, within 3 lines.
    A mask, help text, another label or a "Field: ..." line means there is nothing to hide."""
    seen = 0
    for j in range(i + 1, len(lines)):
        line = lines[j]
        if not line.strip():
            continue
        seen += 1
        if seen > 3:
            return []
        if _MASK.match(line.replace(" ", "")) or line.strip().lower() in _BUTTONS:
            return []                                    # masked, or a settings button: nothing shown
        if _UI_ONLY.match(line):
            continue
        if _not_a_value(line) or parse(line) is not None or _GLUED.search(line) or _FIELD.match(line.strip()):
            return []
        s, e = _trim(line, _LEAD.match(line).end(), len(line))
        return [_hit(starts[j] + s, starts[j] + e, "5b")] if s < e else []
    return []


def find(text):
    """Every password this rule hides, as hits with kind, start, end and rule: never the text."""
    lines, starts, hits = text.split("\n"), [0], []
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    for i, line in enumerate(lines):
        hits += _same_line(line, starts[i])
        if parse(line) == ("label", None):
            hits += _under(lines, starts, i)
    for m in _SENTENCE.finditer(text):
        value = m.group("v")
        first = (value.split() or [""])[0].lower().strip("\"'")
        if first and first not in _NOT_VALUE and not _not_a_value(value):
            s, e = _trim(text, m.start("v"), m.end("v"))
            hits.append(_hit(s, e, "5c"))
    return hits
