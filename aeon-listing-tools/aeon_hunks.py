#!/usr/bin/env python3
"""Print the diff hunks whose A range overlaps [lo, hi].
usage: aeon_hunks.py <report.txt> <lo_hex> <hi_hex> [maxlines]"""
import re, sys
rx = re.compile(r'^==== (\S+) +(\S+) +A\[([0-9a-f]+)\.\.([0-9a-f]+)\] \((\d+)\) +B\[([0-9a-f]+)\.\.([0-9a-f]+)\] \((\d+)\)')
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
maxl = int(sys.argv[4]) if len(sys.argv) > 4 else 400
cur = None
n = 0
for l in open(sys.argv[1], encoding='utf-8'):
    m = rx.match(l)
    if m:
        cur = int(m.group(3), 16) <= hi and int(m.group(4), 16) >= lo and int(m.group(5)) + int(m.group(8)) > 0
        if cur:
            n += 1
        if n > maxl:
            break
    if cur and n <= maxl:
        print(l.rstrip()[:120])
