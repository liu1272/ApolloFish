#!/usr/bin/env python3
"""Extract printable strings (with file offsets) from a binary."""

import re
import sys


def extract(path, minlen=5, out=None):
    data = open(path, "rb").read()
    # ASCII strings
    pat = re.compile(rb"[ -~]{%d,}" % minlen)
    with open(out, "w", encoding="utf-8", errors="replace") as f:
        for m in pat.finditer(data):
            f.write("0x%08x\t%s\n" % (m.start(), m.group().decode("ascii")))
    print("wrote", out)


if __name__ == "__main__":
    extract(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5, sys.argv[3])
