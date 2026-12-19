# UniGrip — Physical hardware commissioning (P0)

Team 35 · FW 0.2.0 · Controller V1.5 + ring fix · UG6 distal set · 19 Dec 2026

How to use this guide:
- Do the stages in order. Every stage ends with a **GATE**. If the gate fails, **stop**, write down the failure, and fix it before you go on.
- Fill in `evidence/hardware/commissioning_log.csv` (template in §9) as you go. Take a photo of every meter reading.
- Anything not measured is recorded as `UNVERIFIED`. Never type in a number you did not read.
- Priority is **a working grasp**. The wrist comes after that, and the webcam last.

Before starting:
- Keep the power cutoff in reach at all times: unplug the jack, or use the adapter's mains switch.
- Measure resistance or continuity **only with the power off**.

---

## 0. Kit on the bench

- Multimeter.
- Calipers, or a feeler gauge if you have one.
- Kitchen scale (g).
- 24 V adapter. Write down its rating label: V and A.
- USB-C data cable.
- Soft dummy object: foam or a sponge ball.
- Ø~44 mm round object.
- ~36 mm cube.
- Servo horns **detached** for the first motor tests.

---

## 1. Power OFF — inspection and meter checks

1. **Inspect the board.** Look at every joint with a loupe or a phone camera on macro. Check for bridges on J1/J2 (Glyph), J7, the U1/U2 headers, R5, J8/J9/J12.
2. **Check capacitor polarity.** On C1, C2 and C3 the stripe (−) must be opposite the silkscreen "+".
3. **Check the buck module orientation.** IN must be toward the jack and OUT toward the servo headers. "+ IN −" must match the silk.
4. **Read the buck module markings.** Read the marking on the actual modules. If they are **not** MP1584 (4.5–28 V input), stop: 24 V may be unsafe for them.
   - The PCB Cupid GM015 is rated 9–18 V. It **must not** go on 24 V.
5. **Remove the Glyph S3. Unplug both servos.**
6. **Meter checks.** Glyph out, nothing plugged in. Use continuity mode; let readings settle, because the capacitors charge from the meter.

   | Check | Probe points | Pass |
   |---|---|---|
   | 24 V to GND | J7 centre pin and J7 sleeve | No short. Reading climbs to more than 1 kΩ |
   | Servo rail A to GND | J8 pin 5V and J8 pin GND | No short |
   | Servo rail B to GND | J9 pin 5V and J9 pin GND | No short |
   | A rail vs B rail | J8 pin 5V and J9 pin 5V | **Open**. The rails are separate by design |
   | 24 V vs each 5 V rail | J7 centre and J8 5V; J7 centre and J9 5V | Open |
   | Shared ground | J7 sleeve, J8 GND, J9 GND, J12.2 | Beep, about 0 Ω |
   | R5 | Measure across R5 | 470 Ω ±5 % |
   | Sense to GND | J12.1 and J12.2 | Open |

7. **Fingertip plate isolation.** On the assembled fingertip, measure fixed-board SENSE (E1) to GND (J3) and to the moving plate E2.
   - Pass: open, at rest **and** with the pad pressed fully to its hard stop.
   - If it is short when pressed, the hard stops are not working. Fix them before going further.

**GATE 1:** every row passes. Photograph the board, both sides.

---

## 2. Bucks only — 24 V in, no Glyph, no servos

1. **Plug in 24 V and measure.** Glyph out and servos unplugged. Measure:
   - DC volts between the J7 centre and sleeve. Expect the adapter's rated voltage, about 24 V.
   - J8 5V to GND (rail A, U1).
   - J9 5V to GND (rail B, U2).
2. **Adjust the bucks.** If a rail is not about 5 V, **unplug**, wait 10 s, then plug in again. Turn that module's pot in small steps, re-measuring after each step, until the rail reads 5.00 V.
   - If the voltage does not move, or rises past 5.5 V, unplug and inspect.
3. **Run for 2 minutes idle.** Touch-test U1, U2 and C1–C3: nothing should be warm. Re-measure both rails.
4. **Unplug 24 V.**

**GATE 2:** both rails read 4.95–5.10 V idle and nothing is heating. Record V_in, V_A and V_B.
- Never connect 24 V to any logic or servo header.

---

## 3. USB only — flash and probe (no 24 V, servos unplugged)

Fit the Glyph S3 (check the orientation against the silk) and connect USB-C to the laptop. Do **not** connect 24 V yet.

1. **Find the port.**

   ```bash
   lsusb | grep -i 303a            # Espressif USB Serial/JTAG should appear
   ls -l /dev/ttyACM*              # usually /dev/ttyACM0
   groups | grep -q dialout || { sudo usermod -aG dialout "$USER"; echo "log out and back in, then re-run"; }
   export PORT=/dev/ttyACM0
   ```

