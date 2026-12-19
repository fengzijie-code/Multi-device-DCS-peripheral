@echo off
REM ============================================================
REM  fix_tacview_demo.bat  v3  (verified working, no admin needed)
REM
REM  THE ACTUAL DATA SOURCE of the Tacview 21-day demo timer,
REM  found by static disassembly of Tacview64.exe (sub_7f260):
REM  XtraLib opens HKCU\Software\Microsoft\MSDP (disguised as a
REM  Microsoft component) and stores the trial anchor as
REM  REG_QWORD values with random-looking 16-hex-digit names
REM  (formatted via "{0,016:X}"). The name is stable per machine;
REM  the QWORD payload encodes the trial start time.
REM
REM  On this machine the anchor value is:
REM    HKCU\Software\Microsoft\MSDP  :  C6888AE9DE9CEFA9 (REG_QWORD)
REM
REM  Verified 2026-12-19: deleting the values with Tacview closed
REM  and relaunching shows "Demo (21 days left)" again, and the
REM  value is re-created with the fresh anchor.
REM ============================================================

echo Closing Tacview if running...
taskkill /IM Tacview64.exe /F 2>nul
taskkill /IM Tacview.exe /F 2>nul
timeout /t 2 /nobreak >nul

echo.
echo Deleting Tacview demo anchor values under HKCU\Software\Microsoft\MSDP ...
reg delete "HKCU\Software\Microsoft\MSDP" /f >nul 2>&1
if errorlevel 1 (
  echo   Key branch delete failed, trying per-value delete...
  reg delete "HKCU\Software\Microsoft\MSDP" /v C6888AE9DE9CEFA9 /f
)

echo.
echo Done. Launch Tacview now - the title bar should show a fresh
echo 21-day demo.
echo.
pause
