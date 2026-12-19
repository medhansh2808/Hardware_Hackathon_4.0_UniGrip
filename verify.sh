#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p evidence
run(){
 name="$1";shift
 echo "$*" >>evidence/commands.txt
 rc=0
 "$@" >"evidence/$name.log" 2>&1 || rc=$?
 echo "$rc" >"evidence/$name.exit"
 echo "$name exit $rc"
 if [ "$rc" != 0 ];then tail -20 "evidence/$name.log";exit "$rc";fi
}
: >evidence/commands.txt
run core make -B -C tests/firmware test sim_device
run cycle python3 host/check_sim.py
run probe python3 host/probe.py --sim tests/firmware/sim_device --csv evidence/firmware.csv
run safety python3 station/test_studio.py
run bridge python3 station/check_bridge.py
run mapping node station/test_mapping.cjs
if test -f station/V2/hand.xml;then
 run geometry python3 station/check_geometry.py
 run cap python3 station/test_cap.py
 run mirror python3 station/test_mirror.py
 run gesture python3 station/test_gesture.py
 run v2 python3 station/V2/run.py --test
 run trials python3 station/engine.py
else echo 'SKIP physics. Restore team V2 assets to run full verification.';fi