2. **Flash. Use one image path only, and do not mix them.**
   - **Path A, build from the tested repo source (preferred):**

     ```bash
     cd ~/UniGrip/firmware
     . ~/esp/esp-idf/export.sh          # use the ESP-IDF 6.1.1 install path on this laptop
     idf.py --version                    # must report v6.1.1
     idf.py build                        # do NOT run set-target if sdkconfig already exists
     idf.py -p "$PORT" flash
     ```

   - **Path B, prebuilt image:**
     - First read `prebuilt/README*` and write down which folder (`build/` or `build_nc/`) is the **switch-free default profile**.
     - Then flash it:

     ```bash
     cd ~/UniGrip_Submission_Stage/firmware/UniGrip_FW_0.2.0/prebuilt/build   # or build_nc, per README
     python3 -m esptool --chip esp32s3 -p "$PORT" -b 460800 \
       --before default_reset --after hard_reset write_flash "@flash_args"
     ```

   - If flashing fails to connect, hold BOOT, tap RESET, release BOOT, then retry.
3. **Probe.** Check the argument names with `--help`; don't guess them.

   ```bash
   cd ~/UniGrip
   python3 host/probe.py --help
   python3 host/tri_cli.py --help
   mkdir -p evidence/hardware
   python3 host/probe.py <port-option-from-help> "$PORT" \
     --csv evidence/hardware/probe_usb_$(date +%H%M).csv 2>&1 | tee evidence/hardware/probe_usb_$(date +%H%M).log
   ```

4. **Check the reply.** Confirm that:
   - the HELLO reply reports FW 0.2.0;
   - the state is **DISARMED**;
   - the pin map shows grasp on GPIO9, wrist on GPIO10 with the wrist disabled (`w_enable=0`), and touch on GPIO13;
   - the saved NVS settings are the defaults. Write them down.
5. **Record noise.** With the fingertip connected but untouched, record a NOISE or telemetry sample for 30 s. Record the raw mean and standard deviation.

**GATE 3:**
- HELLO is received, the state is DISARMED and the pins are correct. **No HELLO means stop.**
- Do not continue to any motor work until this passes.

---

## 4. One servo, horn detached (grasp first, wrist stays unplugged)

1. **Connect the grasp servo.** USB off, 24 V off. Plug the grasp MG995 into **J8** (GND, 5V, PWM; check the brown/black wire goes to GND). Leave **J9 empty**.
2. **Power up in this order:** USB first, then 24 V. Re-measure rail A with the servo connected and idle. Pass: at least 4.85 V.
3. **Move the servo.** Using `tri_cli.py`, and only the command names in `docs/firmware/protocol.md`, send small, conservative position commands. Check:
   - **Direction:** the command that means "close" turns the output the way that closes the fingers. Mark it on the horn spline with a pen.
   - **STOP** holds position.
   - **RELEASE** opens.
   - **DISARM** stops the pulses; the servo goes limp.
   - **Watchdog:** stop sending, or close the CLI. The firmware must fault to a safe state within its configured timeout.
4. **Check the rail under motion.** Measure rail A while the servo moves. Pass: at least 4.75 V, with no ESP reset (no new HELLO or boot banner).

Rules for this stage:
- **Bench mode bypasses tactile protection.** Use it only with the horn detached.
- Do not widen the travel limits after the horn is on the mechanism.

**GATE 4:**
- Direction is known.
- STOP, RELEASE, DISARM and the watchdog all behave as documented.
- No brown-out.

---

## 5. Fingertip — gap, preload, calibration (servo power OFF)

1. **Pick the pad.** Start with pad A. Pads A, B and C differ by one layer (0.2 mm) of seat depth: B adds 0.20 mm and C adds 0.40 mm to **both** the rest and stop gaps relative to A.
   - Targets: rest gap **0.70–0.90 mm**, stop gap **0.30–0.50 mm** (aim near 0.40, travel near 0.40).
   - Use the **shallowest** pad that meets both. Never stack pads. C is a recovery option only. If A is already too open, B and C make it worse (a thin measured insulating shim behind the moving PCB closes both gaps).
   - If A's stop gap is too small (e.g. 0.21 mm), B gives about 0.41. If A would touch, test C first and work back down.
2. **Measure the gaps.** Use calibrated non-conductive strips or measured paper stacks. Measure the rest gap, then press the pad to its hard stops at the centre and at each of the four corners.
   - **A 0.30 mm gauge must pass freely everywhere under load,** including near the electrode edges. If you can't measure it, record UNVERIFIED and rely on the isolation test in §1.7.
