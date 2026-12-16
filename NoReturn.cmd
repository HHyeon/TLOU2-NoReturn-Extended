@echo off
setlocal
set "PYTHONUTF8=1"
where py.exe >nul 2>&1
if not errorlevel 1 (
  py -3 -B "%~dp0main.py" menu
  goto done
)
python -V >nul 2>&1
if not errorlevel 1 (
  python -B "%~dp0main.py" menu
  goto done
)
echo Install Python 3.12 or later from https://www.python.org/downloads/windows/ and enable PATH.
pause
exit /b 1
:done
set "status=%errorlevel%"
pause
exit /b %status%
