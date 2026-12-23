#!/usr/bin/env python3
"""
Builds ../frontend/index.html from template.html, with the pictures embedded.
Run ingest.py first. New months need no change here: the page reads them from the data.
"""
import os

BASE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    with open(os.path.join(BASE, name), encoding="utf-8-sig") as f:
        return f.read()


page = read("template.html")
for mark, name in (("__FAVICON__", "favicon_b64.txt"), ("__HERO__", "hero_b64.txt")):
    page = page.replace(mark, read(name).strip())
with open(os.path.join(BASE, "..", "frontend", "index.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write(page)
print("Wrote ../frontend/index.html")
