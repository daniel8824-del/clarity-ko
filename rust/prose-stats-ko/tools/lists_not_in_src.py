#!/usr/bin/env python3
"""Fail if any Korean habit word, pattern or label from data/lists.json appears verbatim in src/*.rs.

Dict keys are checked too, except LABELS keys: those are the English output keys
(hedge_booster_same_sentence, ...) that the Rust code must name. Also prints every
src line containing Hangul, so a reader sees that only report() sentence text is left.
"""

import glob
import json
import os
import re
import sys

crate = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
consts = json.load(open(os.path.join(crate, "data", "lists.json"), encoding="utf-8"))["constants"]
items = []
for name, value in consts.items():
    if isinstance(value, str):
        items.append((name, value))
    elif isinstance(value, list):
        items += [(name, v) for v in value if isinstance(v, str)]
    elif isinstance(value, dict):
        for k, v in value.items():
            if name != "LABELS":
                items.append((name, k))
            items += [(name, x) for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)]
items = [(n, s) for n, s in items if re.search(r"[가-힣]", s)]  # only Korean ones

src = {f: open(f, encoding="utf-8").read() for f in sorted(glob.glob(os.path.join(crate, "src", "*.rs")))}
hits = [(n, s, os.path.relpath(f, crate)) for n, s in items for f, text in src.items() if s in text]
print(f"Korean list items in data/lists.json: {len(items)}; found verbatim in src/*.rs: {len(hits)}")
for h in hits:
    print("  HIT", h)
print("src lines with Hangul (report() text and format strings):")
for f, text in src.items():
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(r"[가-힣]", line):
            print(f"  {os.path.relpath(f, crate)}:{i}: {line.strip()}")
sys.exit(1 if hits else 0)
