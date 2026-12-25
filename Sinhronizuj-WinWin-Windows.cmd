@echo off
chcp 65001 >nul
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Sinhronizuj-WinWin.ps1" %*
set "sync_exit=%errorlevel%"
echo.
pause
exit /b %sync_exit%
