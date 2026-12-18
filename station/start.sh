#!/bin/bash
set -eu
cd "$(dirname "$0")"
make -C tests/firmware sim_device
exec python3 -u station.py
