#!/usr/bin/env python3
"""List code sites that build a 0xB000xxxx (or other movhi page) MMIO address.
usage: aeon_mmio.py <listing> [hi_hex e.g. b000] [--sites]"""
import re, sys, collections
LINE_RE = re.compile(r'^([0-9a-f]{6}) (\d) (.*) \| ([0-9a-f]*)$')
HI = {'bg.movhi', 'bn.movhi_2', 'bn.movhi', 'bt.movhi'}
LO = {'bg.ori', 'bn.ori', 'bg.addi', 'bn.addi'}
ins = []
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = LINE_RE.match(line.rstrip('\r\n'))
    if m:
        ins.append((int(m.group(1), 16), m.group(3).strip()))
ins.sort()
hi = int(sys.argv[2], 16) if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else 0xB000
sites = '--sites' in sys.argv
byaddr = collections.defaultdict(list)
for k, (a, t) in enumerate(ins):
    tk = t.split(None, 1)
    if len(tk) < 2 or tk[0] not in LO:
        continue
    ops = [o.strip().rstrip(',') for o in tk[1].split(',')]
    if len(ops) < 3 or ops[1] in ('r0',):
        continue
    try:
        v = int(ops[2], 16)
    except ValueError:
        continue
    v = v - 0x10000 if v >= 0x8000 else v
    for back in range(k - 1, max(-1, k - 8), -1):
        a2, t2 = ins[back]
        tk2 = t2.split(None, 1)
        if len(tk2) < 2:
            continue
        o2 = [o.strip().rstrip(',') for o in tk2[1].split(',')]
        if tk2[0] in HI and o2[0] == ops[1]:
            hv = int(o2[1], 16)
            if hv == hi:
                byaddr[(hv << 16) + v].append((a2, a))
            break
for addr in sorted(byaddr):
    L = byaddr[addr]
    print('%08x  %3d site(s)' % (addr, len(L)))
    if sites:
        for a2, a in L:
            print('          hi@%06x lo@%06x' % (a2, a))
