@echo off
setlocal
title Tacview Remnant Cleaner

REM ============================================================
REM  Tacview full remnant cleanup script (incl. Amcache surgery)
REM  Run as Administrator (right-click - Run as administrator)
REM
REM  Amcache strategy (pure ASCII, no reboot-to-safe-mode needed):
REM   1. copy Amcache.hve (+ .LOG1/.LOG2) from a VSS snapshot
REM   2. load the copy offline via "reg load", delete every
REM      registry subkey whose name matches "tacview"
REM   3. unload -> clean flushed hive copy
REM   4. schedule PendingFileRenameOperations:
REM      delete original hive + old logs at boot, then rename the
REM      cleaned copy over the original. Windows rebuilds fresh
REM      transaction logs on next start.
REM   5. REBOOT (once) to apply. If the swap fails at boot, the
REM      pending entries stay queued and retry next boot; if the
REM      hive were ever unreadable, Windows simply rebuilds it.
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

echo [1/7] Removing firewall rules (inbound rules named Tacview)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'Tacview' } | ForEach-Object { Write-Host ('    removing rule: ' + $_.DisplayName + ' (' + $_.Direction + ')'); $_ | Remove-NetFirewallRule }"

echo [2/7] Removing Tacview trace logs in Temp...
rmdir /s /q "%LOCALAPPDATA%\Temp\Tacview" 2>nul

echo [3/7] Removing Recent shortcuts (lnk files)...
del /f /q "%APPDATA%\Microsoft\Windows\Recent\*acview*.lnk" 2>nul

echo [4/7] Removing jump list files that contain Tacview records...
echo     (note: the last two belong to other apps that opened Tacview recordings)
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\ea6fde1a103b22c2.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\afa8ce1a028c3dd7.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\f01b4d95cf55d32a.automaticDestinations-ms" 2>nul
del /f /q "%APPDATA%\Microsoft\Windows\Recent\AutomaticDestinations\5f7b5f1e01b83767.automaticDestinations-ms" 2>nul

echo [5/7] Cleaning MuiCache registry entries...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$k = 'HKCU:\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache'; $names = (Get-Item $k).GetValueNames() | Where-Object { $_ -match 'Tacview' }; foreach ($n in $names) { Remove-ItemProperty -Path $k -Name $n -ErrorAction SilentlyContinue; Write-Host ('    removed: ' + $n) }; if (-not $names) { Write-Host '    nothing to remove' }"

echo [6/7] Removing Steam app registry key and library cache...
reg delete "HKCU\Software\Valve\Steam\Apps\1174860" /f 2>nul
rmdir /s /q "D:\Steam\appcache\librarycache\1174860" 2>nul

echo.
echo [7/7] Amcache.hve stub surgery (Tacview entries)...
del /f /q "%LOCALAPPDATA%\Temp\Amcache_clean.hve" 2>nul
del /f /q "%LOCALAPPDATA%\Temp\Amcache_clean.LOG1" 2>nul
del /f /q "%LOCALAPPDATA%\Temp\Amcache_clean.LOG2" 2>nul

echo     7a. taking VSS snapshot and copying hive + logs...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$r = Invoke-CimMethod -ClassName Win32_ShadowCopy -MethodName Create -Arguments @{Volume='C:\'}; if ($r.ReturnValue -ne 0) { Write-Host ('    VSS create failed: ' + $r.ReturnValue); exit 1 }; $sc = Get-CimInstance Win32_ShadowCopy | Sort-Object InstallDate | Select-Object -Last 1; [IO.File]::Copy($sc.DeviceObject + '\Windows\appcompat\Programs\Amcache.hve', '%TEMP%\Amcache_clean.hve'); [IO.File]::Copy($sc.DeviceObject + '\Windows\appcompat\Programs\Amcache.LOG1', '%TEMP%\Amcache_clean.LOG1'); [IO.File]::Copy($sc.DeviceObject + '\Windows\appcompat\Programs\Amcache.LOG2', '%TEMP%\Amcache_clean.LOG2'); $sc | Invoke-CimMethod -MethodName Delete | Out-Null; Write-Host '    copied OK, snapshot deleted'"
if %errorlevel% neq 0 goto amcache_fail

echo     7b. loading hive copy offline and deleting Tacview keys...
reg load HKLM\_TacClean "%TEMP%\Amcache_clean.hve" >nul 2>&1
if %errorlevel% neq 0 goto amcache_fail
powershell -NoProfile -ExecutionPolicy Bypass -Command "$del = Get-ChildItem 'HKLM:\_TacClean' -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -match 'tacview' }; foreach ($k in $del) { Write-Host ('    deleting key: ' + $k.Name); Remove-Item -LiteralPath $k.PSPath -Recurse -Force -ErrorAction SilentlyContinue }; if (-not $del) { Write-Host '    no tacview keys found' }"
reg unload HKLM\_TacClean >nul 2>&1
if %errorlevel% neq 0 goto amcache_fail
del /f /q "%TEMP%\Amcache_clean.LOG1" 2>nul
del /f /q "%TEMP%\Amcache_clean.LOG2" 2>nul

echo     7c. fixing file ACLs (SYSTEM must own the hive)...
icacls "%TEMP%\Amcache_clean.hve" /inheritance:r /grant "*S-1-5-18:F" "*S-1-5-32-544:F" >nul 2>&1

echo     7d. scheduling boot-time swap (PendingFileRenameOperations)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$sm = 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager'; $ops = @(); $old = (Get-ItemProperty -Path $sm -Name PendingFileRenameOperations -ErrorAction SilentlyContinue).PendingFileRenameOperations; if ($old) { $ops += $old }; $ops += '\??\C:\Windows\appcompat\Programs\Amcache.hve', ''; $ops += '\??\%TEMP%\Amcache_clean.hve', '\??\C:\Windows\appcompat\Programs\Amcache.hve'; $ops += '\??\C:\Windows\appcompat\Programs\Amcache.LOG1', ''; $ops += '\??\C:\Windows\appcompat\Programs\Amcache.LOG2', ''; Set-ItemProperty -Path $sm -Name PendingFileRenameOperations -Value $ops -Type MultiString; Write-Host ('    pending operations queued: ' + ($ops.Count / 2))"
goto amcache_ok

:amcache_fail
reg unload HKLM\_TacClean >nul 2>&1
echo     [WARN] Amcache surgery failed - skipping the swap.
echo            The stub entries will stay until Windows prunes them.
echo            (Nothing else was harmed; other cleanup steps are done.)
goto after_amcache

:amcache_ok
echo     Swap scheduled. REBOOT once to apply.
echo     After reboot: if "%LOCALAPPDATA%\Temp\Amcache_clean.hve" is gone,
echo     the swap succeeded and the stubs are gone with it.

:after_amcache
echo.
echo === Cleanup finished. ===
echo Skipped on purpose (auto-managed, no action needed):
echo     - DCS dcs.log Tacview lines     (rotates on next DCS start)
echo     - Steam logs                    (rotated per Steam session)
echo     - Edge browser history          (clear manually in Edge if wanted)
echo.
echo Verification after reboot:
echo   reg load HKLM\_Verify "%LOCALAPPDATA%\Temp\Amcache_clean.hve"  ^| this fails = swap done
echo   Get-ChildItem HKLM:\_Verify -Recurse ^| findstr tacview       (run as admin after loading)
echo.
pause
