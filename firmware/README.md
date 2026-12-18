# UniGrip 0.2.0  /  Team 35

ESP32-S3, ESP-IDF 6.1.1, native USB Serial/JTAG. The internal protocol name remains trisense. Start with the servo supply disconnected. No servos, fingertip or switch are needed for the simulator. No actual device was flashed in the build environment.

## 1   Run now on Linux (CPU)

From the UniGrip repository root, with Python 3, make and a C compiler available, run

```bash
make -C tests/firmware test sim_device
python3 host/check_sim.py
python3 host/probe.py --sim tests/firmware/sim_device --csv simulation.csv
```

This uses the same C controller with artificial counts. The automated script cannot select a physical port. It tests three calibration presses, normal arming, closing, contact, lost motion commands while PING continues, release and disarm. The simulated raw step starts at grip command 300. These are controller units, never measured position. For manual simulated operation run `python3 host/tri_cli.py --sim tests/firmware/sim_device`. Run cal, arm normal, set 800 500 2, tel, release, disarm, quit as separate lines in that simulator only.

## 2   Flash the Glyph with servo power disconnected

Use one method. Flashing replaces the existing application, bootloader and partition table. Back up anything needed first. These binaries assume an ordinary development board with standard flash settings, no secure boot or flash encryption. Never erase the whole chip to troubleshoot the link. Identify the correct port, close any other monitor and replace /dev/ttyACM0 below if required.

### Firmware distribution

This repository distributes the editable firmware source.
Prebuilt binaries are not included in this revision.
Build from source using ESP-IDF 6.1.1.

### Build and flash from source

In a shell with ESP-IDF v6.1.1 activated, from the UniGrip repository root run

```bash
export PORT=/dev/ttyACM0
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p "$PORT" flash
cd ..
python host/probe.py --port "$PORT" --csv quiet.csv
```

Optional switch or a verified UART0 bridge can be selected in idf.py menuconfig under TriSense before building. Check the console settings too if changing transport. Both prebuilt configurations use USB GPIO19/20. The source defaults use the switch-free profile. sdkconfig.endstop is an optional additional defaults file for fresh builds. The prebuilt images use DIO 80 MHz and a 2 MB flash layout. Check your board before flashing. If the port disappears, enumerate it again. No HELLO means stop and check transport and board before connecting the actuators.

## 3   Hardware plan

The USB probe only requests HELLO and NOISE. It checks firmware, pin numbers, idle state and telemetry. An unconnected touch channel can still return plausible counts. The probe cannot verify a mounted electrode. Use docs/firmware/bringup.md to record observations.

| Stage | Action | Advance when |
|---|---|---|
| USB only | Run probe, then CLI commands status, dump, tel, noise 300 | DISARMED, no fault, raw samples available. Inspect any saved NVS endpoints and enables before ARM. cfg_ok=0 is expected on fresh defaults. |
| Power | Check independent J8 and J9 rails, polarity and shared ground with a meter, then observe under load. Keep a physical cutoff accessible. | No resets, voltage collapse or heating. USB powers the Glyph. Keep 24 V off logic and servo headers. |
| Bench without sensor | Mechanically decouple the horns. Work on one unloaded servo at a time. Verify open and neutral physically. | Small movements follow the expected direction. Check stop, release, loss of stream, reconnect and switch operation before linking. |
| Sensor installed | Check gap at all corners, return and wiring. Run cal disarmed and repeat at the intended contact height. | Rest and press separate reliably with the final cable. No false limits from either servo. |
| First grasp | Use a soft dummy free to centre. Configure a conservative g_max for that object, start partly open with short commands. | Three paper strips held without reaching the pad stop, repeatable release and no creep. |
| Wrist | Rotate only in small steps over a catch surface after grasp is stable. | Verify contact persists and the cable never pulls on the pad. |

### Bench commands

Run one line at a time and inspect the response. Only with horns detached and the switch clear. The defaults use 1500 to 1560 microseconds for grip and 1470 to 1530 for wrist. Previously saved settings can override those defaults. The following resets RAM settings and leaves the wrist disabled.

```text
disarm
cfg_default
dump
arm bench
noise 300
set 100 500 0.5
stop
release
tel
disarm
```

A tiny command may be below the servo deadband. Do not widen the range with a loaded mechanism. For wrist-only testing configure cfg g_enable 0 and cfg w_enable 1 while disarmed. Measure each axis individually. Restore the intended enables before saving. Use save only after verifying the settings. ARM immediately energises enabled axes at open grip and wrist midpoint. Bench mode bypasses tactile protection. The interactive set command runs for its stated duration, then deactivates. Ctrl+C requests STOP. STOP holds the command and can leave motors powered. RELEASE explicitly opens. DISARM cuts pulses and may drop the object. Do not depend on serial control as the power cutoff.

### With the final fingertip

J8.3 is grasp GPIO9, J9.3 wrist GPIO10. Fixed sense plate connects through J12.1 and R5 to GPIO13. J12.2 grounds the moving plate. The optional CAP1203 slider is independent and unused. Verify isolated plates and minimum 0.30 mm loaded clearance, including corner presses. Compare noise with servo supply off, powered disarmed, stationary PWM and moving PWM. For motion noise start a NOISE capture from a host script streaming SET concurrently or record telemetry during motion. The interactive noise command waits for completion.

Use cal with no object, press to the verified stop three times as prompted and inspect status. Use abort to cancel. Recalibrate at each boot and after any pad, cable, preload or filter change. Test limit triggering with servo power disconnected first. Normal mode requires a valid calibration and fresh samples. A 50% span threshold is an initial count ratio. It does not establish 0.20 mm travel or a force value. Adjust only from measured press and noise data.

Set g_close_rate from measured angular sweep. For example, a measured 120° span and a provisional 10°/s ceiling imply at most 83 normalized units/s. An 8 s continuous close timeout then stops before full stroke. Use short approach windows and measure overrun. Never widen the timeout simply to force contact. Hold the commanded position when a tactile limit occurs. There is no automatic tightening. If a passive finger alone touches, the single electrode may miss it. A travel cap, timeout or switch cannot guarantee crush protection. Reposition the object if needed. No calibrated force control, servo feedback, slip detection, webcam control or fragile-object guarantee is included.

## Build evidence

See evidence/firmware/ for logs, checksums and simulated traces. Both images were cross-compiled and verified with esptool. ESP-IDF reports private Wi-Fi component include warnings during configuration. Neither profile uses Wi-Fi. Host ASan and UBSan were enabled. LeakSanitizer alone was disabled because the traced runner cannot support it. Hardware timing, actual USB routing, noise and actuation are pending.

## Source map

- firmware/main handles touch scans, 50 Hz PWM, serial, NVS and the 100 Hz tick.
- firmware/components/tricore owns the state machine, calibration, filtering and JSON Lines protocol.
- host contains the bench CLI, non-arming probe and simulated cycle.
- tests/firmware contains the portable C regression suite and simulated plant.
- docs/firmware/protocol.md specifies commands and telemetry.
