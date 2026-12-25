@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv 2>nul || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo Python not found. Install Python 3.10+ from python.org
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Installation failed. Check the internet connection.
  pause
  exit /b 1
)
echo VITALIS: http://127.0.0.1:8000
echo Admin:   admin@vitalis.kz / Admin12345
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 60;$i++){try{Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/login | Out-Null; Start-Process http://127.0.0.1:8000; break}catch{Start-Sleep -Milliseconds 500}}"
".venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000
pause
