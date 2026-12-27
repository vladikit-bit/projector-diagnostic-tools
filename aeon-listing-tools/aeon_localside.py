#!/usr/bin/env python3
"""Local side-by-side comparison around one code site of build A.
The B window is located through the nearest aligned instructions (equal-block map) on
both sides, then aligned locally with difflib; every hunk is classified
ADDR (address immediate only) / DISP (load-store displacement only) / STRUCT.
usage: aeon_localside.py <realcodeA> <realcodeB> <mapfile> <addrA_hex> [window]"""
import sys, re, bisect, difflib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aeon_reach_diff as m
A = m.load(sys.argv[1]); B = m.load(sys.argv[2]); W = int(sys.argv[5]) if len(sys.argv) > 5 else 70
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
s = int(sys.argv[4], 16)
aa = [x.addr for x in A]; ba = [x.addr for x in B]
k = bisect.bisect_left(aa, s)
# nearest aligned A instructions on both sides
k0 = k
while k0 > 0 and mapped(A[k0].addr) is None: k0 -= 1
k1 = k
while k1 < len(A) - 1 and mapped(A[k1].addr) is None: k1 += 1
m0, m1 = mapped(A[k0].addr), mapped(A[k1].addr)
j = bisect.bisect_left(ba, m0) + (k - k0) if m0 is not None else bisect.bisect_left(ba, m1) - (k1 - k)
lo = max(0, k - W); hi = min(len(A), k + W)
jlo = max(0, j - W - 30); jhi = min(len(B), j + W + 30)
quiet = os.environ.get('QUIET') == '1'
wa = A[lo:hi]; wb = B[jlo:jhi]
na = m.norm_stream(wa); nb = m.norm_stream(wb)
sm = difflib.SequenceMatcher(None, na, nb, autojunk=False)
cnt = {'equal': 0, 'ADDR': 0, 'DISP': 0, 'STRUCT': 0}
if not quiet: print('A %06x  window A[%06x..%06x]  B window [%06x..%06x]' % (s, wa[0].addr, wa[-1].addr, wb[0].addr, wb[-1].addr))
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != 'equal' and (i1 == 0 or j1 == 0 or i2 == len(wa) or j2 == len(wb)):
        continue        # window-edge artefact (B window is wider than A)
    if tag == 'equal':
        for x, y in zip(range(i1, i2), range(j1, j2)):
            if wa[x].text == wb[y].text: cnt['equal'] += 1; continue
            kind = 'ADDR'
            if wa[x].mnem == wb[y].mnem and len(wa[x].ops) == len(wb[y].ops):
                for p, q in zip(wa[x].ops, wb[y].ops):
                    if p != q and m.DISP_RE.match(p) and m.DISP_RE.match(q): kind = 'DISP'
            else: kind = 'STRUCT'
            cnt[kind] += 1
        continue
    for x, y in zip(range(i1, i2), range(j1, j2)):
        x_, y_ = wa[x], wb[y]
        if x_.text == y_.text: cnt['equal'] += 1; continue
        if x_.mnem == y_.mnem and m.skeleton(x_) == m.skeleton(y_): kind = 'ADDR'
        elif x_.mnem == y_.mnem and len(x_.ops) == len(y_.ops) and all(p == q or (m.DISP_RE.match(p) and m.DISP_RE.match(q)) for p, q in zip(x_.ops, y_.ops)): kind = 'DISP'
        else: kind = 'STRUCT'
        cnt[kind] += 1
        if kind == 'STRUCT' and not quiet:
            print('  STRUCT A %s' % x_.fmt()); print('         B %s' % y_.fmt())
    for x in range(i1 + (j2 - j1), i2):
        cnt['STRUCT'] += 1
        if not quiet: print('  ONLY-A A %s' % wa[x].fmt())
    for y in range(j1 + (i2 - i1), j2):
        cnt['STRUCT'] += 1
        if not quiet: print('  ONLY-B   B %s' % wb[y].fmt())
print('summary:', cnt)
