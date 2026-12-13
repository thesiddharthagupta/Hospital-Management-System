@echo off
cd /d "%~dp0"
echo Installing required packages (first time only)...
python -m pip install -r requirements.txt
echo.
echo Starting Hospital Management System...
echo Open http://127.0.0.1:5000 in your browser.  (Login: admin / admin123)
start "" http://127.0.0.1:5000
python app.py
pause
