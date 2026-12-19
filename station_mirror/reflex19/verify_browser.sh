#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p verification
python3 test_offline_run19.py > verification/html.txt 2>&1
check_run19_mode(){
  local name="$1" pid
  shift
  bash start.sh "$@" > "verification/${name}_server.log" 2>&1 &
  pid=$!
  trap 'kill "$pid" 2>/dev/null || true' EXIT
  sleep 1
  kill -0 "$pid"
  python3 -u test_browser_run19.py "$name" > "verification/$name.txt" 2>&1
  if [ "$name" = normal ]; then
    python3 -u test_webcal_run19.py > verification/webcal.txt 2>&1
  fi
  kill "$pid"
  wait "$pid" || true
  trap - EXIT
}
check_run19_mode demo --sensor-demo
check_run19_mode normal
echo "Browser checks passed"
