#!/usr/bin/env bash
# Runs Job Hunter and CVMaker together, on Linux, WSL or Mac. Ctrl+C stops both.
#   ./start-all.sh
#   CVMAKER_DIR=/path/to/CVMaker ./start-all.sh     if CVMaker is not next to this folder
#   CVMAKER_PORT=3100 PORT=8100 ./start-all.sh      use other ports
set -e
cd "$(dirname "$0")"
CVMAKER_DIR="${CVMAKER_DIR:-$PWD/../CVMaker}"
CVMAKER_PORT="${CVMAKER_PORT:-3000}"
export CVMAKER_URL="http://127.0.0.1:$CVMAKER_PORT"

if [ ! -f "$CVMAKER_DIR/start.sh" ]; then
  echo "CVMaker was not found at $CVMAKER_DIR"
  echo "Copy the CVMaker folder next to job-hunter, or set CVMAKER_DIR."
  exit 1
fi

stop_cvmaker() {
  trap - EXIT INT TERM
  echo ""
  echo "Stopping CVMaker..."
  bash "$CVMAKER_DIR/start.sh" stop || true
}

echo "== CVMaker =="
if PORT="$CVMAKER_PORT" bash "$CVMAKER_DIR/start.sh"; then
  trap stop_cvmaker EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
else
  echo ""
  echo "CVMaker did not start (see above). Job Hunter will run, but resume downloads will not work."
fi

echo ""
echo "== Job Hunter =="
bash ./start.sh
