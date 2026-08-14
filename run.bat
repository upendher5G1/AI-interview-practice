@echo off
REM ============================================================
REM  PrepDeck AI (interviewprep) - Windows run script
REM  Starts the Django development server.
REM  Run setup.bat first if you have not already.
REM ============================================================

cd /d "%~dp0"

if not exist venv\Scripts\python.exe (
    echo ERROR: Virtual environment not found. Run setup.bat first.
    exit /b 1
)

if not exist .env (
    echo ERROR: .env not found. Run setup.bat first, or copy .env.example to .env manually.
    exit /b 1
)

echo Starting PrepDeck AI development server...
echo Open http://127.0.0.1:8000/ in your browser once it says "Starting development server".
echo Press CTRL+C to stop.
echo.

venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
