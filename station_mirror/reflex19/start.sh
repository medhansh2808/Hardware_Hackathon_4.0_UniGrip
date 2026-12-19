#!/bin/bash
set -eu
cd "$(dirname "$0")"
export LANG=C.UTF-8 LC_ALL=C.UTF-8
if [[ " $* " == *" --mock "* || " $* " == *" --sensor-demo "* ]];then make -C tests/firmware sim_device;fi
exec python3 station/studio.py "$@"
