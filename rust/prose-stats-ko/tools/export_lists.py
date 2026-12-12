#!/usr/bin/env python3
"""Export every module-level constant of prose_stats_ko.py to data/lists.json.

The Rust port reads its word lists, regex patterns, thresholds and labels only
from that JSON (include_str!). Run this before every build; compare.sh does.

Usage: python3 tools/export_lists.py [path/to/prose_stats_ko.py]
"""

import importlib.util
import json
import os
import re
import sys
import unicodedata

DEFAULT = os.path.expanduser("~/.claude/skills/clarity-ko/scripts/prose_stats_ko.py")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "lists.json")


def plain(value, name):
    if isinstance(value, re.Pattern):
        if value.flags != re.UNICODE:
            raise SystemExit(f"{name}: flags {value.flags} are not ported")
        return value.pattern
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        return value
    if isinstance(value, list):
        return [plain(v, name) for v in value]
    if isinstance(value, dict):
        return {k: plain(v, name) for k, v in value.items()}
    raise SystemExit(f"{name}: type {type(value).__name__} is not ported")


def ranges(pred):
    """Code point ranges [[lo, hi], ...] where pred holds."""
    out, start = [], None
    for c in range(0x110000):
        if pred(chr(c)):
            if start is None:
                start = c
        elif start is not None:
            out.append([start, c - 1])
            start = None
    if start is not None:
        out.append([start, 0x10FFFF])
    return out


def python_classes():
    """What this Python's re means by \\d and \\s (its own Unicode tables), and str.isspace."""
    space = ranges(lambda ch: re.match(r"\s", ch) is not None)
    if space != ranges(str.isspace):
        raise SystemExit("re \\s and str.isspace differ in this Python")
    return {
        "version": sys.version.split()[0],
        "unicode": unicodedata.unidata_version,
        "digit": ranges(lambda ch: re.match(r"\d", ch) is not None),
        "space": space,
    }


def main():
    sys.dont_write_bytecode = True  # leave the skill folder untouched
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    spec = importlib.util.spec_from_file_location("prose_stats_ko", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    consts = {name: plain(value, name) for name, value in vars(mod).items()
              if name.isupper() and not name.startswith("_")}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"python": python_classes(), "constants": consts}, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"{len(consts)} constants -> {os.path.normpath(OUT)}")


if __name__ == "__main__":
    main()
