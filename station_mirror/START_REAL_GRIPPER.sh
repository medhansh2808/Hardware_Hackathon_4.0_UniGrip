#!/bin/bash
# UniGrip: webcam -> simulation -> real grasp servo (J8). ESP32 tactile stop stays in charge.
cd "$(dirname "$0")"
source ~/UniGrip_MuJoCo/.venv/bin/activate 2>/dev/null
pkill -f "station/studio.py" 2>/dev/null; sleep 1
PORT=$(ls /dev/ttyACM* 2>/dev/null | head -1)
[ -z "$PORT" ] && { echo "ESP32 not found on USB"; exit 1; }
echo "ESP32 on $PORT. Open http://127.0.0.1:8765 and press Ctrl+Shift+R"
exec bash start.sh --port "$PORT" --mirror --commissioned-grasp
