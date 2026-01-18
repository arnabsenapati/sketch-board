@echo off
setlocal

set "APP_DIR=%~dp0"
set "PYTHON=%APP_DIR%.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
  echo Error: venv python not found at "%PYTHON%".
  echo Please recreate the venv or run the app with a system Python.
  exit /b 1
)

"%PYTHON%" "%APP_DIR%main.py"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
  echo.
  echo App exited with code %EXIT_CODE%.
  pause
)

endlocal
