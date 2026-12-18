# TriSense host protocol (v1) — JSON Lines over the USB link

One JSON object per line, `\n` terminated, max **160 bytes** per host→device line.
Device→host lines always start with `{`; anything else on the port (boot/ESP_LOG text) must be ignored.
Strict parser: flat objects only; keys `[a-z0-9_]{1,7}`; string values ≤15 printable ASCII, no escapes;
integers only (≤10 digits). Unknown keys, duplicate keys, >8 keys, floats, nesting → rejected
(`{"t":"err","e":"PARSE|BAD_KEY|DUP_KEY|TOO_MANY_KEYS|OVERSIZE|UNKNOWN_CMD|NO_CMD|BAD_SEQ|SET_ARGS"}`,
rate-limited to 20/s). Oversized lines are discarded up to the next newline.

Host→device: `{"c":"<CMD>","seq":N,...}`. `seq` is a uint32; **required** for every command except
`HELLO STATUS PING STOP DISARM CFG_GET CFG_DUMP` (STOP/DISARM ignore an invalid seq value in otherwise parseable frames).
Acks: `{"t":"ack","c":"ARM","seq":N,"ok":1|0,"err":"…","st":"<state>"}`.

## Session / safety semantics
* **Boot = DISARMED, servo pins held LOW (no pulses), no calibration, no motion.** Calibration is never stored or auto-run.
* `HELLO` starts a host session: resets SET sequence tracking, drops activation (needs fresh `en` low→high). Send it after every (re)connect.
* **Heartbeat ≠ permission.** Only fresh accepted `SET` frames feed the 350 ms watchdog; only `SET` with `"en":1` can *activate* motion, and only after an `en:0` was seen since ARM/STOP/watchdog/fault/HELLO. After a watchdog trip the device **freezes** where it is (no queued moves, no auto-resume); stale `en:1` frames do nothing.
* `SET` (hot path, no ack): `{"c":"SET","seq":N,"g":0..1000,"w":0..1000,"en":0|1}`. `g` 0=open→1000=closed (normalized request, not force/position feedback). Out-of-order/duplicate `seq` is dropped (latest wins). Clamped to `g_max` and the wrist window.
* `ARM` `{"mode":"normal"|"bench"}`: normal needs a valid calibration and a healthy sensor; **bench has NO tactile protection** (for servo travel calibration with the linkage disengaged; telemetry `prot:0`). ARM assumes the gripper is physically **open** and wrist mid-window (no position feedback exists) and energises the servos to that pose.
* `STOP` freezes motion (stays armed, holding). `RELEASE` opens the grip at `g_open_rate` regardless of requests (also allowed in FAULT). `DISARM` stops PWM entirely (servos go limp — an object may drop) and clears FAULT. `FAULT_RESET` = DISARM for a faulted device; it never resumes motion.
* Faults (latched; closing and wrist motion prohibited, RELEASE/DISARM allowed): `SENSOR_STALE` (no good sample for `stale_ms`), `SENSOR_INVALID` (saturated/outside calibrated plausible range for `fault_n` samples, or stuck), `MAX_CLOSE_TIME` (continuous CLOSING > `max_close_ms`, also in bench). A single bad sample only blocks closing for that tick.

## States
`DISARMED CALIBRATING READY CLOSING TACTILE_LIMIT HOLD OPENING FAULT`.
READY = armed but not activated (frozen). TACTILE_LIMIT = limit latched: further closure refused, opening allowed.
The latch clears only after the grip has opened by `lim_margin` units **and** the compression stays ≤ release level for `lim_off_n` samples.

## Calibration (counts, never force/pF)
`CAL_START` → `CAL_REST {"n":200..500}` (fingers still, servos stationary; result line `{"t":"cal","ph":"rest",…}`)
→ ≥3× (`CAL_PRESS` … hold the fingertip on its mechanical stop ≥150 ms … `CAL_PRESS_END`) → `CAL_ACCEPT`.
Rejects: `NOISY_REST DEAD_SENSOR CAPTURE_SHORT NO_CONTACT TOO_FEW_CAPTURES DIRECTION_INCONSISTENT OVERLAPS_REST_NOISE CAPTURES_INCONSISTENT DRIFT_TOO_LARGE`.
Direction (count rising or falling) is learned. Result: baseline, `span` (median plateau), limit `thr` and release `rel`
(`thr = clamp(span·thr_pm/1000, 2·rest_dev, 0.8·weakest_plateau)`), plausible range `vlo..vhi`. `CAL_ABORT` leaves calibration.
`NOISE {"n":50..2000}` measures raw/filtered noise in the **current** state (disarmed, bench-armed stationary, bench-armed moving…).

## Config (`CFG {"k":"name","v":int}`, only while DISARMED; each change is range- and cross-validated)
`CFG_GET {"k":..}`, `CFG_DUMP`, `CFG_SAVE` (NVS; config only), `CFG_DEFAULT` (RAM; then `CFG_SAVE` to persist).
Servo endpoints `g_open_us g_close_us w_min_us w_max_us` (hard clamp 800..2200 µs; **endpoint order = direction**; defaults are a ±~5° window — widen one servo at a time),
`g_enable w_enable` (wrist PWM is **off** by default), `g_max g_close_rate g_open_rate w_rate w_lo w_hi`,
`thr_pm rel_pm lim_backoff lim_margin lim_on_n lim_off_n`, filter `med_n ema_a os`, timing `wd_ms stale_ms fault_n stuck_n max_close_ms`,
cal `cal_ratio_x10 cal_min_span cal_noise_pm`, `tel_hz`. Changing `med_n/ema_a/os` invalidates calibration.

## Device→host lines
`hello` (identity, fw, idf, pin map) · `tel` @`tel_hz` (default 20 Hz) · `ev` (`STATE`, `LIMIT`, `LIMIT_CLEARED`) · `ack` · `err` · `cal` · `noise` · `status` · `cfg` · `pong`.

`tel` keys: `us` device µs · `st` state · `raw` / `flt` raw & filtered counts · `base` · `d` flt−base (signed counts) ·
`ci` compression index ‰ of calibrated span (**not force**) · `thr` · `rq_g cm_g rq_w cm_w` requested/commanded (0..1000) ·
`arm act lim` · `flt_r` fault · `stop` last stop reason · `seq` last accepted SET · `age` ms since last SET · `prot` tactile protection active · `sok` sample ok · `cal` valid.
`ev LIMIT`: `lat_us` = sample timestamp → PWM register written (firmware path only; **not** mechanical stop time).

## UniGrip firmware 0.2.0

PING returns pong and cannot extend motion. The active watchdog uses time since the last accepted SET. A timeout requires fresh low then high enable. STOP freezes commands. RELEASE can continue opening without SET. Calibration abort is refused while armed. An above-threshold sample pauses closing while the configured confirmation count is reached. Full reopening permits unlatching even when contact occurred inside the opening margin.

The optional NC input is reported by hello.nc14. tel.endstop is 1 when that input is enabled and reads high. ENDSTOP prevents arming and latches a fault when armed, including bench. Normal mode with grip enabled faults NO_CONTACT after 150 ms at g_max without a tactile latch. This is a boundary check only. A smaller request can finish without detecting contact. A bad sample inhibits wrist movement in normal mode. When a latched contact falls to or below the release level, wrist updates pause until contact recovers or the latch clears. This does not establish slip or load. A fault freezes commanded position, except for explicit RELEASE or DISARM.
