@echo off
setlocal
REM ============================================================
REM  trace_tacview.bat v3 (run as Administrator)
REM  Renamed Procmon (defeats image-name based anti-monitoring)
REM  + liveness logging to see if Tacview kills the tracer.
REM ============================================================

if not exist C:\PM md C:\PM
copy /y "%~dp0..\..\tools\Procmon64.exe" C:\PM\ >nul 2>&1 || copy /y "D:\git-clone-fengzijie_code\Multi-device DCS peripheral\.workbuddy\Procmon64.exe" C:\PM\ >nul
copy /y C:\PM\Procmon64.exe C:\PM\PM64.exe >nul

set PM=C:\PM\PM64.exe
set LOG=C:\PM\run3.log

echo === trace v3 %date% %time% === > "%LOG%"

taskkill /IM Tacview64.exe /F >>"%LOG%" 2>&1
taskkill /IM PM64.exe /F >>"%LOG%" 2>&1
taskkill /IM Procmon64.exe /F >>"%LOG%" 2>&1
del /q C:\PM\t2.pml C:\PM\t2.csv 2>nul

echo [1] start capture (renamed PM64)... >>"%LOG%"
"%PM%" /AcceptEula /Quiet /Minimized /BackingFile C:\PM\t2.pml >>"%LOG%" 2>&1
timeout /t 6 /nobreak >nul
tasklist /FI "IMAGENAME eq PM64.exe" >>"%LOG%" 2>&1

echo [2] launch Tacview... >>"%LOG%"
start "" "C:\Program Files (x86)\Tacview\Tacview64.exe"
timeout /t 3 /nobreak >nul
echo [+3s] PM64 alive? / Tacview alive? >>"%LOG%"
tasklist /FI "IMAGENAME eq PM64.exe" >>"%LOG%" 2>&1
tasklist /FI "IMAGENAME eq Tacview64.exe" >>"%LOG%" 2>&1
timeout /t 5 /nobreak >nul
echo [+8s] PM64 alive? >>"%LOG%"
tasklist /FI "IMAGENAME eq PM64.exe" >>"%LOG%" 2>&1
timeout /t 7 /nobreak >nul
echo [+15s] PM64 alive? / Tacview alive? >>"%LOG%"
tasklist /FI "IMAGENAME eq PM64.exe" >>"%LOG%" 2>&1
tasklist /FI "IMAGENAME eq Tacview64.exe" >>"%LOG%" 2>&1

taskkill /IM Tacview64.exe /F >>"%LOG%" 2>&1

echo [3] stop capture... >>"%LOG%"
"%PM%" /Terminate >>"%LOG%" 2>&1
timeout /t 10 /nobreak >nul

echo [4] convert... >>"%LOG%"
"%PM%" /OpenLog C:\PM\t2.pml /SaveAs C:\PM\t2.csv >>"%LOG%" 2>&1

echo [5] results >>"%LOG%"
for %%F in (C:\PM\t2.csv) do echo csv size: %%~zF >>"%LOG%"
findstr /C:"Tacview64.exe" C:\PM\t2.csv > C:\PM\t2_rows.txt 2>&1
for %%F in (C:\PM\t2_rows.txt) do echo tacview rows bytes: %%~zF >>"%LOG%"

type "%LOG%"
echo DONE.
pause
