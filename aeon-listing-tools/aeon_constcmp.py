#!/usr/bin/env python3
"""Compare the multiset of non-address immediate constants around a code site in two
builds.  Same constants + different registers/branch forms = code-generation difference
only (same source logic); a constant that exists on one side only = logic difference.
usage: aeon_constcmp.py <realcodeA> <realcodeB> <mapfile> <addr_hex> [window]"""
import sys, re, bisect, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aeon_reach_diff as m
A = m.load(sys.argv[1]); B = m.load(sys.argv[2]); W = int(sys.argv[5]) if len(sys.argv) > 5 else 60
blocks = []
for l in open(sys.argv[3], encoding='utf-8'):
    p = l.split()
    if len(p) == 3:
        blocks.append((int(p[0], 16), int(p[1], 16), int(p[2])))
blocks.sort(); bs = [b[0] for b in blocks]
def mapped(a):
    k = bisect.bisect_right(bs, a) - 1
    if k >= 0 and a < blocks[k][0] + blocks[k][2] * 4:
        return blocks[k][1] + (a - blocks[k][0])
    return None
NUM = re.compile(r'^-?0x[0-9a-f]+$')
def consts(seq):
    c = collections.Counter()
    for k, i in enumerate(seq):
        is_addr_lo = False
        if i.mnem in m.LO and len(i.ops) >= 3 and i.ops[0] == i.ops[1]:
            for back in range(k - 1, max(-1, k - 6), -1):
                if seq[back].mnem in m.HI and seq[back].ops and seq[back].ops[0] == i.ops[0]:
                    is_addr_lo = True
                    break
        if i.mnem in m.HI or is_addr_lo or i.mnem in m.CALLS or i.mnem in m.UNCOND_J or m.BRANCHISH.match(i.mnem):
            continue
        for o in i.ops:
            if NUM.match(o) and not m.DISP_RE.match(o):
                c[o] += 1
    return c
aa = [x.addr for x in A]; ba = [x.addr for x in B]
for one in sys.argv[4].split(','):
    s = int(one, 16)
    k = bisect.bisect_left(aa, s)
    k0 = k
    while k0 > 0 and mapped(A[k0].addr) is None: k0 -= 1
    k1 = k
    while k1 < len(A) - 1 and mapped(A[k1].addr) is None: k1 += 1
    m0, m1 = mapped(A[k0].addr), mapped(A[k1].addr)
    j = bisect.bisect_left(ba, m0) + (k - k0) if m0 is not None else bisect.bisect_left(ba, m1) - (k1 - k)
    wa = A[max(0, k - W):k + W]; wb = B[max(0, j - W):j + W]
    ca, cb = consts(wa), consts(wb)
    onlyA = ca - cb; onlyB = cb - ca
    tag = 'SAME-CONSTANTS' if not onlyA and not onlyB else 'DIFF'
    print('%s  A[%06x..] B[%06x..]  %s  onlyA=%s  onlyB=%s' % (
        one, wa[0].addr, wb[0].addr, tag, dict(onlyA) if len(onlyA) < 12 else '%d kinds' % len(onlyA),
        dict(onlyB) if len(onlyB) < 12 else '%d kinds' % len(onlyB)))
