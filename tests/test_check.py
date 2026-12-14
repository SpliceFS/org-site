"""Tests of scripts/check.py: what it finds in a finished page."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check  # noqa: E402  (the path above must be set first)


class TestCheck(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.site = Path(folder.name)
        (self.site / "there.png").write_bytes(b"")
        patch = mock.patch.object(check, "SITE", self.site)
        patch.start()
        self.addCleanup(patch.stop)

    def problems(self, text):
        page = self.site / "index.html"
        page.write_text(text, encoding="utf-8")
        return check.check(page)

    def test_files_that_exist_are_accepted(self):
        text = '<a href="/">a</a><img src="/there.png" alt=""><style>p { src: url(/there.png); }</style>'
        self.assertEqual(self.problems(text), [])

    def test_a_link_to_nothing_is_found(self):
        self.assertEqual(self.problems('<a href="/gone/">a</a>'), ["link /gone/ leads to nothing"])

    def test_a_picture_that_does_not_exist_is_found(self):
        self.assertEqual(self.problems('<img src="/gone.png" alt="">'), ["link /gone.png leads to nothing"])

    def test_a_file_named_by_a_style_rule_that_does_not_exist_is_found(self):
        self.assertEqual(
            self.problems("<style>p { src: url(/gone.woff2) format('woff2'); }</style>"),
            ["link /gone.woff2 leads to nothing"],
        )


if __name__ == "__main__":
    unittest.main()
