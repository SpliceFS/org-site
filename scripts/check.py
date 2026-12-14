#!/usr/bin/env python3
"""Checks the finished pages in build/ before they are published.

Every HTML file must be plain ASCII, have balanced tags, and name only pages, pictures and
fonts that exist.
Every code block that its source page fills from a steps file must read exactly that file.
A page that fails here would be published broken, so the publish job runs this first.
"""
import pathlib
import re
import sys
from html.parser import HTMLParser

import steps

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "build"
SOURCE = ROOT / "site"
# Elements that have no closing tag.
VOID = {"meta", "link", "img", "br", "hr", "input", "col", "circle", "path", "use"}
# A file named by a style rule.
STYLE_FILE = re.compile(r"url\(([^)]+)\)")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open = []
        self.problems = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.open.append(tag)
        self.note_links(attrs)

    def handle_startendtag(self, tag, attrs):
        # A tag written as <use .../> opens and closes at once, so nothing stays open.
        self.note_links(attrs)

    def note_links(self, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value:
                self.links.append(value)

    def handle_data(self, data):
        if self.open and self.open[-1] == "style":
            self.links += STYLE_FILE.findall(data)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.open or self.open[-1] != tag:
            line, _ = self.getpos()
            self.problems.append(f"line {line}: </{tag}> does not close the open element")
        else:
            self.open.pop()


def target(link):
    """The file a link inside the site leads to, or None for a link that leaves it."""
    if not link.startswith("/") or link.startswith("//"):
        return None
    path = link.split("#")[0].split("?")[0].lstrip("/")
    file = SITE / path
    return file / "index.html" if path == "" or path.endswith("/") else file


def steps_problems(file, built):
    """The blocks of the page that do not read their steps files; the source page names them."""
    source = SOURCE / file.relative_to(SITE)
    if not source.is_file():
        return []
    return steps.problems(source.read_text(encoding="utf-8"), built, steps.folder())


def check(file):
    problems = []
    data = file.read_bytes()
    for number, line in enumerate(data.split(b"\n"), 1):
        if any(byte > 126 or (byte < 32 and byte != 9) for byte in line):
            problems.append(f"line {number}: a character that is not plain ASCII")
    page = Page()
    page.feed(data.decode("ascii", "replace"))
    problems += page.problems
    if page.open:
        problems.append(f"never closed: {', '.join(page.open)}")
    for link in page.links:
        file_for_link = target(link)
        if file_for_link is not None and not file_for_link.is_file():
            problems.append(f"link {link} leads to nothing")
    problems += steps_problems(file, data.decode("ascii", "replace"))
    return problems


def main():
    pages = sorted(SITE.rglob("*.html"))
    if not (SITE / "index.html").is_file():
        print("FAIL build/index.html is missing")
        return 1
    failed = 0
    for file in pages:
        problems = check(file)
        name = file.relative_to(SITE)
        if problems:
            failed += 1
            for problem in problems:
                print(f"FAIL {name}: {problem}")
        else:
            print(f"ok   {name}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
