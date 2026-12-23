#!/usr/bin/env python3
"""Read the per-configuration notes ARC prints on its results pages.

Each saved https://arcprize.org/results/<slug> page embeds model records of the
form {"id": <config id>, "displayName": ..., ..., "notes": "<text>"}. This writes
config,note for every record whose id starts with the page's slug, dropping the
boilerplate "Evaluation conducted with '<effort>' reasoning effort ..." sentence.

Usage:
    python3 extract_page_notes.py <out.csv> <results-page.html>...
Dependencies: Python 3.9+ standard library only.
"""
import csv
import re
import sys
from pathlib import Path


def main(out, pages):
    rows = {}
    for p in pages:
        slug = Path(p).stem[len("results-"):]
        t = open(p, encoding="utf-8", errors="replace").read().replace('\\"', '"')
        for m in re.finditer(r'"id":"([a-z0-9-]+)","displayName":"[^"]*"[^{}]*?"notes":"([^"]*)"', t):
            cfg, note = m.group(1), m.group(2)
            if not cfg.startswith(slug):
                continue
            note = re.sub(r"^Evaluation conducted with '[^']*' reasoning effort[^.]*\.\s*", "", note).strip()
            if note:
                rows[cfg] = note
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["config", "note"])
        for k in sorted(rows):
            w.writerow([k, rows[k]])
    print(len(rows), "notes ->", out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2:])
