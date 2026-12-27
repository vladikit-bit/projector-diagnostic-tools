#!/usr/bin/env python3
"""Find code references to an address in an AEON DumpAll-format listing.

  aeon_xref.py <listing.txt> <addr_hex> [addr_hex ...]

Reports
  (a) movhi/ori (or movhi/addi) pairs that build the address,
  (b) lwz/addi with that offset against a base register (segment-base idiom),
  (c) 32-bit literal occurrences in the raw bytes column is not possible here (listing only);
      use the image for pools.
"""
import re
import sys

LINE_RE = re.compile(r'^([0-9a-f]{6}) (\d) (.*) \| ([0-9a-f]*)$')
HI = {'bg.movhi', 'bn.movhi_2', 'bn.movhi', 'bt.movhi'}
LO = {'bg.ori', 'bn.ori', 'bg.addi', 'bn.addi', 'bt.addi'}


def load(path):
    out = []
    for line in open(path, encoding='utf-8', errors='replace'):
        m = LINE_RE.match(line.rstrip('\r\n'))
        if m:
            out.append((int(m.group(1), 16), int(m.group(2)), m.group(3).strip()))
    out.sort()
    return out


def xref(insns, A, fwd_max=60):
    """SND idiom:  HI rX,h  ...  LO rX,rX,l   with address = (h << 16) + signed(l).
    The movhi may be hoisted many instructions above the low half and the anchor may be
    h-1 / h / h+1 (midpoint-anchored segments), so walk forward from every HI whose high
    part is within one of the target and compute the full address."""
    hi = (A >> 16) & 0xFFFF
    hits = []
    n = len(insns)
    for k, (addr, ln, text) in enumerate(insns):
        toks = text.split(None, 1)
        if len(toks) < 2 or toks[0] not in HI:
            continue
        ops = [o.strip() for o in toks[1].split(',')]
        if len(ops) < 2:
            continue
        try:
            hv = int(ops[1], 16)
        except ValueError:
            continue
        hv = hv - 0x10000 if hv >= 0x8000 else hv
        if (hv & 0xFFFF) not in ((hi - 1) & 0xFFFF, hi, (hi + 1) & 0xFFFF):
            continue
        for fwd in range(k + 1, min(n, k + 1 + fwd_max)):
            a2, l2, t2 = insns[fwd]
            tk = t2.split(None, 1)
            if len(tk) < 2:
                continue
            o2 = [o.strip() for o in tk[1].split(',')]
            if tk[0] in HI and o2 and o2[0] == ops[0]:
                break                       # register re-anchored
            if tk[0] in LO and len(o2) >= 3 and o2[0] == ops[0] and o2[1] == ops[0]:
                try:
                    v = int(o2[2], 16)
                except ValueError:
                    continue
                v = v - 0x10000 if v >= 0x8000 else v
                if ((hv << 16) + v) == A:
                    hits.append((addr, a2, text, t2))
    return hits


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    insns = load(sys.argv[1])
    for a in sys.argv[2:]:
        A = int(a, 16)
        hits = xref(insns, A)
        print('xref %06x: %d hit(s)' % (A, len(hits)))
        for a1, a2, t1, t2 in hits:
            print('   hi@%06x %s ; lo@%06x %s' % (a1, t1, a2, t2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
