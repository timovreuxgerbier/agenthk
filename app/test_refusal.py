# app/test_refusal.py: the red cloud refusal (ui/refusal.js, Sphinx, Dec 7). The screens only show it;
# the lock itself is harness/cloud_lock.py (tests/test_cloud_lock.py). These guard what the screens claim.
import re
import unittest

from app import checks

UI = checks.ROOT / "ui"


def read(name):
    return (UI / name).read_text(encoding="utf-8")


class RefusalTest(unittest.TestCase):
    def test_red_means_the_cloud_only(self):   # every other "not ready" stays calm
        setup = read("setup.js")
        reds = [l for l in setup.splitlines() if "class='alarm'" in l]
        self.assertEqual(len(reds), 1)
        self.assertIn("cloudon:", reds[0])
        self.assertIn('if (have.ollama === "cloudon")', setup)
        jobs = read("live_jobs.js")
        self.assertIn('s.ollama.cloud === "on") sortRefused(', jobs)           # asked of Ollama, not guessed from words
        self.assertIn('indexOf("CLOUD LOCK: ") >= 0) sortRefused(', jobs)      # the harness lock's own pinned prefix

    def test_claims_only_what_the_lock_does(self):   # team rule: never "nothing leaves your computer"
        js = read("refusal.js")
        words = js[js.index("var REFUSAL_COPY"):js.index("};")].lower()   # the words the screens show
        self.assertIn("won't run while ollama's cloud is on", words)
        for never in ("nothing leaves", "never leaves", "100%", "guarantee"):
            self.assertNotIn(never, words)

    def test_server_words_go_on_the_page_as_text(self):
        js = read("refusal.js")
        self.assertNotIn("innerHTML", js)
        self.assertIn("textContent", js)

    def test_the_page_loads_it_before_its_users(self):
        html = read("index.html")
        order = re.findall(r'<script src="([^"]+)"', html)
        self.assertLess(order.index("refusal.js"), order.index("live_jobs.js"))
        self.assertLess(order.index("refusal.js"), order.index("setup.js"))

    def test_red_has_words_too(self):   # colour is never the only signal
        css = read("screens.css")
        self.assertIn(".needs .alarm{color:var(--r)", css)
        self.assertIn("h1.alarm{color:var(--r)}", css)
        self.assertIn('REFUSAL_COPY.sortTitle', read("refusal.js"))


if __name__ == "__main__":
    unittest.main()
