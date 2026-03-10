#!/bin/zsh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PORTAL_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
RUNTIME_DIR="$PORTAL_ROOT/99_runtime"
PORT=18777
PID_FILE="$RUNTIME_DIR/.portal_server.pid"
BUILD_LOG="/tmp/ai_org_portal_build.log"
SERVER_LOG="/tmp/ai_org_portal.log"

if lsof -ti tcp:$PORT >/dev/null 2>&1; then
  lsof -ti tcp:$PORT | xargs kill >/dev/null 2>&1 || true
  rm -f "$PID_FILE"
  sleep 1
fi

mkdir -p "$RUNTIME_DIR"
cd "$PORTAL_ROOT"
python3 "$PORTAL_ROOT/10_技術データ/12_バックエンド実データ生成/build_portal_runtime.py" >"$BUILD_LOG" 2>&1

nohup python3 -m http.server "$PORT" >"$SERVER_LOG" 2>&1 </dev/null &
SERVER_PID=$!
echo "$SERVER_PID" > "$PID_FILE"
sleep 1
open "http://127.0.0.1:$PORT/10_技術データ/11_フロントエンド画面/index.html"
