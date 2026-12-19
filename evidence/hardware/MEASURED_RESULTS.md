# Real hardware results — 19 Dec 2026 (bench: loose fingertip boards, USB only, no servo)

| Time | Result |
|---|---|
| 11:11 | HELLO from physical ESP32-S3: FW 0.2.0, proto 1, IDF v6.1.1, DISARMED, GPIO13 touch / 9 grasp / 10 wrist |
| 11:11 | Baseline, board alone: mean 16,623 counts, raw std 5.28, filtered std 2.96 (n = 300) |
| 11:38 | Fingertip wired to J12: rest ~29,600–30,000; squeeze 32,000–47,000, returns on release (hw_squeeze_response_1138.png) |
| 11:55 | Calibration accepted on hardware, cal 1 (hw_calibration_accepted_1155.png) |
| 11:57 | Arm READY, mirror HOLD; firmware LIMIT event comp 7,617 vs thr 6,749 (lat_us 53, internal); no-press run -> NO_CONTACT fault as designed (hw_arm_mirror_LIMIT_event_1157.png) |
| 12:14–12:19 | Live force estimate panel (model estimate from gap and assumed spring rate, not measured force) |

Not yet measured: 5 V rails, servo motion, mounted gap/preload, object grasps, wrist.
Host-simulation results (114/114 checks, 2987 JSONL valid) are separate and are not hardware evidence.
Raw screen recordings are on the team laptop (Screencasts 11:38, 11:57, 12:05, 12:18).
