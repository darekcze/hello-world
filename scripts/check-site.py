#!/usr/bin/env python3
"""Check the static Hello World page without fetching external resources."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys


class SitePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = []
        self.seen_body = False
        self.html_doctype = False
        self.stylesheets = []
        self.in_title = False

    def handle_decl(self, declaration):
        self.html_doctype |= declaration.casefold() == "doctype html"

    def handle_starttag(self, tag, attributes):
        if tag == "title":
            self.in_title = True
        elif tag == "body":
            self.seen_body = True
        elif tag == "link":
            link = dict(attributes)
            if "stylesheet" in (link.get("rel") or "").casefold().split():
                self.stylesheets.append(link.get("href"))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)


def read_file(name, staged):
    if staged:
        result = subprocess.run(["git", "show", f":{name}"], capture_output=True, timeout=5)
        if result.returncode:
            raise ValueError(f"The Git index does not contain a readable {name}")
        return result.stdout.decode("utf-8")
    return Path(name).read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Read the files in the Git index")
    args = parser.parse_args()
    try:
        page = SitePage()
        page.feed(read_file("index.html", args.staged))
        page.close()
        if not page.html_doctype or not page.seen_body or not "".join(page.title).strip():
            raise ValueError("index.html needs an HTML doctype, a title, and a body")
        if not {"styles.css", "./styles.css", "/styles.css"}.intersection(page.stylesheets):
            raise ValueError("index.html must link its local styles.css stylesheet")
        if not read_file("styles.css", args.staged).strip():
            raise ValueError("styles.css is empty")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Hello World site check failed: {error}", file=sys.stderr)
        return 1

    print("Hello World HTML and local stylesheet verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
