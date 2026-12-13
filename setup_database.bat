@echo off
cd /d "%~dp0"
echo Installing required packages...
python -m pip install -r requirements.txt
echo.
echo Creating database from schema.sql  (this RESETS all data)
python database.py --init
pause
