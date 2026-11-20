"""Tests for the reader page, src/cross_reference/viz/read.html.

Two kinds:
  PageStructure  reads the file as text. Needs nothing but Python, so it always runs.
  PageLogic      runs the page's own script in Node (tests/page_tests.js) and checks what
                 its functions return. Skipped, with a message, when Node is not installed.
"""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "src" / "cross_reference" / "viz" / "read.html"
PAGE_TESTS = Path(__file__).with_name("page_tests.js")


class PageStructure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")
        scripts = re.findall(r"<script>(.*?)</script>", cls.html, flags=re.S)
        cls.script = scripts[0] if scripts else ""

    def test_one_script_and_no_outside_files(self):
        """The page is one file: it must work with nothing but the API behind it."""
        self.assertEqual(len(re.findall(r"<script\b", self.html)), 1)
        self.assertEqual(re.findall(r"<script[^>]+src=", self.html), [])
        self.assertEqual(re.findall(r"<link[^>]+rel=[\"']stylesheet", self.html), [])

    def test_every_element_the_script_asks_for_exists(self):
        """$('results') with no element of that id fails only when that line runs, in front of a reader."""
        asked = set(re.findall(r"\$\('([A-Za-z0-9_-]+)'\)", self.script))
        defined = set(re.findall(r"\bid=\"([A-Za-z0-9_-]+)\"", self.html))
        self.assertGreater(len(asked), 10)
        self.assertEqual(sorted(asked - defined), [])

    def test_no_id_is_written_twice_in_the_page_itself(self):
        body = self.html.split("<script>")[0]
        ids = re.findall(r"\bid=\"([A-Za-z0-9_-]+)\"", body)
        self.assertEqual(sorted(i for i in set(ids) if ids.count(i) > 1), [])

    def test_every_api_address_the_page_uses_is_served(self):
        """The page and the server are changed in different files; this catches one drifting from the other."""
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from src.cross_reference.api import server
        served = {route.path.split("{")[0].rstrip("/") for route in server.app.routes}
        used = set(re.findall(r"[`'](/api/[a-z-]+(?:/[a-z-]+)?)", self.script))
        self.assertGreater(len(used), 5)
        missing = sorted(u for u in used if not any(u == s or u.startswith(s + "/") or s.startswith(u + "/") or s == u
                                                    for s in served))
        self.assertEqual(missing, [])

    def test_every_group_the_rules_can_return_has_a_title(self):
        """A group with no title is shown under its code name ("cited")."""
        from src.cross_reference.api import focus
        titles = re.search(r"const GROUP_TITLE = \{(.*?)\};", self.script, flags=re.S).group(1)
        titled = set(re.findall(r"(\w+):'", titles))
        groups = {name for quota in focus.QUOTAS.values() for name, _ in quota}
        self.assertEqual(sorted(groups - titled), [])

    def test_the_picture_is_drawn_in_the_frame_the_page_gives_it(self):
        """The frame is written in the HTML and the drawing size in the script: they must agree,
        or everything is drawn off-centre and the labels on one side are cut."""
        frame = re.search(r'<svg id="graph" viewBox="0 0 (\d+) (\d+)"', self.html)
        drawn = re.search(r"const W = (\d+), H = (\d+), cx = W / 2", self.script)
        self.assertIsNotNone(frame)
        self.assertIsNotNone(drawn)
        self.assertEqual(frame.groups(), drawn.groups())

    def test_nothing_is_left_for_the_console(self):
        self.assertEqual(re.findall(r"\bconsole\.log\(|\bdebugger\b|\balert\(", self.script), [])


class PageLogic(unittest.TestCase):
    def test_page_logic_in_node(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed, so the page's own functions were not run. "
                          "Install it from nodejs.org to run tests/page_tests.js.")
        done = subprocess.run([node, str(PAGE_TESTS)], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=120)
        self.assertEqual(done.returncode, 0, "\n" + done.stdout[-3000:] + done.stderr[-2000:])
        self.assertRegex(done.stdout, r"\d+ of \d+ page tests passed")


if __name__ == "__main__":
    unittest.main()
