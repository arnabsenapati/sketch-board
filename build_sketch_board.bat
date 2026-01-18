@echo off
setlocal
cd /d "%~dp0"

set "SEVEN_ZIP=C:\Program Files\7-Zip\7z.exe"
if not exist "%SEVEN_ZIP%" (
  echo [Error] 7-Zip not found at "%SEVEN_ZIP%".
  exit /b 1
)

set "OUT_DIR=%~dp0dist_sketch_board"
if not exist "%OUT_DIR%" mkdir "%OUT_DIR%"

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "TS=%%i"
set "ZIP_FILE=%OUT_DIR%\sketch_board_portable_%TS%.zip"

"%SEVEN_ZIP%" a -tzip -mx0 -aoa "%ZIP_FILE%" ^
  "%~dp0.venv" ^
  "%~dp0main.py" ^
  "%~dp0run_sketch_board.bat"
