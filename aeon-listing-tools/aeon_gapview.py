#!/usr/bin/env python3
"""Show the unaligned gaps (code present in one or both builds between two aligned
blocks) inside an A address range, side by side.
usage: aeon_gapview.py <realcodeA> <realcodeB> <mapfile> <lo_hex> <hi_hex>"""
import sys, bisect
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aeon_reach_diff as m
A = m.load(sys.argv[1]); B = m.load(sys.argv[2])
blocks = []
for l in open(sys.argv[3], encoding='utf-8'):
    p = l.split()
    if len(p) == 3:
        blocks.append((int(p[0], 16), int(p[1], 16), int(p[2])))
blocks.sort()
lo, hi = int(sys.argv[4], 16), int(sys.argv[5], 16)
aa = [x.addr for x in A]; ba = [x.addr for x in B]
def A_range(a0, a1):
    i = bisect.bisect_left(aa, a0); j = bisect.bisect_left(aa, a1)
    return A[i:j]
def B_range(b0, b1):
    i = bisect.bisect_left(ba, b0); j = bisect.bisect_left(ba, b1)
    return B[i:j]
# walk blocks overlapping the window; gaps = between block end and next block start
k = bisect.bisect_right([b[0] for b in blocks], lo) - 1
k = max(k, 0)
print('A window %06x..%06x' % (lo, hi))
while k < len(blocks) and blocks[k][0] < hi:
    a0, b0, n = blocks[k]
    a1 = a0 + n * 4; b1 = b0 + n * 4
    nxt = blocks[k + 1] if k + 1 < len(blocks) else None
    if nxt and nxt[0] > a1 and nxt[0] > lo and a1 < hi:
        ga = A_range(a1, min(nxt[0], hi))
        gb = B_range(b1, min(nxt[1], hi + (b1 - a1)))
        if ga or gb:
            print('---- gap A %06x..%06x (%d insns)   B %06x..%06x (%d insns)' % (
                a1, nxt[0], len(ga), b1, nxt[1], len(gb)))
            for x, y in zip(ga + [None] * len(gb), gb + [None] * len(ga)):
                print('  A %-44s | B %s' % (x.fmt() if x else '', y.fmt() if y else ''))
    k += 1
