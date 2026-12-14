@echo off
cd /d "%~dp0"
title MediCare HMS - Hospital Management System

echo [1/3] Checking Python packages...
python -c "import flask, pymysql" 2>nul
if errorlevel 1 (
    echo Installing required packages...
    python -m pip install -r requirements.txt
)

echo [2/3] Checking MariaDB on port 3307...
netstat -ano | findstr ":3307 " | findstr "LISTENING" >nul
if errorlevel 1 (
    if exist "C:\xampp\mysql\bin\mysqld.exe" (
        echo Starting XAMPP MariaDB on port 3307...
        start "MariaDB-3307" /min "C:\xampp\mysql\bin\mysqld.exe" --defaults-file="C:\xampp\mysql\bin\my.ini" --port=3307
        timeout /t 3 /nobreak >nul
    ) else (
        echo [Warning] XAMPP MariaDB not found at C:\xampp\mysql\bin\mysqld.exe. Make sure MariaDB is running.
    )
)

echo [3/3] Starting Hospital Management System...
echo Open http://127.0.0.1:5000 in your browser.  (Login: admin / admin123)
start "" http://127.0.0.1:5000/index
python app.py
pause
