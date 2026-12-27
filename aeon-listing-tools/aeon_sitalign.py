#!/usr/bin/env python3
"""For every code site that builds a given MMIO address range (page 0xB000 by default),
report how much of its instruction neighbourhood is structurally identical between two
builds, using the equal-block map written by aeon_reach_diff.py diff.
usage: aeon_sitalign.py <realcodeA> <mapfile> [lo_hex hi_hex] [window]"""
import sys, re, bisect, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aeon_reach_diff as m
A = m.load(sys.argv[1])
aaddr = [x.addr for x in A]
blocks = []
for l in open(sys.argv[2], encoding='utf-8'):
    p = l.split()
    if len(p) == 3:
        blocks.append((int(p[0], 16), int(p[1], 16), int(p[2])))
blocks.sort()
bs = [b[0] for b in blocks]
lo = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0xB0000800
hi = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0xB0000878
W = int(sys.argv[5]) if len(sys.argv) > 5 else 60
here = os.path.dirname(os.path.abspath(__file__))


def mapped(a):
    k = bisect.bisect_right(bs, a) - 1
    if k >= 0 and a < blocks[k][0] + blocks[k][2] * 4:
        return blocks[k][1] + (a - blocks[k][0])
    return None


out = subprocess.run([sys.executable, '-I', os.path.join(here, 'aeon_mmio.py'), sys.argv[1], 'b000', '--sites'],
                     capture_output=True, text=True).stdout
sites = {}
cur = None
for l in out.split('\n'):
    mm = re.match(r'^(b000[0-9a-f]{4})\s+(\d+) site', l)
    if mm:
        cur = int(mm.group(1), 16)
        continue
    mm = re.match(r'\s+hi@([0-9a-f]+) lo@([0-9a-f]+)', l)
    if mm and cur is not None and lo <= cur <= hi:
        sites.setdefault(int(mm.group(2), 16), []).append('%06x' % cur)
print('sites building %08x..%08x: %d' % (lo, hi, len(sites)))
tal = tn = 0
bad = []
for s in sorted(sites):
    k = bisect.bisect_left(aaddr, s)
    a0 = max(0, k - W)
    a1 = min(len(A), k + W)
    unm = [A[x].addr for x in range(a0, a1) if mapped(A[x].addr) is None]
    al = (a1 - a0) - len(unm)
    tal += al
    tn += a1 - a0
    if unm:
        bad.append((s, al, a1 - a0, unm, sites[s]))
for s, al, n, unm, regs in bad:
    print('  site %06x regs=%s  aligned %d/%d  unaligned %06x..%06x' % (
        s, ','.join(regs), al, n, unm[0], unm[-1]))
print('neighbourhood instructions aligned (identical structure): %d / %d' % (tal, tn))
