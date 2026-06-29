@echo off
REM ============================================================
REM  Launch the INFLATION Dash app
REM  Double-click this file to start the dashboard.
REM ============================================================

REM Move to the folder where this .bat lives (project root)
cd /d "%~dp0"

REM Use the project's virtual-env Python
set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo [ERROR] Could not find the virtual environment at:
    echo         %PYTHON%
    echo Create it first, then re-run this file.
    pause
    exit /b 1
)

REM Open the browser only AFTER the server is actually accepting connections.
REM The app can take 10-20s to start, so a fixed delay is unreliable; instead a
REM background PowerShell polls the server and opens the browser once it answers.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 90;$i++){ try { if((Invoke-WebRequest 'http://127.0.0.1:8050' -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200){ Start-Process 'http://127.0.0.1:8050'; break } } catch { Start-Sleep -Milliseconds 700 } }"

REM Start the Dash app (must run from inside dash_app for its sibling imports)
cd /d "%~dp0dash_app"
echo Starting Dash app on http://127.0.0.1:8050 ...
echo The browser will open automatically once the server is ready (10-20s).
echo Press Ctrl+C in this window to stop the app.
echo.
"%PYTHON%" app.py

echo.
echo The Dash app has stopped.
pause
