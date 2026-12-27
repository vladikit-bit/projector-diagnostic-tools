@echo off
setlocal
cd /d C:\firmware_temp\tools\aeon
rem Fresh, analysis-free self-disassembling sweeps of the three DEC images (ours, OnePlus, alt
rem build) so that every DEC negative can be re-verified on complete listings.  New folder and
rem project names; nothing existing is deleted or modified.
if not exist C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh mkdir C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh decoursfresh -processor aeon:LE:32:default -import C:\firmware_temp\aeon_validate\snd_op_work\dec_ours.bin -noanalysis -postScript DEC33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_dec_ours.log
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh decopfresh -processor aeon:LE:32:default -import C:\firmware_temp\aeon_validate\snd_op_work\dec_op.bin -noanalysis -postScript DEC33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_dec_op.log
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh decaltfresh -processor aeon:LE:32:default -import C:\firmware_temp\aeon_validate\snd_op_work\dec_alt.bin -noanalysis -postScript DEC33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_dec_alt.log
echo ALLDONE
