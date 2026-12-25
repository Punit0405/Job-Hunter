#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "Installing Python packages (first time only takes a minute)..."
python3 -m pip install --user -q -r backend/requirements.txt

if [ ! -d frontend/node_modules ]; then
  echo "Installing UI packages..."
  (cd frontend && npm install --no-audit --no-fund)
fi

echo "Building UI..."
(cd frontend && npm run build --silent)

echo ""
echo "Job Hunter is running at http://localhost:8000"
echo "Press Ctrl+C to stop."
cd backend
python3 -m uvicorn app:app --port 8000
