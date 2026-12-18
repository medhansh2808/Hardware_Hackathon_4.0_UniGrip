/* TriSense - central pin map, limits and tunable configuration.
 * Portable C (no ESP-IDF dependency) so it is unit-tested on the host. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define TRI_FW_VERSION      "0.2.0"
#define TRI_PROTO_VERSION   1

/* ---- Frozen hardware map (Hardware V3 / controller V1.5) ---------------- */
#define TRI_PIN_GRASP_PWM   9    /* MG995 grasp servo, J8  */
#define TRI_PIN_WRIST_PWM   10   /* MG995 wrist servo, J9  */
#define TRI_PIN_TOUCH       13   /* TOUCH13 via 470R R5, J12.1 SENSE            */
#define TRI_TOUCH_CHAN      13   /* ESP32-S3: GPIOn == touch channel n (n=1..14) */
/* GPIO21 LED intentionally unused: polarity unverified. GPIO19/20 = USB. */

#define TRI_PULSE_ABS_MIN_US 800   /* hard clamp, never exceeded by any cfg */
#define TRI_PULSE_ABS_MAX_US 2200

#define TRI_LINE_MAX         160   /* max protocol line (without newline)   */

/* All tunables live here. Values are integers; units are in the key name.
 * Pulse endpoints: ORDER defines direction (open_us > close_us is allowed). */
typedef struct {
    int32_t g_open_us, g_close_us;     /* grasp servo pulse at command 0 / 1000   */
    int32_t w_min_us,  w_max_us;       /* wrist servo pulse at command 0 / 1000   */
    int32_t g_enable,  w_enable;       /* 0/1: output PWM for this axis at all    */
    int32_t g_max;                     /* max grip request accepted (<=1000)      */
    int32_t g_close_rate, g_open_rate; /* slew, command units per second          */
    int32_t w_rate;                    /* wrist slew, units per second            */
    int32_t w_lo, w_hi;                /* wrist command clamp (0..1000)           */
    int32_t thr_pm, rel_pm;            /* limit/release as permille of cal span   */
    int32_t lim_backoff;               /* units to back off when limit latches    */
    int32_t lim_margin;                /* units of opening needed to unlatch      */
    int32_t lim_on_n, lim_off_n;       /* debounce samples to latch / unlatch     */
    int32_t med_n, ema_a, os;          /* median window (odd), EMA alpha/256, oversample */
    int32_t wd_ms, stale_ms;           /* command watchdog, sensor stale timeout  */
    int32_t fault_n, stuck_n;          /* consecutive implausible / identical samples */
    int32_t max_close_ms;              /* max continuous CLOSING time before FAULT */
    int32_t cal_ratio_x10;             /* min plateau / rest deviation, x10       */
    int32_t cal_min_span;              /* min plateau, counts                     */
    int32_t cal_noise_pm;              /* max rest deviation, permille of baseline */
    int32_t tel_hz;                    /* telemetry rate, 0 = off                 */
} tri_cfg_t;

void   tri_cfg_defaults(tri_cfg_t *c);
/* 0 = valid, otherwise a positive code (see tri_cfg_errname) */
int    tri_cfg_validate(const tri_cfg_t *c);
const char *tri_cfg_errname(int code);
/* returns 0 ok, -1 unknown key, -2 out of range (cfg untouched on error) */
int    tri_cfg_set(tri_cfg_t *c, const char *key, int64_t v);
int    tri_cfg_get(const tri_cfg_t *c, const char *key, int32_t *v);
size_t tri_cfg_count(void);
const char *tri_cfg_name(size_t i);
