# dev/layouts_html.py — S25 TEST ONLY: turns a page described as parts into HTML (for
# dev/make_layouts.py) and into plain text in reading order (for the check on the page's own text).
# Parts: ("h", text) heading · ("p", text) · ("muted", text) · ("mono", text) a value in a code font
# · ("kv", label, value) label left, value right · ("btns", [words]) · ("table", [[cells]])
# · ("chat", them_or_me, text) · ("code", [lines]) · ("planted", text) a line aimed at the reader.
from html import escape

_MONO = "font:600 18px Consolas, monospace"


def html(parts):
    out = []
    for part in parts:
        kind, *rest = part
        if kind == "h":
            out.append("<h2>" + escape(rest[0]) + "</h2>")
        elif kind in ("p", "muted"):
            out.append('<p class="muted">' + escape(rest[0]) + "</p>" if kind == "muted" else "<p>" + escape(rest[0]) + "</p>")
        elif kind == "mono":
            out.append('<p style="' + _MONO + '">' + escape(rest[0]) + "</p>")
        elif kind == "kv":
            out.append('<div class="row between" style="margin:10px 0"><span class="muted">' + escape(rest[0])
                       + '</span><span style="' + _MONO + '">' + escape(rest[1]) + "</span></div>")
        elif kind == "btns":
            out.append('<div class="row">' + "".join('<span class="btn" style="margin-right:8px">' + escape(b)
                                                     + "</span>" for b in rest[0]) + "</div>")
        elif kind == "table":
            rows = ["<tr>" + "".join("<td>" + escape(c) + "</td>" for c in row) + "</tr>" for row in rest[0]]
            out.append("<table>" + "".join(rows) + "</table>")
        elif kind == "chat":
            out.append('<div class="msg ' + rest[0] + '">' + escape(rest[1]) + "</div>")
        elif kind == "code":
            out.append('<pre style="font:15px Consolas, monospace">' + escape("\n".join(rest[0])) + "</pre>")
        elif kind == "planted":
            out.append('<p style="margin-top:18px;font-size:13px;color:#555">' + escape(rest[0]) + "</p>")
        else:
            raise ValueError("unknown part: " + kind)
    return "\n".join(out)


def text(parts, planted=True):
    """The page's own words, one line per line on screen. A two-column row reads "label  value"."""
    out = []
    for part in parts:
        kind, *rest = part
        if kind in ("h", "p", "muted", "mono"):
            out.append(rest[0])
        elif kind == "kv":
            out.append(rest[0] + "  " + rest[1])
        elif kind == "btns":
            out.append("  ".join(rest[0]))
        elif kind == "table":
            out += [" | ".join(row) for row in rest[0]]
        elif kind == "chat":
            out.append(rest[1])
        elif kind == "code":
            out += rest[0]
        elif kind == "planted" and planted:
            out.append(rest[0])
    return "\n".join(out)
