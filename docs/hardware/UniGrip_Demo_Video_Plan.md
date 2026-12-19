# UniGrip — demo video plan (target 2:30, hard limit 3:00)

Rules:
- **Use real footage only for hardware claims.** Every CAD or simulation shot carries an on-screen label: "CAD render" or "Simulation (host)".
- **If a shot fails on hardware, show the real partial result.** Never show a staged success.
- **Phone on a tripod, landscape, 1080p.** Use a second phone for the terminal, or a screen recording (`Ctrl+Shift+Alt+R` in GNOME, or OBS).
- **Shoot the hardware first** (shots 6–9), as soon as each commissioning gate passes. Edit last.

| # | Time | Shot | Source | On-screen caption | Voice-over (short) |
|---|---|---|---|---|---|
| 1 | 0:00–0:10 | Title card, then the gripper on the fixture | Real photo + title | **UniGrip — Human Intent. Robotic Reflexes.** Team 35 Schottky · PCB Cupid Hardware Hackathon 4.0 | "UniGrip is a three-finger gripper that stops itself the moment it touches something." |
| 2 | 0:10–0:25 | Hands gripping a fragile object; cost text | Real B-roll | "Adaptive grippers with touch sensing cost far more than hobby budgets" | "Low-cost grippers close blind. They either crush or drop." |
| 3 | 0:25–0:45 | UG6 finger and full hand turntable, then the wrist (Mountfinal2) | **CAD render** | "CAD render: UG6 compliant fingers, worm-driven linkage, independent wrist" | "One MG995 drives all three fingers through a worm and four-bar. Two passive fingers bend to conform. A second servo turns the wrist." |
| 4 | 0:45–1:05 | Close-up: controller board, the two fingertip boards, plates and springs | **Real** (macro) | "Single-layer PCB: bottom copper only, no vias" · "Copper plates: 0.8 mm rest gap" | "The fingertip is a capacitor. A press closes the gap between a grounded plate and a sense plate, read natively by the ESP32-S3." |
| 5 | 1:05–1:25 | Laptop webcam overlay of a hand, then a gripper command | **Real** (if station works) | "Webcam = intent. ESP32 = reflex." | "The laptop reads your hand. But the stop decision never leaves the ESP32." |
| 6 | 1:25–1:40 | Terminal plus pad press: calibration, counts rising, LIMIT latch | **Real** (screen + hand) | "Calibration: baseline / span / threshold = [MEASURED]" | "Three presses calibrate it. Cross the threshold and closing latches off." |
| 7 | 1:40–1:55 | Grasp of the soft dummy, then the Ø44 round object: approach, stop, hold, release | **Real** | "Tactile stop on contact · trial n/N" | "It closes, feels contact, stops and holds. Release reopens." |
| 8 | 1:55–2:10 | Wrist rotation with the object held, **only if GATE 7 passed** | **Real** | "Independent wrist rotation" | If not verified, replace with: "Wrist printed; commissioning in progress", plus a 3 s render clip labelled **CAD render** |
| 9 | 2:10–2:22 | Results card: real numbers, then simulation numbers, on separate lines | Graphic | "Hardware: [n/N grasps, rails 5.0x V]" · "Host simulation: 114/114 checks, 2987 JSONL valid" | "Here is what we measured, and separately, what we verified in simulation." |
| 10 | 2:22–2:30 | Team, plus repo link and QR | Graphic | github.com/medhansh2808/UniGrip · Dhruva, Kartik, Medhansh, Shreyas | "UniGrip. Human intent, robotic reflexes." |

## Must-capture list during commissioning (tick as shot)

**Board and power**
- [ ] Board top and bottom, sharp focus
- [ ] Meter on rail A and rail B at 5.0x V

**Firmware**
- [ ] Terminal showing HELLO with FW 0.2.0 and DISARMED
- [ ] Calibration output

**Fingertip**
- [ ] Fingertip gap: calipers or feeler gauge in frame
- [ ] Pad press with live counts on screen (split screen or both in frame)

**Grasps**
- [ ] 5 soft-dummy grasps, one continuous take
- [ ] Round object
- [ ] Cube, face toward the sensor
- [ ] One failure, if any happens. Keep it for honesty in Q&A, not necessarily in the video.

**Wrist**
- [ ] Wrist rotation, if verified

## Fallback cut, if the hardware is not ready by about 12:00

Use real footage of whatever passed:
- powered board and meter;
- HELLO;
- pad press with LIMIT latch while the servo is unpowered.

Add labelled CAD and simulation shots. The narration then says:

> "Live tactile stop verified on the bench. Full grasp shown at the demo table."

## Export and backup

- **Format:** MP4, H.264, 1080p. Keep it under 100 MB if the portal limits size.
- **Upload:** upload as unlisted and put the link in the README.
- **Backups:** keep copies on the laptop, on a USB stick and on a phone.
