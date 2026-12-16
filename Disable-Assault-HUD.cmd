@echo off
setlocal
set "PWSH=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe"
if not exist "%PWSH%" set "PWSH=pwsh.exe"
"%PWSH%" -NoProfile -File "%~dp0Disable-Assault-HUD.ps1" %1
set "STATUS=%errorlevel%"
pause
exit /b %STATUS%
