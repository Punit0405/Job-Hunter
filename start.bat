@echo off
cd /d "%~dp0"
echo Installing Python packages (first time only takes a minute)...
python -m pip install -q -r backend\requirements.txt
if not exist frontend\node_modules (
  echo Installing UI packages...
  cd frontend
  call npm install --no-audit --no-fund
  cd ..
)
echo Building UI...
cd frontend
call npm run build --silent
cd ..\backend
echo.
echo Job Hunter is running at http://localhost:8000
start "" http://localhost:8000
python -m uvicorn app:app --port 8000
