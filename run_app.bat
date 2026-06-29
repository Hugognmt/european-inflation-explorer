@echo off
REM ============================================================
REM  European Inflation Explorer - one-click launcher (Dash)
REM  Double-click this file to start the app and open it in your browser.
REM ============================================================
setlocal
cd /d "%~dp0"

REM Use the project virtual environment if present, else the system Python.
if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    set "PY=python"
)

echo Starting European Inflation Explorer...
echo Opening http://127.0.0.1:8050 in your browser.

REM Open the browser shortly (the server takes a second to come up).
start "" http://127.0.0.1:8050

REM Launch the Dash app (this window stays open while the app runs).
"%PY%" "dash_app\app.py"

echo.
echo The app has stopped. Press any key to close this window.
pause >nul
endlocal
