#!/usr/bin/env python3
"""resolve.py <file> <ours|theirs|theirs-drop:<marker>>: resolve every conflict block."""
import re, sys
path, how = sys.argv[1], sys.argv[2]
s = open(path, newline="").read()
def pick(m):
    head, theirs = m.group(1), m.group(2)
    if how == "ours":
        return head
    if how == "theirs":
        return theirs
    marker = how.split(":", 1)[1]
    return theirs.split(marker)[0]
s, n = re.subn(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", pick, s, flags=re.S)
open(path, "w", newline="").write(s)
print(f"{path}: {n} block(s) -> {how}")
