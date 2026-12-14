@echo off
setlocal
cd /d "%~dp0"
if not exist "app.py" (
    echo Extract all files before running this launcher.
    pause
    exit /b 1
)
where python >nul 2>nul
if not errorlevel 1 (
    python app.py --ai
) else (
    py -3 app.py --ai
)
if errorlevel 1 echo PARITY could not start. See the error above.
pause
