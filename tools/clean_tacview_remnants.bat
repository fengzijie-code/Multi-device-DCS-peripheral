@echo off
setlocal
title Tacview Remnant Cleaner

REM ============================================================
REM  Tacview full remnant cleanup script
REM  Run as Administrator (right-click - Run as administrator)
REM
REM  Amcache strategy (final): byte-level hive surgery proved
REM  unreliable (Win11 kernel validates hive integrity with a
REM  non-standard checksum), so we schedule a boot-time deletion
REM  of Amcache.hve via PendingFileRenameOperations. Windows
REM  rebuilds a fresh, empty inventory database automatically.
REM  This removes ALL stored app-inventory entries, including
REM  every Tacview trace. Windows re-collects inventory for all
REM  installed programs in the background over the next days.
REM  REBOOT once to apply. Failed deletes retry each boot.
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

echo [1/6] Removing firewall rules (inbound rules named Tacview)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'Tacview' } | ForEach-Object { Write-Host ('    removing rule: ' + $_.DisplayName); $_ | Remove-NetFirewallRule }"

echo [2/6] Removing Tacview trace logs in Temp...
rmdir /s /q "%LOCALAPPDATA%\Temp\Tacview" 2>nul
del /f /q "%TEMP%\Amcache_clean.hve" 2>nul

echo [3/6] Removing Recent shortcuts (lnk files)...
del /f /q "%APPDATA%\Microsoft\Windows\Recent\*acview*.lnk" 2>nul

echo [4/6] Removing jump list files that contain Tacview records...
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\ea6fde1a103b22c2.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\afa8ce1a028c3dd7.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\f01b4d95cf55d32a.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\5f7b5f1e01b83767.automaticDestinations-ms" 2>nul

echo [5/6] Cleaning MuiCache registry entries...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$k = 'HKCU:\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache'; $names = (Get-Item $k).GetValueNames() | Where-Object { $_ -match 'Tacview' }; foreach ($n in $names) { Remove-ItemProperty -Path $k -Name $n -ErrorAction SilentlyContinue; Write-Host ('    removed: ' + $n) }; if (-not $names) { Write-Host '    nothing to remove' }"

echo [6/6] Removing Steam app registry key and library cache...
reg delete "HKCU\Software\Valve\Steam\Apps\1174860" /f 2>nul
rmdir /s /q "D:\Steam\appcache\librarycache\1174860" 2>nul

echo.
echo Scheduling boot-time Amcache.hve reset (removes Tacview stubs)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$sm = 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager'; $ops = @(); $old = (Get-ItemProperty -Path $sm -Name PendingFileRenameOperations -ErrorAction SilentlyContinue).PendingFileRenameOperations; if ($old) { $ops += $old }; $ops += '\??\C:\Windows\appcompat\Programs\Amcache.hve', ''; $ops += '\??\C:\Windows\appcompat\Programs\Amcache.LOG1', ''; $ops += '\??\C:\Windows\appcompat\Programs\Amcache.LOG2', ''; Set-ItemProperty -Path $sm -Name PendingFileRenameOperations -Value $ops -Type MultiString; Write-Host ('    pending operations queued: ' + ($ops.Count / 2))"

echo.
echo === Cleanup finished. ===
echo REBOOT once to apply the Amcache reset.
echo   - After reboot Windows rebuilds a fresh, empty Amcache.hve;
echo     all Tacview entries are gone (all app inventory resets and
echo     is re-collected automatically over the next days).
echo   - After reboot verify: if Amcache.hve exists again with a new
echo     timestamp and no Tacview copy remains in Temp, it worked.
echo.
echo Skipped on purpose (auto-managed, no action needed):
echo     - DCS dcs.log Tacview lines     (rotates on next DCS start)
echo     - Steam logs                    (rotated per Steam session)
echo     - Edge browser history          (clear manually in Edge if wanted)
echo.
echo Verification:
echo   Get-NetFirewallRule ^| findstr Tacview               (should be empty)
echo   reg query "HKCU\Software\Valve\Steam\Apps\1174860"  (should fail)
echo.
pause
