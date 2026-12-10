@echo off
title PLACIFY - Career & Placement Platform
cd /D "%~dp0"

echo =====================================================================
echo   PLACIFY - Student Skill Management & Placement Platform
echo   Build Skills. Discover Opportunities. Get Placement Ready.
echo =====================================================================
echo.

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo [SETUP] Created .env from .env.example. Review its settings before continuing.
)

:: Check python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found in your PATH. Please install Python 3.
    pause
    exit /b 1
)

:: Start MariaDB if XAMPP is present and not started
netstat -ano | findstr 3306 >nul 2>&1
if errorlevel 1 (
    echo [INFO] MariaDB is not detected on port 3306. Attempting to start via XAMPP...
    if exist "C:\xampp\mysql\bin\mysqld.exe" (
        start "" /B "C:\xampp\mysql\bin\mysqld.exe" --defaults-file="C:\xampp\mysql\bin\my.ini" --standalone
        timeout /t 3 /nobreak >nul
    )
)

:: Run health check
python app.py check-db
if errorlevel 1 (
    echo [ERROR] Database connection check failed.
    echo Start MariaDB and configure DB_HOST, DB_PORT, DB_USER and DB_PASSWORD in your .env file.
    pause
    exit /b 1
)

echo.
echo [STARTING] Placify Web Application on http://127.0.0.1:5000
echo.
python app.py
pause
