#!/bin/bash
# Stop whichever CAD server is on :8002 (cad-lora-27b, cad-lora-r2, or cad-qwen4).
# Matches the settings-file launch (--settings .../cad-*.env); anchored to the
# server binary so sparkdash job wrappers (bash -c ...) never match.
cd ~/Xenithium || exit 1
PID=$(pgrep -f "xenithium-server --settings .*/cad-.*\.env" | head -1)
if [ -n "$PID" ]; then
  kill "$PID"
  for i in $(seq 1 120); do
    ss -ltn | grep -q ":8002 " || { echo "[sparkdash] stopped"; exit 0; }
    sleep 1
  done
  echo "[sparkdash] port 8002 did not clear in 120 s"
  exit 1
fi
echo "[sparkdash] no server process found"
exit 0