3. **Check spring preload.** Zero a kitchen scale and press the pad onto it slowly. Note the reading at the moment the pad starts to move.
   - Pass: **≤ 100 g** (about 1 N).
   - More than that means detection comes late. Re-seat the springs or pick another pad.
4. **Check spring return.** Pass: 10 presses, and the pad returns fully every time without sticking.
5. **Compare touch noise in three conditions,** recording the standard deviation of each:
   - (a) 24 V off;
   - (b) 24 V on, servo idle;
   - (c) servo moving, horn detached.

   If (b) or (c) is much more than 3× (a), re-route the sense wire away from the servo and PWM leads.
6. **Calibrate.** Disarmed, 24 V off. Run the calibration flow in `docs/firmware/protocol.md`, giving **three firm, centred presses**. Record the following, then repeat the calibration once to check repeatability:
   - baseline
   - span
   - threshold
   - release
7. **Test the limit with servo power disconnected.** Arm, command a close and press the pad by hand. Pass: telemetry shows LIMIT latch; RELEASE clears it with hysteresis.

**GATE 5:** recorded values for:
- pad ID;
- rest gap and stop gap, centre and four corners (or UNVERIFIED);
- preload ≤ 100 g;
- baseline, span and threshold for both calibrations;
- LIMIT latch and release confirmed.

The counts are not force. No force claim is made.

---

## 6. Grasp on the mechanism

1. **Fit the horn.** At the position marked open, fit the horn to the worm-drive mechanism. Hand-cycle it first with the power off and check for binding.
2. **Set conservative limits.** Low `g_max` and low speed. Follow the UG5/UG6 analysis: close slowly, about **≤ 20 servo-degrees per second**, and stop at a small pad travel.
3. **Run the trial sequence in order, never starting with an egg or anything fragile:**
   - **Soft dummy:** 5 trials of approach, LIMIT stop, hold for 5 s, RELEASE.
   - **Ø44 round object, free to centre:** 5 trials.
   - **36 mm cube, face toward the sensor:** 5 trials.
   - **Egg:** only if all of the above pass, and only with the team's agreement. Over a soft surface.
4. **Log every trial,** pass or fail. A failure is evidence too. Failure modes to look out for:
   - no LIMIT before passive contact;
   - stall;
   - slip;
   - ejection;
   - single-finger contact.
5. **Film each object with the terminal visible** (see the demo plan).

**GATE 6:** the soft dummy passes 5 of 5 with LIMIT stop and release. If the round object or cube fails, demo only what passes.

---

## 7. Wrist (only after GATE 6)

1. **Bench check.** Check that the Mountfinal2 print is in mm, by measuring a known dimension.
   - Check fit, horn retention and bearing/support surfaces.
   - Check cable slack through the full rotation, by hand, with the power off.
2. **Commission the wrist servo** on J9 with the horn detached, using the same tests as §4. Then set `w_enable=1` per the protocol docs.
3. **First mounted moves.** Fit the horn. Make small rotations only (±10–15°) over a soft catch surface, first with no object, then with the soft dummy.
4. **Check under load.** Measure rail B while the wrist moves. Pass: at least 4.75 V, with no reset.

**GATE 7:**
- If any check fails, set `w_enable=0`, unplug J9 and demo with a fixed wrist.
- Say so honestly: "wrist designed and printed, commissioning incomplete".

---

## 8. Webcam / station (last, optional)

1. **Start the station.** Read `station/UniGrip_Station/README` and `start.sh` first, then run it as documented (`./start.sh`).
   - Do **not** overwrite the repo firmware.
2. **Close the loop.** Check that a hand gesture produces the intended command and that the ESP32 tactile stop still triggers locally.
3. **Record the footage.** State on camera that the stop logic is on the ESP32, not the laptop.

---

## 9. Evidence log template

Copy this into `evidence/hardware/commissioning_log.csv`:

```csv
time_ist,operator,stage,board_rev,v_in,v_rail_A_idle,v_rail_A_load,v_rail_B_idle,v_rail_B_load,port,fw,pad_id,gap_rest_mm,gap_loaded_mm,preload_g,baseline,span,threshold,noise_std_off,noise_std_on,noise_std_moving,object,trial,result,limit_ok,release_ok,wrist_deg,notes,photo_or_log_file
```

Write `UNVERIFIED` in any cell you did not measure.

---

## 10. Stop conditions (any stage)

- Smell or heat from anything.
- A rail outside 4.75–5.25 V.
- An ESP reset during motion.
- The servo buzzing at a hard stop.
- The pad not returning.
- Sense shorted to ground.
- The mechanism binding.

When any of these happens:
1. Cut power at the jack.
2. Log the failure.
3. Fix it before continuing.
