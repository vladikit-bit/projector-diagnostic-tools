#!/usr/bin/env python3
"""AEON listing tools: reachability filter and cross-build normalized diff.

  aeon_reach_diff.py reach   <dumpall.txt> <out_realcode.txt> [call|all]
  aeon_reach_diff.py diff    <realA.txt> <realB.txt> <out_report.txt>
  aeon_reach_diff.py mapaddr <out_report.txt.map> <addr_hex> [...]

Input format is the SND33_DumpAll / DEC33_DumpAll line (self-disassembling sweep):
    <6-hex addr> <len> <mnemonic operands> | <bytes>

reach   : keep only instructions reachable from function starts -- direct jal targets,
          the instruction after a return, and stack-frame prologues (ISRs and vector /
          jump-table entries are never the target of a direct jal).  Walks forward,
          stops at jr/rfe and unconditional j.  Code entered only through register jumps
          is NOT reached -- same limitation for both builds.
diff    : compare two realcode listings as instruction streams with a windowed aligner.
          Branch targets are relativised, call/jump targets and address-building
          immediates (movhi + following ori/addi on the same register) are masked, so the
          per-build address shift does not show up as a change.  Hunks are classified
          IMM (same opcode and registers, only a numeric operand differs) or STRUCT
          (opcode / register / size change).  Writes <out>.struct (STRUCT hunks) and
          <out>.map (equal blocks A-addr, B-addr, count).
mapaddr : map an address of build A to build B through the equal-block map.
"""
import difflib
import re
import sys

LINE_RE = re.compile(r'^([0-9a-f]{6}) (\d) (.*) \| ([0-9a-f]*)$')
TARGET_RE = re.compile(r'^(0x[0-9a-f]{8})$')
UNCOND_J = {'bg.j', 'bn.j', 'bt.j'}
CALLS = {'bg.jal', 'bn.jal'}
TERMINATORS = {'bt.jr', 'bt.rfe'}     # NOT bt.trap: bytes 80xx are 16-bit register pushes
HI = {'bg.movhi', 'bn.movhi_2', 'bn.movhi', 'bt.movhi'}
LO = {'bg.ori', 'bn.ori', 'bg.addi', 'bn.addi', 'bt.addi'}
BRANCHISH = re.compile(r'^(bg|bn|bt)\.(b|011i|111i|111)')
IMM_RE = re.compile(r'^-?0x[0-9a-f]+$|^@\??[+-]?\d*$|^<A>$')   # numeric operand / masked target
DISP_RE = re.compile(r'^(-?0x[0-9a-f]+|-?0x[0-9a-f]+)\((r[0-9]+)\)$')

WINDOW = 3000      # aligner look-ahead (instructions)
MIN_RUN = 6        # minimum equal run that counts as a resync point


class Insn:
    __slots__ = ('addr', 'ln', 'text', 'bytes', 'mnem', 'ops', 'targets')

    def __init__(self, addr, ln, text, bytes_):
        self.addr = addr
        self.ln = ln
        self.text = text
        self.bytes = bytes_
        toks = text.strip().split(None, 1)
        self.mnem = toks[0]
        self.ops = [t.strip() for t in (toks[1].split(',') if len(toks) > 1 else [])]
        self.targets = []
        for t in self.ops:
            m = TARGET_RE.match(t)
            if m:
                self.targets.append(int(m.group(1), 16))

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


def reach(insns, log=print, seeds_mode='call'):
    idx = {i.addr: i for i in insns}
    seeds = set()
    extra = set()
    for i in insns:
        if i.mnem in CALLS or (seeds_mode == 'all' and (i.mnem in UNCOND_J or BRANCHISH.match(i.mnem))):
            for t in i.targets:
                seeds.add(t)
        if i.mnem in TERMINATORS and (i.addr + i.ln) in idx:
            extra.add(i.addr + i.ln)            # candidate function start after a return
        # stack-frame prologue = function start
        if ((i.mnem == 'bn.addi' and len(i.ops) == 3 and i.ops[0] == 'r1' and i.ops[1] == 'r1'
             and i.ops[2].startswith('-0x'))
                or (i.mnem == 'bt.addi' and len(i.ops) == 2 and i.ops[0] == 'r1'
                    and i.ops[1].startswith('-0x'))):
            extra.add(i.addr)
    seeds |= extra
    reached = set()
    stack = list(seeds)
    while stack:
        a = stack.pop()
        while True:
            if a in reached or a not in idx:
                break
            i = idx[a]
            reached.add(a)
            m = i.mnem
            nxt = a + i.ln
            if m in TERMINATORS or m in UNCOND_J:
                if m in UNCOND_J and i.targets:
                    stack.append(i.targets[0])
                break
            if m in CALLS or BRANCHISH.match(m):
                for t in i.targets:
                    stack.append(t)
            a = nxt
    out = sorted((idx[a] for a in reached), key=lambda i: i.addr)
    log('reach: %d swept, %d seeds, %d reached (%.1f%%)' % (
        len(insns), len(seeds), len(out), 100.0 * len(out) / max(1, len(insns))))
    return out, seeds


