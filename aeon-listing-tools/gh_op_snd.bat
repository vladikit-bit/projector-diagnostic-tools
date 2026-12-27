@echo off
setlocal
cd /d C:\firmware_temp\tools\aeon
rem Step 1: import with auto-analysis, then dump every decodable instruction (bytes column).
"C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work sndop -processor aeon:LE:32:default -import C:\firmware_temp\aeon_validate\snd_op_work\snd_op.bin -analysisTimeoutPerFile 900 -scriptPath C:\firmware_temp\aeon_validate\scripts -postScript SND32_DumpAll.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_op1.log -overwrite
rem Step 2: on the analysed program, dump only real (analysed) instructions.
"C:\ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat" C:\firmware_temp\aeon_validate\snd_op_work sndop -process snd_op.bin -noanalysis -scriptPath C:\firmware_temp\gs -postScript SND33_RealCode.java -log C:\firmware_temp\aeon_validate\snd_op_work\run_op2.log
echo ALLDONE
