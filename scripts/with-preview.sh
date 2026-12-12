#!/usr/bin/env bash
# Start `vite preview` on :4173 in its own process group, wait until it answers, run the command, always stop it.
set -euo pipefail
PORT="${PREVIEW_PORT:-4173}"
APP_DIR="${APP_DIR:-demo-app}"
setsid "$APP_DIR/node_modules/.bin/vite" preview "$APP_DIR" --port "$PORT" --strictPort >/tmp/a11y-preview.log 2>&1 &
PID=$!
trap 'kill -- -$PID 2>/dev/null || true; wait $PID 2>/dev/null || true' EXIT
npx wait-on -t 30000 "http-get://localhost:$PORT"
"$@"
