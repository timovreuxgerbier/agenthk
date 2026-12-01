# dev/layouts_v4.py — S26 TEST ONLY: the pages that judge rules v4 (D71's one fix). Written after v4 was
# frozen (commit 5c638d4). Every page of dev/layouts_cases.py again on a NEW seed (fresh values, the
# same layouts, Sphinx's five included), plus pages for what v4 changed: a label with only Hide/Show
# after a separator, and "pw" (Sphinx's notes). Limit, stated: the same person wrote v4 and these pages.
import random

from dev import layouts_cases
from dev.fakes import password

SEED = 1201


def _extra(r):
    p = [password(r) for _ in range(5)]
    job = [
        ("v4 - manager, bar", ("app", "LastPass"), p[0],
         [("h", "Etsy"), ("muted", "Username"), ("p", "jordan@reyes.studio"), ("muted", "Password | Show"),
          ("mono", p[0]), ("muted", "URL"), ("p", "etsy.com")]),
        ("v4 - manager, dash", ("app", "Keeper"), p[1],
         [("h", "Dropbox"), ("muted", "Password – Hide"), ("mono", p[1]), ("muted", "Notes"), ("p", "studio account")]),
        ("v4 - pw same line", ("app", "Notes"), p[2],
         [("h", "streaming"), ("p", "netflix pw: " + p[2]), ("p", "shared with mom")]),
        ("v4 - pw above", ("app", "Notes"), p[3],
         [("h", "bank"), ("p", "jordan.reyes@gmail.com"), ("p", "pw"), ("p", p[3])]),
        ("v4 - pw sentence", ("app", "Messages"), p[4],
         [("chat", "them", "the pw is " + p[4]), ("chat", "me", "got it, thanks")]),
    ]
    headings = [("v4 - pw mentioned", ("app", "Reminders"),
                 [("h", "To do"), ("p", "reset pw for the bank"), ("p", "call Dana re: pw manager"),
                  ("p", "PWA banner on the site")])]
    return job, headings


def build():
    pages = layouts_cases.build(seed=SEED)
    job, headings = _extra(random.Random(SEED + 2))
    pages += [layouts_cases._page(t, c, s, p, "job") for t, c, s, p in job]
    pages += [layouts_cases._page(t, c, "", p, "heading") for t, c, p in headings]
    for n, page in enumerate(pages, start=1):
        page["file_name"] = "layout " + str(n).zfill(2) + ".png"
    return pages
