@echo off
REM ============================================================
REM  fix_tacview_demo.bat  v2  (run as Administrator)
REM
REM  Step 2 of the demo-timer investigation:
REM  The DirectInput keys were already removed (v1) and the demo
REM  timer did NOT reset, so the remaining machine-scope survivor
REM  with a frozen first-run timestamp is the Windows Error
REM  Reporting (WER RADAR) heap-leak-diagnosis key:
REM
REM    HKLM\SOFTWARE\Microsoft\RADAR\HeapLeakDetection\
REM        DiagnosedApplications\Tacview64.exe
REM      LastDetectionTime = 2026-12-04 22:13:53
REM
REM  It is created the first time Tacview triggers WER heap-leak
REM  diagnosis (7 minutes after the very first launch), survives
REM  uninstall and reinstalls, and is readable by normal users -
REM  which the app itself is.
REM
REM  Deleting it is safe: WER re-creates the entry with a fresh
REM  timestamp the next time Tacview runs.
REM ============================================================

echo Closing Tacview if running...
taskkill /IM Tacview64.exe /F 2>nul
taskkill /IM Tacview.exe /F 2>nul

echo.
echo Deleting WER RADAR diagnosis entry...
reg delete "HKLM\SOFTWARE\Microsoft\RADAR\HeapLeakDetection\DiagnosedApplications\Tacview64.exe" /f

echo.
echo Done. Launch Tacview now - the title bar should show a fresh
echo 21-day demo instead of 7.
echo.
pause
