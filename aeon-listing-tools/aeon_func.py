#!/usr/bin/env python3
"""Function-level extraction and side-by-side comparison for AEON listings.

  aeon_func.py bounds <listing> <addr>                 # function piece containing addr
  aeon_func.py side   <listA> <addrA> <listB> <addrB>  # align two builds on an anchor
                     [--ctx N] [--mask]                #   and print side by side
  aeon_func.py cmpfn  <listA> <addrA> <listB> <addrB>  # classify the differences

A "function piece" runs from the first instruction after the previous flow terminator
(bt.jr / bt.rfe / unconditional j, skipping padding nops) to the first terminator after
which padding or a frame prologue follows.  Early returns split a function into pieces;
each piece is still compared consistently as long as both sides use the same anchor rule.
"""
import re
import sys

LINE_RE = re.compile(r'^([0-9a-f]{6}) (\d) (.*) \| ([0-9a-f]*)$')
TERMINATORS = {'bt.jr', 'bt.rfe'}
UNCOND = {'bg.j', 'bn.j', 'bt.j'}
PAD = {'bn.nop', 'bt.nop'}


class Insn:
    __slots__ = ('addr', 'ln', 'text', 'bytes', 'mnem', 'ops')

    def __init__(self, addr, ln, text, bytes_):
        self.addr = addr
        self.ln = ln
        self.text = text
        self.bytes = bytes_
        toks = text.strip().split(None, 1)
        self.mnem = toks[0]
        self.ops = [o.strip() for o in (toks[1].split(',') if len(toks) > 1 else [])]

    def fmt(self):
        return '%06x %d %s | %s' % (self.addr, self.ln, self.text, self.bytes)


def load(path):
    out = []
    for line in open(path, encoding='utf-8', errors='replace'):
        m = LINE_RE.match(line.rstrip('\r\n'))
        if m:
            out.append(Insn(int(m.group(1), 16), int(m.group(2)), m.group(3).strip(), m.group(4)))
    out.sort(key=lambda i: i.addr)
    return out


def bounds(ins, a):
    """Return (i0, i1) index range of the piece containing index of addr a."""
    n = len(ins)
    k = max((i for i, x in enumerate(ins) if x.addr <= a), default=0)
    # walk back to the first instruction after a terminator / padding run
    i0 = k
    while i0 > 0:
        p = ins[i0 - 1]
        if p.mnem in TERMINATORS or p.mnem in UNCOND or p.mnem in PAD:
            break
        i0 -= 1
    # walk forward to the terminator
    i1 = k
    while i1 < n - 1:
        if ins[i1].mnem in TERMINATORS:
            break
        i1 += 1
    return i0, i1


def side(A, a, B, b, ctx=0):
    ia0, ia1 = bounds(A, a)
    ib0, ib1 = bounds(B, b)
    ia = max((i for i, x in enumerate(A) if x.addr == a), default=ia0)
    ib = max((j for j, y in enumerate(B) if y.addr == b), default=ib0)
    ka = ia - ia0
    kb = ib - ib0
    base = min(ka, kb)
    print('A piece %06x..%06x (%d insns)   B piece %06x..%06x (%d insns)   anchor A+%d B+%d' % (
        A[ia0].addr, A[ia1].addr, ia1 - ia0 + 1, B[ib0].addr, B[ib1].addr, ib1 - ib0 + 1, ka, kb))
    print('%-44s | %s' % ('A (ours)', 'B (oneplus)'))
    t = -base
    end = max(ia1 - ia, ib1 - ib)
    while t <= end:
        x = A[ia + t] if 0 <= ia + t <= ia1 else None
        y = B[ib + t] if 0 <= ib + t <= ib1 else None
        mark = ' ' if (x and y and x.text == y.text) else ('*' if (x or y) else ' ')
        print('%s %-44s | %s' % (mark, x.fmt() if x else '', y.fmt() if y else ''))
        t += 1


def cmpfn(A, a, B, b):
    ia0, ia1 = bounds(A, a)
    ib0, ib1 = bounds(B, b)
    pa = A[ia0:ia1 + 1]
    pb = B[ib0:ib1 + 1]
    print('A piece %06x..%06x (%d insns)  B piece %06x..%06x (%d insns)' % (
        A[ia0].addr, A[ia1].addr, len(pa), B[ib0].addr, B[ib1].addr, len(pb)))
    if len(pa) != len(pb):
        print('  LENGTH DIFFERS: %d vs %d' % (len(pa), len(pb)))
    same = diffop = immonly = 0
    for x, y in zip(pa, pb):
        if x.mnem != y.mnem or len(x.ops) != len(y.ops):
            diffop += 1
            print('  OP   A %s\n       B %s' % (x.fmt(), y.fmt()))
            continue
        ds = [n for n, (p, q) in enumerate(zip(x.ops, y.ops)) if p != q]
        if not ds:
            same += 1
            continue
        # same mnemonic: do registers agree and only numerics differ?
        regs_ok = all(p == q for n, (p, q) in enumerate(zip(x.ops, y.ops)) if not re.match(r'^-?0x[0-9a-f]+$', p))
        if regs_ok:
            immonly += 1
        else:
            diffop += 1
            print('  REG  A %s\n       B %s' % (x.fmt(), y.fmt()))
    print('  identical: %d   immediate-only: %d   opcode/register: %d' % (same, immonly, diffop))


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    if cmd == 'bounds':
        ins = load(sys.argv[2])
        i0, i1 = bounds(ins, int(sys.argv[3], 16))
        print('piece %06x..%06x (%d insns)' % (ins[i0].addr, ins[i1].addr, i1 - i0 + 1))
        return 0
    if cmd == 'side':
        A = load(sys.argv[2])
        B = load(sys.argv[4])
        side(A, int(sys.argv[3], 16), B, int(sys.argv[5], 16))
        return 0
    if cmd == 'cmpfn':
        A = load(sys.argv[2])
        B = load(sys.argv[4])
        cmpfn(A, int(sys.argv[3], 16), B, int(sys.argv[5], 16))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
