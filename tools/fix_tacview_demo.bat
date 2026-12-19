@echo off
REM ============================================================
REM  fix_tacview_demo.bat  (run as Administrator)
REM
REM  Purpose: reset the Tacview 21-day demo timer.
REM
REM  Root cause: Windows caches a DirectInput device-mapping key
REM  per executable at:
REM    HKLM\SOFTWARE\Microsoft\DirectInput\<EXENAME><HASH>
REM  The key's timestamp is frozen at the FIRST time the exe ever
REM  ran (2026-12-04 22:06:37 here). Uninstalling Tacview does NOT
REM  delete it, and reinstalling reuses it, so Tacview computes
REM  the demo start date from that timestamp and shows "7 days
REM  left" (= started 14 days ago) even after a clean reinstall.
REM
REM  Deleting these keys is safe: Windows re-creates them with a
REM  fresh timestamp the next time Tacview initializes DirectInput.
REM ============================================================

echo Closing Tacview if running...
taskkill /IM Tacview64.exe /F 2>nul
taskkill /IM Tacview.exe /F 2>nul

echo.
echo Deleting DirectInput cache keys...
reg delete "HKLM\SOFTWARE\Microsoft\DirectInput\TACVIEW64.EXE6AE8BA2605BBE0B0" /f
reg delete "HKLM\SOFTWARE\Microsoft\DirectInput\TACVIEW.EXE6AE8BA0505AA42B0" /f
reg delete "HKLM\SOFTWARE\Microsoft\DirectInput\TACVIEW196SETUP.EXE6AE8BAF54E9262B0" /f

echo.
echo Done. Launch Tacview now - the title bar should show a fresh
echo 21-day demo (e.g. 21 or 20 days left) instead of 7.
echo.
pause
