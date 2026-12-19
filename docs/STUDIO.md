# UniGrip Studio | Team 35

Run from the repository root on Ubuntu with Python 3.10–3.12, a C compiler, make and Node 18 or later. CPU physics. WebGL provides the viewer. No GPU runtime, external API or hardware is needed. Python installation needs a package index or cached wheels.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r station/studio-requirements.txt
bash start.sh --mock
```

Open http://127.0.0.1:8765 in one local tab. Ctrl+C stops the server. The portable C device starts disarmed and uses artificial counts. Run `python station/check_bridge.py` separately to exercise calibration and motion automatically with a fresh C simulator. The web mock has no physical pad to press. A missing Three.js file on a public-only checkout does not prevent mock diagnostics.

## Simulation with the team assets

For the internal distribution run `bash start.sh` directly after setup. On a public checkout first restore the complete private V2 directory as `station/V2/` with hand.xml, the root section meshes, assets/cad.json and assets/mj/. Restore three.js, THREE_LICENSE and vision/ under station/ from the original Station package. The model, private CAD, video, Three.js, MediaPipe and hand weights remain outside this PR. Do not commit these or the handoff. See station/LOCAL_ASSETS.md for the original Station exclusions. The original Station entry point and source remain separate.

- Lift & release runs the 48 mm free cylinder. Watch the gap to the table and the three simulated normal loads. The slide is a virtual fixture. Reset before manual runs. Lower fully, close, raise and open in sequence.
- Tactile limit repeats the same request and latches a command ceiling at 0.20 mm pad travel. Open fully to clear. The reference line is a simulation setting. Compare evidence/base1.csv and limited.csv.
- Lift & rotate repeats the lift with an independent 0.35 rad wrist request and return. The wrist defaults off. A generic joint models yaw. The physical mount still needs an unloaded check.
- For the cylinder, Start camera loads the local hand model. Use an open palm high in the frame, record Open palm, then Fist at the same height. Reopen and click Follow. Move down about one quarter frame with the palm open, close, pause, raise, then reopen. No horizontal translation. Loss inhibits new motion, then requires manual reacquisition. Space freezes the request. Check the operator view before restarting. Camera input is confined to simulation.
- Engineering shows configuration, telemetry, faults and commands. Export CSV records recent browser samples, with a maximum of 15,000 rows. The benchmark records every fifth physics step and evaluates the hold every millisecond. Display samples are asynchronous.

## Firmware boundary

Launch one process with `bash start.sh --port /dev/ttyACM0` for supervised telemetry and calibration with servo power isolated. The original host Link transports protocol 1 JSONL at 115200. Studio checks the identity, GPIOs, configuration chunks, calibration, sensor and normal ARM acknowledgement. Firmware remains authoritative. No motion queue, automatic arming, automatic reconnection, bench-mode button or remote bind. Keep the port exclusive. A missing port fails closed. Restart explicitly after disconnect and check the physical pose before arming.

The monitor does not command motion. STOP and DISARM remain accessible on an identified device. STOP maintains the command, RELEASE opens and DISARM removes PWM. Support the load first. Space is a software stop only. Independent supply isolation remains necessary. The host stops streaming after a 190 ms hold gap and rejects telemetry older than 250 ms. The firmware watchdog defaults to 350 ms. PING cannot keep motion active.

Use --commissioned-grasp only after verifying the physical range, sensor response and protective stops under human supervision. Keep w_enable=0 throughout first commissioning. The additional --commissioned-wrist flag requires w_enable=1. Only use both after inspecting mounting, bearing, clearances, cable slack, unloaded endpoints and centre. ARM itself energizes enabled channels. Verify open grasp and centred wrist before ARM. The wrist checkbox permits a new target while Hold to run is pressed. Unchecking it does not cut power. Wrist-off commissioning requires disarming and restoring w_enable=0. Never use the motion path for an unverified build.

## Evidence and limitations

Run `bash verify.sh` from a clean working directory. It replaces local evidence logs. On Linux containers that block LeakSanitizer use `ASAN_OPTIONS=detect_leaks=0 bash verify.sh`. This still exercises address and undefined-behaviour sanitizers in the core suite. Without private V2 data the physics cases skip. Test peak values below are simulated normal loads at the virtual tactile finger before release.

| Case | Minimum rise over 5 s | Peak | Outcome |
| --- | ---: | ---: | --- |
| 48 mm, 50 g, three identical initializations | 114.99 mm | 1.99 N | All three held and released |
| 48 mm with travel cutoff | 115.29 mm | 1.86 N | Held and released |
| 48 mm with wrist sweep | 114.99 mm | 1.99 N | Held, object yaw reached 19.93° |
| 38 mm control | 0 mm | No sustained grasp | Failed to lift |

The simulator drives three linked four-bars over a 12° crank command using an ideal 10:1 transmission. Passive sections use three assumed 0.57 N·m/rad hinges per tip. Contact uses convex envelopes and assumed friction 0.55. The loaded pad uses an estimated 5644 N/m spring with 0.10 mm preload and a soft 0.40 mm stop. A single physical electrode pair gives counts. It can miss asymmetric contact. No per-finger sensing, physical load calibration, measured backlash or tooth-level collision model is claimed.

The host verified 114 checks and 2,987 valid JSONL messages. Fifteen adapter and physics tests ran with private assets. The separate adapter sequence reached contact at 309 for request 800 in one artificial cycle. The operating system affects this number. Synthetic landmarks exercised mapping. A headless browser exercised a fake camera stream, manual lift, reset, sweep, limit, CSV and stop. Physical demonstration, real camera latency and target compilation remain open.

## Cap experiment and contact display

From simulation choose **Bottle cap**, then **Auto · unscrew** for real-time playback or **2× demo** for a faster presentation. Try tight cap changes the scenario. Start the sequence again. Cylinder returns to the ordinary scene. Reset restarts the scene and Stop pauses the cap run. The cap script uses simulated pad limiting and bounded wrist motion only. Manual and webcam controls are available in the cylinder scene.

A fixed bottle holds a 48 mm, 25 g cylindrical cap via a passive hinge and slide with 3 mm lead. A numerical constraint couples the cap to the thread guide until both pass 360°. The guide does not drive the turn. The cap is never constrained to a finger. MuJoCo integrates contact, slip, resistance and the subsequent unsupported lift. The script reads simulated angle to track thread rise and detect disengagement. This ground truth is unavailable on hardware. The cylinder is a simplified contact envelope. No modeled seal, tamper ring, helical tooth collisions or measured breakaway torque.

The 6 mN·m case disengaged at 28.448 s on stroke nine and held the cap more than 101 mm above its initial position for the last two seconds of a 32 s run. The 40 mN·m case reached about 295° and remained engaged. These are chosen resistance values and a nine-stroke time limit. The result does not establish an absolute torque threshold. Run python station/test_cap.py with the private assets for CSV traces. The physical prototype has no vertical stage.

The map unwraps contact points around the cylinder from −180° to +180° relative to its rotating local frame. The top of the strip is the top of the object. Colour reflects individual normal forces and the labels sum contact normals for each tip. Halos improve visibility and have no physical area or pressure meaning. The serial panel shows one normalized count signal, never spatial estimates or newtons.

Browser rendering now interpolates positions and rotations on display frames with about 48 ms of visual buffering. The physics controller still runs at 1 ms steps. The webcam uses one image at a time in a local worker with a synchronous fallback. Check the displayed frame rate on the demo laptop. No 60 fps guarantee.

## Mirror • camera and bottle

Launch **Bottle cap** in simulation. For a reliable demonstration, first run **Synthetic hand demo**. The cyan skeleton is generated from 21 test points. It passes through the same mapping and simulated manual controls as the camera. The release and lift depend on simulated motion. **Auto · unscrew** is a separate timed benchmark.

1. Set a stationary upright bottle on a contrasting, evenly lit surface. Keep its lower half visible. Aim the webcam slightly downward and leave space above the cap for your open palm. Only the manipulating hand should enter the frame.
2. Choose **Start camera** and grant access. A local detector proposes a bottle box. Confirm the estimated cap or tap its centre in the video and choose **Confirm cap**. The virtual bottle stays centred. The camera cannot measure thread geometry or verify a seal.
3. Hold your open hand high and click **Open palm**. Lower it to the actual cap, close around it and click **Fist**. Reopen high with your wrist neutral and click **Follow**. The two samples set height and closure. Keep the index and little-finger knuckles visible.
4. With your hand open, rotate to the starting side, then lower. **Assist** aligns the final 14 mm of virtual descent to the thread. Close and pause until three contacts appear. Slowly turn through about 55° over two seconds. The progress ring should advance. If the direction is wrong, stop, reset, toggle **Reverse twist direction** and follow again.
5. Open fully at cap height. Wait for the pad load to fall. Return the wrist with fingers open and repeat. When the ring shows a tick, stay closed and raise your hand. The attached cap may require more turns than your own bottle. Virtual travel and thread resistance are independent of the real bottle.
6. **Space** freezes the simulation. After loss, tracking requires explicit Follow. Reset before retrying a fragile grasp. A persistent change in the lower bottle image patch clears calibration. Clear and reselect if the bottle moves. Use **Manual controls** or the synthetic example if occlusion is frequent. The original cylinder mode uses different calibration at a single height.

The camera measures projected palm angle from landmarks 5 and 17. Turning about a line nearly parallel to the image plane may be hard to see. Adjust camera angle. One confirmed bottle, one visible hand and a stationary camera are assumed. The coloured contacts and force display come from MuJoCo. The animated PCB section magnifies modeled travel. A smaller gap should increase ideal capacitance. Physical GPIO13 reports a single count channel. It requires calibration and cannot localise pressure.

### Reproduce

With the local assets in place, run **node station/test_twist.mjs**, **python station/test_mirror.py** and **bash verify.sh**. Use a disposable copy because evidence is overwritten. With a local server in another terminal, Playwright and Chromium installed, run **CHROME=/usr/bin/chromium python mirror_smoke.py** or **CHROME=/usr/bin/chromium python record_mirror.py**. The latter uses ffmpeg and synthetic input. Browser tests use a fake camera. The smoke test injects landmarks and bypasses patch matching for deterministic calibration. No live operator score is available.

### Model and publication boundaries

The internal vision/bottle.tflite file is Google MediaPipe EfficientDet Lite0 int8 v1 from https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/int8/1/efficientdet_lite0.tflite (SHA256 0720bf247bd76e6594ea28fa9c6f7c5242be774818997dbbeffc4da460c723bb). Restore it under station/vision in local checkouts. The model and private assets stay outside Git. Detection uses COCO bottle proposals above a 0.36 score, filtered for portrait orientation. A top-centre estimate and manual click provide a reference. A simple lower-body image check can miss displacement against similar colours or pause on lighting changes. The cap marker does not drive simulated rotation.

The cap runs at 1 ms steps. Loaded tangential contact speeds above 0.45 mm/s accumulate toward a 100 ms sliding warning with decay. This heuristic uses elliptic solver contact rows during high grip requests. It does not measure real slip or increase grip. No physical motion is enabled by this demo.
