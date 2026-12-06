@echo off
setlocal
set "PILOT_PYTHON=C:\WORK D\FieldFactor\runtime\python.exe"
set "PILOT_SCRIPT=%~dp0app\core\sky_core_ai\secrets.py"
if not exist "%PILOT_PYTHON%" (
  echo Python runtime was not found.
  goto :finish
)
if not exist "%PILOT_SCRIPT%" (
  echo Pilot key script was not found next to this launcher.
  goto :finish
)
"%PILOT_PYTHON%" -X utf8 -B "%PILOT_SCRIPT%" set
if errorlevel 1 echo Key was not saved. Read the error above.
:finish
echo.
pause
