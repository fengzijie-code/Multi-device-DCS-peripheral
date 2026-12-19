@echo off
setlocal
REM ============================================================
REM  trace_tacview.bat v2 (run as Administrator)
REM  Self-verifying Process Monitor capture of Tacview startup.
REM ============================================================

if not exist C:\PM md C:\PM
copy /y "D:\git-clone-fengzijie_code\Multi-device DCS peripheral\.workbuddy\Procmon64.exe" C:\PM\ >nul

set PM=C:\PM\Procmon64.exe
set LOG=C:\PM\run.log

echo === trace run %date% %time% === > "%LOG%"

taskkill /IM Tacview64.exe /F >>"%LOG%" 2>&1
taskkill /IM Procmon64.exe /F >>"%LOG%" 2>&1
del /q C:\PM\tacview_trace.pml C:\PM\tacview_trace.csv 2>nul

echo [1] starting capture... >>"%LOG%"
"%PM%" /AcceptEula /Quiet /Minimized /BackingFile C:\PM\tacview_trace.pml >>"%LOG%" 2>&1
timeout /t 6 /nobreak >nul
echo [1] procmon alive? >>"%LOG%"
tasklist /FI "IMAGENAME eq Procmon64.exe" >>"%LOG%" 2>&1

echo [2] launching Tacview... >>"%LOG%"
start "" "C:\Program Files (x86)\Tacview\Tacview64.exe"
timeout /t 18 /nobreak >nul
echo [2] tacview alive during capture? >>"%LOG%"
tasklist /FI "IMAGENAME eq Tacview64.exe" >>"%LOG%" 2>&1
taskkill /IM Tacview64.exe /F >>"%LOG%" 2>&1

echo [3] stopping capture... >>"%LOG%"
"%PM%" /Terminate >>"%LOG%" 2>&1
timeout /t 8 /nobreak >nul

echo [4] converting to CSV... >>"%LOG%"
"%PM%" /OpenLog C:\PM\tacview_trace.pml /SaveAs C:\PM\tacview_trace.csv >>"%LOG%" 2>&1

echo [5] results: >>"%LOG%"
for %%F in (C:\PM\tacview_trace.csv) do echo csv size: %%~zF bytes >>"%LOG%"
findstr /C:"Tacview64.exe" C:\PM\tacview_trace.csv > C:\PM\tacview_rows.txt 2>&1
for %%F in (C:\PM\tacview_rows.txt) do echo tacview rows: %%~zF bytes >>"%LOG%"

type "%LOG%"
echo.
echo DONE. Files: C:\PM\tacview_trace.csv (+ .pml, run.log)
pause
