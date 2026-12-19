@echo off
setlocal
title Tacview Remnant Cleaner

REM ============================================================
REM  Tacview full remnant cleanup script
REM  Run as Administrator (right-click - Run as administrator)
REM  Content is pure ASCII on purpose: avoids cmd encoding issues.
REM  NOTE: installer package is kept on purpose (user decision).
REM  NOTE: Amcache.hve is NOT deleted - it is a live system
REM        database locked by Windows; its Tacview stub entries
REM        are pruned automatically, no reboot tricks needed.
REM ============================================================

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] This script must run as Administrator.
    echo         Right-click the .bat and choose "Run as administrator".
    pause
    exit /b 1
)

echo.
echo === Tacview remnant cleanup ===
echo.

echo [1/6] Removing firewall rules (4 inbound rules named Tacview)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'Tacview' } | ForEach-Object { Write-Host ('    removing rule: ' + $_.DisplayName + ' (' + $_.Direction + ')'); $_ | Remove-NetFirewallRule }"

echo [2/6] Removing Tacview trace logs in Temp (%TEMP%\Tacview)...
rmdir /s /q "%LOCALAPPDATA%\Temp\Tacview" 2>nul

echo [3/6] Removing Recent shortcuts (lnk files)...
del /f /q "%APPDATA%\Microsoft\Windows\Recent\*acview*.lnk" 2>nul

echo [4/6] Removing jump list files that contain Tacview records...
echo     (note: the last two belong to other apps that opened Tacview recordings)
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\ea6fde1a103b22c2.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\afa8ce1a028c3dd7.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\f01b4d95cf55d32a.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\5f7b5f1e01b83767.automaticDestinations-ms" 2>nul

echo [5/6] Cleaning MuiCache registry entries (16 items)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$k = 'HKCU:\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache'; $names = (Get-Item $k).GetValueNames() | Where-Object { $_ -match 'Tacview' }; foreach ($n in $names) { Remove-ItemProperty -Path $k -Name $n -ErrorAction SilentlyContinue; Write-Host ('    removed: ' + $n) }; if (-not $names) { Write-Host '    nothing to remove' }"

echo [6/6] Removing Steam app registry key and library cache...
reg delete "HKCU\Software\Valve\Steam\Apps\1174860" /f 2>nul
rmdir /s /q "D:\Steam\appcache\librarycache\1174860" 2>nul

echo.
echo Skipped on purpose (auto-managed, no action needed):
echo     - Amcache.hve stub entries      (pruned by Windows over time;
echo                                      the .hve itself is locked while
echo                                      Windows runs - do NOT delete it)
echo     - DCS dcs.log Tacview lines     (rotates on next DCS start)
echo     - Steam logs                    (rotated per Steam session)
echo     - Edge browser history          (clear manually in Edge if wanted)

echo.
echo === Cleanup finished. ===
echo Verification tips:
echo   firewall : Get-NetFirewallRule ^| findstr Tacview    (should be empty)
echo   registry : reg query "HKCU\Software\Valve\Steam\Apps\1174860" (should fail)
echo   temp     : dir "%LOCALAPPDATA%\Temp\Tacview"          (should fail)
echo.
pause
