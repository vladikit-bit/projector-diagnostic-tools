# aeon-listing-tools — complete AEON (MStar R2 audio DSP) listings and cross-build diffs

Tools used on the TD98 Pro audio-DSP firmware (`aucode_asnd_r2_MS12V22.bin` = SND,
`aucode_adec_r2_MS12V22.bin` = DEC; AEON R2, mixed 2/3/4-byte instructions, big-endian
instruction words). Pure Python 3 + Ghidra headless with the community AEON processor module.

## Why this exists

`SND32_DumpAll.java` (used until 2026-12-27) only *reads* instructions that the Ghidra analyzer
already created. For a raw binary without entry points that is ~19 % of the code — the SND
listing `snd32_clean.txt` was **81 % empty** and the whole S/PDIF block was missing.
`SND33_DumpAll.java` disassembles every offset itself and must run on a program imported with
`-noanalysis` (a previously analysed program keeps mis-aligned stale instructions that block
the correct decode).

## Pipeline

```
gh_snd_fresh.bat                         # Ghidra headless: -noanalysis import + SND33_DumpAll
extract_log.py <log> <out_prefix>        # listing lines out of the Ghidra log
aeon_reach_diff.py reach  <full> <realcode>   # keep reachable real code (jal targets,
                                              # after-return, stack-frame prologues)
aeon_reach_diff.py diff   <realA> <realB> <report>   # normalized cross-build diff:
                                              # report.txt(.struct/.map/.disp)
aeon_reach_diff.py mapaddr <report.map> <addr>...
```

Helpers: `aeon_xref.py` (string/address references: `movhi`+`addi/ori` idiom),
`aeon_mmio.py` (code sites building a `0xB000xxxx` MMIO address), `aeon_func.py`
(piece bounds / side-by-side / classify), `aeon_sitalign.py` (is the neighbourhood of each MMIO
site structurally identical in both builds), `aeon_localside.py` (one site, classified side by
side), `aeon_constcmp.py` (constant multisets around a site), `aeon_gapview.py`,
`aeon_hunks.py` (hunks in an address range).

## Ghidra notes

- processor id must be lowercase: `-processor aeon:LE:32:default`
- Java scripts load only from `%USERPROFILE%\ghidra_scripts\` on the machines where
  `-scriptPath` fails with "Failed to get OSGi bundle containing script" — copy
  `SND33_DumpAll.java` there
- call `analyzeHeadless.bat` with `call` from a batch, or the rest of the batch never runs
- never delete Ghidra projects; use a new folder and project name per run

## Listing-format pitfalls

- `bt.trap 0xN` with bytes `80xx` is a 16-bit register **push**, not a trap
- `bt.jr` (no operand) is the return; `jal` targets are absolute in the listing
- immediates have no `#`; mnemonics can carry a suffix (`bg.sw_0`, `bn.movhi_2`)
- `movhi N` = `N << 16`; strings are referenced as `movhi r3,HI` … `addi r3,r3,LO` (movhi may be
  hoisted many instructions above)