def norm_stream(insns):
    out = []
    for k, i in enumerate(insns):
        ops = list(i.ops)
        for n, t in enumerate(ops):
            m = TARGET_RE.match(t)
            if m and (i.mnem in CALLS or i.mnem in UNCOND_J):
                ops[n] = '@?'          # callee carries its own region's shift
            elif m and BRANCHISH.match(i.mnem):
                ops[n] = '@%+d' % (int(m.group(1), 16) - i.addr)
        if i.mnem in HI and len(ops) >= 2:
            ops[1] = '<A>'
        elif i.mnem in LO and len(ops) >= 3 and ops[0] == ops[1]:
            for back in range(k - 1, max(-1, k - 6), -1):
                p = insns[back]
                if p.mnem in HI and p.ops and p.ops[0] == ops[0]:
                    ops[2] = '<A>'
                    break
        # load/store displacements are data-layout, not logic: mask them for alignment and
        # count them separately (a struct field that moved by +0xC is not a code change)
        for n, o in enumerate(ops):
            m = DISP_RE.match(o)
            if m:
                ops[n] = 'D(' + m.group(2) + ')'
        out.append(i.mnem + ' ' + ','.join(ops))
    return out


def skeleton(i):
    return i.mnem + ' ' + ','.join(o for o in i.ops if not IMM_RE.match(o))


def align(na, nb):
    """Windowed alignment -> list of opcodes (tag, i1, i2, j1, j2)."""
    ops = []
    i = j = 0
    la, lb = len(na), len(nb)
    while i < la and j < lb:
        if na[i] == nb[j]:
            r = 1
            while i + r < la and j + r < lb and na[i + r] == nb[j + r]:
                r += 1
            ops.append(('equal', i, i + r, j, j + r))
            i += r
            j += r
            continue
        wa = na[i:i + WINDOW]
        wb = nb[j:j + WINDOW]
        sm = difflib.SequenceMatcher(None, wa, wb, autojunk=False)
        # nearest resync (smallest a+b) among runs of >= MIN_RUN equal tokens, then extend it
        # backwards as far as the tokens agree, so the hunk stays as small as possible
        pick = None
        for a, b, size in sm.get_matching_blocks():
            if size >= MIN_RUN:
                while a > 0 and b > 0 and wa[a - 1] == wb[b - 1]:
                    a -= 1
                    b -= 1
                    size += 1
                if pick is None or (a + b) < (pick[0] + pick[1]):
                    pick = (a, b, size)
        if pick is None:
            # no resync inside the window: align one-to-one for the shorter rest
            ra, rb = len(wa), len(wb)
            n = min(ra, rb)
            if n:
                ops.append(('replace', i, i + n, j, j + n))
            if ra > n:
                ops.append(('delete', i + n, i + ra, j + n, j + n))
            if rb > n:
                ops.append(('insert', i + n, i + n, j + n, j + rb))
            i += ra
            j += rb
            continue
        a, b, size = pick
        if a or b:
            tag = 'replace' if (a and b) else ('delete' if a else 'insert')
            ops.append((tag, i, i + a, j, j + b))
        ops.append(('equal', i + a, i + a + size, j + b, j + b + size))
        i += a + size
        j += b + size
    if i < la:
        ops.append(('delete', i, la, j, j))
    if j < lb:
        ops.append(('insert', i, i, j, lb))
    return ops


