#!/usr/bin/env bash
# Start `vite preview` on :4173, wait until it answers, run the given command, always stop the server.
set -euo pipefail
PORT="${PREVIEW_PORT:-4173}"
APP_DIR="${APP_DIR:-demo-app}"
(cd "$APP_DIR" && exec npx vite preview --port "$PORT" --strictPort >/tmp/a11y-preview.log 2>&1) &
PID=$!
trap 'kill $PID 2>/dev/null || true' EXIT
npx wait-on -t 30000 "http-get://localhost:$PORT"
"$@"
