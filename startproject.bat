@echo off
echo Starting Decisio Flask Application...

echo Installing dependencies (if any)...
py -m pip install -r requirements.txt

echo ===================================================
echo Server starting at: http://127.0.0.1:5000/
echo ===================================================
echo.

echo Opening browser in a few seconds...
start http://127.0.0.1:5000/

echo Running app.py...
py app.py

pause
