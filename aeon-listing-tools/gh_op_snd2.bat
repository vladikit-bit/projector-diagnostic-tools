@echo off
setlocal
cd /d C:\firmware_temp\tools\aeon
rem Second pass on the already-analysed OnePlus SND program (project sndop): dump every decodable instruction.
rem Java scripts only load from the default user script dir on this machine, so no -scriptPath here.
call "C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work sndop -process snd_op.bin -noanalysis -postScript SND32_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_op2.log
echo ALLDONE