def diff(a_path, b_path, out_path):
    A = load(a_path)
    B = load(b_path)
    na = norm_stream(A)
    nb = norm_stream(B)
    ops = align(na, nb)
    kinds = {}
    lines = []
    n_ins_a = n_ins_b = 0
    structural = []
    imm_only_h = 0
    mapping = []
    n_equal = 0
    n_disp = n_addr = n_other = 0
    disp_lines = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == 'equal':
            n_equal += i2 - i1
            mapping.append((A[i1].addr, B[j1].addr, i2 - i1))
            # aligned pairs whose raw text differs: data-layout displacement or address only
            for x, y in zip(range(i1, i2), range(j1, j2)):
                if A[x].text == B[y].text:
                    continue
                if A[x].mnem != B[y].mnem or len(A[x].ops) != len(B[y].ops):
                    n_other += 1
                    continue
                kind = 'ADDR'
                for p, q in zip(A[x].ops, B[y].ops):
                    if p == q:
                        continue
                    if DISP_RE.match(p) and DISP_RE.match(q):
                        kind = 'DISP'
                    elif A[x].mnem in HI or A[x].mnem in LO or A[x].mnem in CALLS or A[x].mnem in UNCOND_J \
                            or p.endswith('(r1)') or q.endswith('(r1)'):
                        pass
                    else:
                        kind = 'OTHER'
                if kind == 'DISP':
                    n_disp += 1
                    disp_lines.append('%06x %s   |   %06x %s' % (A[x].addr, A[x].text, B[y].addr, B[y].text))
                elif kind == 'ADDR':
                    n_addr += 1
                else:
                    n_other += 1
            continue
        kinds[tag] = kinds.get(tag, 0) + 1
        n_ins_a += i2 - i1
        n_ins_b += j2 - j1
        if tag == 'replace' and (i2 - i1) == (j2 - j1):
            st = any(skeleton(A[x]) != skeleton(B[y]) for x, y in zip(range(i1, i2), range(j1, j2)))
        else:
            st = True
        cls = 'STRUCT' if st else 'ADDR'
        if st:
            structural.append((A[i1].addr, B[j1].addr if j2 > j1 else 0, max(i2 - i1, j2 - j1), tag))
        else:
            imm_only_h += 1
        lines.append('==== %s %s  A[%06x..%06x] (%d)   B[%06x..%06x] (%d)' % (
            cls, tag, A[i1].addr if i2 > i1 else 0, (A[i2 - 1].addr if i2 > i1 else 0),
            i2 - i1, B[j1].addr if j2 > j1 else 0, (B[j2 - 1].addr if j2 > j1 else 0), j2 - j1))
        if tag == 'replace':
            for x, y in zip(range(i1, i2), range(j1, j2)):
                lines.append('  A ' + A[x].fmt())
                lines.append('  B ' + B[y].fmt())
            for x in range(i1 + (j2 - j1), i2):
                lines.append('  A ' + A[x].fmt())
            for y in range(j1 + (i2 - i1), j2):
                lines.append('  B ' + B[y].fmt())
        elif tag == 'delete':
            for x in range(i1, i2):
                lines.append('  A ' + A[x].fmt())
        else:
            for y in range(j1, j2):
                lines.append('  B ' + B[y].fmt())
    hdr = ['A=%s (%d insns)' % (a_path, len(A)), 'B=%s (%d insns)' % (b_path, len(B)),
           'aligned: %d   hunks: %s' % (n_equal, kinds),
           'A insns in hunks: %d  B insns in hunks: %d' % (n_ins_a, n_ins_b),
           'aligned pairs, raw text differs: data-layout displacement (DISP) %d, address-only (ADDR) %d, other %d' % (
               n_disp, n_addr, n_other),
           'STRUCT hunks (opcode/register/size change): %d   ADDR-only hunks: %d' % (
               len(structural), imm_only_h)]
    NL = chr(10)
    with open(out_path, 'w', encoding='utf-8', newline=NL) as o:
        o.write(NL.join(hdr + lines) + NL)
    with open(out_path + '.struct', 'w', encoding='utf-8', newline=NL) as o:
        for a, b, n, tag in structural:
            o.write('%06x %06x %5d %s%s' % (a, b, n, tag, NL))
    with open(out_path + '.disp', 'w', encoding='utf-8', newline=NL) as o:
        o.write(NL.join(disp_lines) + NL)
    with open(out_path + '.map', 'w', encoding='utf-8', newline=NL) as o:
        for a, b, n in mapping:
            o.write('%06x %06x %d%s' % (a, b, n, NL))
    for h in hdr:
        print(h)


def mapaddr(map_path, addrs):
    blocks = []
    for line in open(map_path, encoding='utf-8'):
        p = line.split()
        if len(p) == 3:
            blocks.append((int(p[0], 16), int(p[1], 16), int(p[2])))
    blocks.sort()
    import bisect
    starts = [b[0] for b in blocks]
    for a in addrs:
        x = int(a, 16)
        k = bisect.bisect_right(starts, x) - 1
        ok = k >= 0 and x < blocks[k][0] + blocks[k][2] * 4
        if ok:
            print('%06x -> %06x (block A %06x..+%d insns)' % (x, blocks[k][1] + (x - blocks[k][0]), blocks[k][0], blocks[k][2]))
        else:
            print('%06x -> (inside a hunk / not aligned)' % x)


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    if cmd == 'reach':
        insns = load(sys.argv[2])
        mode = sys.argv[4] if len(sys.argv) > 4 else 'call'
        out, seeds = reach(insns, seeds_mode=mode)
        with open(sys.argv[3], 'w', encoding='utf-8', newline=chr(10)) as o:
            for i in out:
                o.write(i.fmt() + chr(10))
        return 0
    if cmd == 'diff':
        diff(sys.argv[2], sys.argv[3], sys.argv[4])
        return 0
    if cmd == 'mapaddr':
        mapaddr(sys.argv[2], sys.argv[3:])
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
