@echo off
setlocal
cd /d C:\firmware_temp\tools\aeon
rem Fresh projects, imported WITHOUT analysis, so no stale mis-aligned instruction from an
rem earlier analysis can block the self-disassembling sweep.  New folder + new project names;
rem nothing existing is deleted or modified.
if not exist C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh mkdir C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh sndopfresh -processor aeon:LE:32:default -import C:\firmware_temp\aeon_validate\snd_op_work\snd_op.bin -noanalysis -postScript SND33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_op4.log
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work\proj_fresh sndoursfresh -processor aeon:LE:32:default -import C:\firmware_temp\aeon_validate\r27_work\snd_full.bin -noanalysis -postScript SND33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_ours4.log
echo ALLDONE
