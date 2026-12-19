# UniGrip Reflex · 19 December follow-up

Open the downloaded [standalone HTML](reflex.html) in a local browser. It has no USB or network control path. The first view replays telemetry from a real execution of the team's C controller in a host process. Contact holds closure, missing motion requests cause COMMS even as PING continues, release opens, and DISARM ends the run. The second view compares two simulated egg trials with the same request. The failure rule uses an illustrative aggregate load threshold chosen between observed peaks.

## Public checks

Run from the repository root with Python 3.9+, Make and a C compiler on Linux.

```bash
make -B -C tests/firmware test sim_device
python3 host/reflex_report.py
python3 host/test_replay.py
python3 host/record_trials.py
```

The last command writes ten simulated trials into a local evidence directory. Use a clean checkout. The archived [trial table](trials.csv) records 4 counts rest deviation, 399 span, 199 trip and 99 release. The trip is roughly half the accepted span. Repeated trials use the same synthetic signal. Nine deliberately altered reports were rejected. The core passed 114 checks and 2,987 JSON lines passed validation. The tracing environment required ASAN_OPTIONS=detect_leaks=0. Leak detection remains unverified.

## Studio source overlay for the team

The files here preserve the earlier mirror entry point in its original directory. This folder contains first-party changes for review. It omits private V2 geometry, Three.js resources, vision assets and unmodified Studio dependencies. A public checkout alone runs the C report and offline page. To use the interactive version, apply these files to a disposable copy of the matching Run19 Studio snapshot. Keep the existing notices. From the repository root with WORK set to that copy, use Bash.

```bash
test -f "${WORK:?Set WORK to the disposable Studio copy}/station/V2/hand.xml" || exit 1
src=station_mirror/reflex19
cp "$src"/{engine.py,studio.html,studio.js,studio.py,mirror.js,bottle-worker.js,reflex.py,reflex.js,reflex.css,reflex_template.html,reflex.html,egg_pair.py,test_reflex.py} "$WORK/station/"
cp "$src"/{start.sh,verify_browser.sh,test_sensor_pty.py,test_webcal_run19.py,test_browser_run19.py,test_offline_run19.py} "$WORK/"
cp host/{tri_cli.py,build_replay.py,record_trials.py,test_replay.py,reflex_report.py} "$WORK/host/"
cd "$WORK"
python3 station/test_reflex.py
bash start.sh --sensor-demo
```

Use a Python environment with the existing studio-requirements.txt dependencies. Open http://127.0.0.1:8765 in one foreground tab. Click Calibrate, then Slow close. Click Press pad during movement, then Release pad and Open. The host stops a simulated hand while the C simulator stays disarmed. Use Controller replay to see the separate firmware LIMIT trial. Plain `bash start.sh` runs MuJoCo with the 2× bottle example. Press Space to stop. Ctrl+C stops the server.

To regenerate the full dashboard in that disposable copy, run `python3 host/record_trials.py`, `python3 station/egg_pair.py`, then `python3 host/build_replay.py`. The script checks the embedded trace against the first recorded cycle. Browser checks use Playwright with Chromium and synthetic hand fixtures.

## Operating boundary

Only the explicit --sensor PORT mode opens a USB device in this release. It permits identity, disarm and calibration messages. It never arms, configures servo outputs or writes persistent calibration. The browser has a 230 ms control lease. Telemetry expires after 220 ms. A reconnect requires calibration again. No live USB test was performed in this run. The hardware link should remain disconnected during the laptop demonstration. Avoid all historical servo launchers.
