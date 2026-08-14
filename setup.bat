@echo off
REM ============================================================
REM  PrepDeck AI (interviewprep) - Windows one-time setup script
REM  Creates the virtual environment, installs dependencies,
REM  creates .env from .env.example, and runs migrations.
REM  Safe to re-run - it will not overwrite an existing .env.
REM ============================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo === Checking Python ===
py --version >nul 2>&1
if %errorlevel%==0 (
    set "PYCMD=py"
) else (
    python --version >nul 2>&1
    if %errorlevel%==0 (
        set "PYCMD=python"
    ) else (
        echo ERROR: Python was not found on PATH. Install Python 3.11+ from https://www.python.org/downloads/
        echo        and make sure to check "Add python.exe to PATH" during install.
        exit /b 1
    )
)
%PYCMD% --version

echo.
echo === Creating virtual environment (venv\) ===
if not exist venv (
    %PYCMD% -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        exit /b 1
    )
) else (
    echo venv\ already exists, skipping creation.
)

echo.
echo === Upgrading pip ===
venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 (
    echo ERROR: Failed to upgrade pip.
    exit /b 1
)

echo.
echo === Installing dependencies from requirements.txt ===
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies. See the error above.
    exit /b 1
)

echo.
echo === Setting up .env ===
if not exist .env (
    copy .env.example .env >nul
    echo Created .env from .env.example.
    echo IMPORTANT: open .env and set DJANGO_SECRET_KEY to a random value before going to production.
) else (
    echo .env already exists, leaving it untouched.
)

echo.
echo === Running Django checks ===
venv\Scripts\python.exe manage.py check
if errorlevel 1 (
    echo ERROR: Django system check failed. See the error above.
    exit /b 1
)

echo.
echo === Applying database migrations ===
venv\Scripts\python.exe manage.py migrate
if errorlevel 1 (
    echo ERROR: Migrations failed. See the error above.
    exit /b 1
)

echo.
echo === Setup complete ===
echo Next steps:
echo   1. (Optional) Create an admin user:  venv\Scripts\python.exe manage.py createsuperuser
echo   2. Start the app:                    run.bat
echo   3. Open in your browser:             http://127.0.0.1:8000/
echo.
endlocal
