#!/bin/bash
# Qwen4 CAD service on :8002 — adopts a live one, starts the baked Qwen4 CAD model otherwise.
cd ~/Xenithium-rc || exit 1
SERVED=$(curl -s -m 3 http://127.0.0.1:8002/v1/models 2>/dev/null)
if echo "$SERVED" | grep -qE 'cad-qwen4|cad-lora'; then
  PID=$(pgrep -f "xenithium-server --settings .*/cad-.*\.env" | head -1)
  [ -n "$PID" ] || { echo "[sparkdash] served but no server process found"; exit 1; }
  exec tail --pid="$PID" -f /dev/null
fi
source scripts/oneapi-env.sh || exit 1
SERVE_ENV=$HOME/Xenithium/models/cad-qwen4.env setsid --fork scripts/start-server.sh
for i in $(seq 1 150); do
  sleep 2
  if curl -s -m 2 http://127.0.0.1:8002/health >/dev/null 2>&1; then
    PID=$(pgrep -f "xenithium-server --settings .*/cad-.*\.env" | head -1)
    [ -n "$PID" ] || exit 1
    exec tail --pid="$PID" -f /dev/null
  fi
done
echo "[sparkdash] server did not answer on :8002 within 300 s"
exit 1
