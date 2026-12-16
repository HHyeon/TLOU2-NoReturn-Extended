@echo off
setlocal
set "PWSH=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe"
if not exist "%PWSH%" set "PWSH=pwsh.exe"
"%PWSH%" -NoProfile -File "%~dp0Restore-V3-1.ps1" %1
if errorlevel 1 (
  echo Restore failed. Check the message above.
  pause
  exit /b 1
)
pause
