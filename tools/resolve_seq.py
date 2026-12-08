#!/usr/bin/env python3
"""resolve_seq.py <file> <choices>: resolve conflict blocks in order.
choices: one letter per block: u=upstream (first side), p=personal (second), b=both (u then p)."""
import re, sys
path, choices = sys.argv[1], sys.argv[2]
s = open(path, newline="").read()
it = iter(choices)
def pick(m):
    c = next(it)
    return {"u": m.group(1), "p": m.group(2), "b": m.group(1) + m.group(2)}[c]
s, n = re.subn(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", pick, s, flags=re.S)
assert n == len(choices), (path, n, len(choices))
open(path, "w", newline="").write(s)
print(f"{path}: {n} blocks {choices}")
