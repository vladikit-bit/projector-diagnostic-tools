#!/usr/bin/env python3
"""Extract listing lines from a Ghidra headless stdout/log that may contain several
SND33_DumpAll sections.  usage: extract_log.py <log> <out_prefix>"""
import re, sys
src, prefix = sys.argv[1], sys.argv[2]
secs = {}
cur = None
for line in open(src, encoding='utf-8', errors='replace'):
    m = re.match(r'^.*?(?:SND|DEC)33_DumpAll\.java> ### (?:SND|DEC)33_DumpAll (\S+) ', line)
    if m:
        cur = m.group(1)
        secs[cur] = []
        continue
    m = re.match(r'^.*?(?:SND|DEC)33_DumpAll\.java> (.*)$', line.rstrip('\r\n'))
    if m and cur:
        t = m.group(1).rstrip()
        if t.endswith(' (GhidraScript)'):
            t = t[:-len(' (GhidraScript)')]
        if not t.startswith('###'):
            secs[cur].append(t)
for name, lines in secs.items():
    out = prefix + '_' + name + '.txt'
    with open(out, 'w', encoding='utf-8', newline='\n') as o:
        o.write('\n'.join(lines) + '\n')
    print(name, len(lines), '->', out)
