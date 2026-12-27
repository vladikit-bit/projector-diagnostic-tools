@echo off
setlocal
cd /d C:\firmware_temp\tools\aeon
rem Self-disassembling full sweep (SND33_DumpAll) for our SND and the OnePlus SND.
rem Java scripts only load from the default user script dir on this machine, so no -scriptPath.
rem Both programs already exist in their projects; -noanalysis + -process never re-analyses.
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work sndop -process snd_op.bin -noanalysis -postScript SND33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_op3.log
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\ghidra_snd sndproj4 -process snd_full.bin -noanalysis -postScript SND33_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_ours3.log
echo ALLDONE
