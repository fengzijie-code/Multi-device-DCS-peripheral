@echo off
REM ============================================================
REM  trace_tacview.bat  (run as Administrator)
REM
REM  Records what Tacview64.exe actually reads at startup using
REM  Process Monitor, then exports the trace to CSV for analysis.
REM  This will reveal exactly which registry key / file holds the
REM  demo start date.
REM ============================================================

set PROCMON="D:\git-clone-fengzijie_code\Multi-device DCS peripheral\.workbuddy\Procmon64.exe"
set TRACE=D:\git-clone-fengzijie_code\Multi-device DCS peripheral\.workbuddy\tacview_trace

taskkill /IM Tacview64.exe /F 2>nul
taskkill /IM Procmon64.exe /F 2>nul

echo Starting Process Monitor capture...
%PROCMON% /AcceptEula /Quiet /Minimized /BackingFile "%TRACE%.pml"
timeout /t 4 /nobreak >nul

echo Launching Tacview (capturing)...
start "" "C:\Program Files (x86)\Tacview\Tacview64.exe"
timeout /t 20 /nobreak >nul
taskkill /IM Tacview64.exe /F 2>nul

echo Stopping capture and exporting CSV (this may take a minute)...
%PROCMON% /Terminate
timeout /t 3 /nobreak >nul
%PROCMON% /OpenLog "%TRACE%.pml" /SaveAs "%TRACE%.csv"

echo.
echo DONE. Trace saved to:
echo   %TRACE%.csv
echo Close any Procmon window, then tell the assistant the trace is ready.
echo.
pause
