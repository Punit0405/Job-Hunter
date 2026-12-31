#!/usr/bin/env bash
# Runs Job Hunter on Linux, WSL or Mac. To also run CVMaker (resume downloads), use ./start-all.sh
#   PORT=8100 ./start.sh    use another port
set -e
cd "$(dirname "$0")"
PORT="${PORT:-8000}"
PLATFORM="$(uname -s)-$(uname -m)"

# A Mac's own python3 is often too old, so look for a newer one next to it.
PYTHON=""
for p in python3 python3.14 python3.13 python3.12 python3.11 python3.10; do
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then PYTHON="$p"; break; fi
done
[ -n "$PYTHON" ] || { echo "Python 3.10 or newer is needed. On a Mac: brew install python"; exit 1; }
command -v npm >/dev/null || { echo "Node.js 16 or newer is needed. On a Mac: brew install node"; exit 1; }

echo "Installing Python packages (first time only takes a minute)..."
if "$PYTHON" -c 'import venv, ensurepip' >/dev/null 2>&1; then
  # One environment per platform, so the folder can be copied between computers.
  VENV="$PWD/.venv/$PLATFORM"
  "$VENV/bin/python" -m pip --version >/dev/null 2>&1 || "$PYTHON" -m venv --clear "$VENV"
  PYTHON="$VENV/bin/python"
  "$PYTHON" -m pip install -q --disable-pip-version-check -r backend/requirements.txt
else
  "$PYTHON" -m pip install --user -q -r backend/requirements.txt || { echo "Try: sudo apt install python3-venv"; exit 1; }
fi

# UI packages contain programs built for one platform; reinstall them after moving to another computer.
if [ "$(cat frontend/node_modules/.platform 2>/dev/null)" != "$PLATFORM" ]; then
  echo "Installing UI packages..."
  rm -rf frontend/node_modules
  (cd frontend && npm ci --no-audit --no-fund)
  echo "$PLATFORM" > frontend/node_modules/.platform
fi

echo "Building UI..."
(cd frontend && npm run build --silent)

echo ""
echo "Job Hunter is running at http://localhost:$PORT"
echo "Press Ctrl+C to stop."
cd backend
"$PYTHON" -m uvicorn app:app --port "$PORT"
