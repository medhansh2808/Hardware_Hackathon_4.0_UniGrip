#include "tri_cfg.h"
#include <string.h>
#include <stddef.h>

typedef struct { const char *name; size_t off; int32_t lo, hi; } field_t;
#define F(n, lo, hi) { #n, offsetof(tri_cfg_t, n), lo, hi }

/* key names must be <= 15 chars (protocol string limit) */
static const field_t k_fields[] = {
    F(g_open_us,  TRI_PULSE_ABS_MIN_US, TRI_PULSE_ABS_MAX_US),
    F(g_close_us, TRI_PULSE_ABS_MIN_US, TRI_PULSE_ABS_MAX_US),
    F(w_min_us,   TRI_PULSE_ABS_MIN_US, TRI_PULSE_ABS_MAX_US),
    F(w_max_us,   TRI_PULSE_ABS_MIN_US, TRI_PULSE_ABS_MAX_US),
    F(g_enable, 0, 1), F(w_enable, 0, 1),
    F(g_max, 100, 1000),
    F(g_close_rate, 10, 2000), F(g_open_rate, 10, 2000), F(w_rate, 10, 2000),
    F(w_lo, 0, 1000), F(w_hi, 0, 1000),
    F(thr_pm, 100, 900), F(rel_pm, 50, 800),
    F(lim_backoff, 0, 200), F(lim_margin, 20, 500),
    F(lim_on_n, 1, 5), F(lim_off_n, 1, 50),
    F(med_n, 1, 9), F(ema_a, 1, 256), F(os, 1, 8),
    F(wd_ms, 100, 2000), F(stale_ms, 20, 1000),
    F(fault_n, 2, 50), F(stuck_n, 0, 10000),
    F(max_close_ms, 1000, 30000),
    F(cal_ratio_x10, 25, 200), F(cal_min_span, 1, 100000), F(cal_noise_pm, 1, 500),
    F(tel_hz, 0, 50),
};
#define NFIELDS (sizeof(k_fields) / sizeof(k_fields[0]))

static int32_t *ptr(tri_cfg_t *c, const field_t *f) { return (int32_t *)((char *)c + f->off); }

void tri_cfg_defaults(tri_cfg_t *c)
{
    /* Conservative bring-up defaults: ~60 us (~5 deg) travel around centre.
     * Widen ONE servo at a time with linkage disengaged. */
    *c = (tri_cfg_t){
        .g_open_us = 1500, .g_close_us = 1560,
        .w_min_us = 1470,  .w_max_us = 1530,
        .g_enable = 1, .w_enable = 0,          /* one axis at a time on bring-up */
        .g_max = 1000,
        .g_close_rate = 250, .g_open_rate = 500, .w_rate = 400,
        .w_lo = 0, .w_hi = 1000,
        .thr_pm = 500, .rel_pm = 250,
        .lim_backoff = 0, .lim_margin = 80,
        .lim_on_n = 1, .lim_off_n = 5,
        .med_n = 5, .ema_a = 128, .os = 1,
        .wd_ms = 350, .stale_ms = 100,
        .fault_n = 5, .stuck_n = 200,
        .max_close_ms = 8000,
        .cal_ratio_x10 = 30, .cal_min_span = 20, .cal_noise_pm = 20,
        .tel_hz = 20,
    };
}

int tri_cfg_validate(const tri_cfg_t *c)
{
    tri_cfg_t t = *c;
    for (size_t i = 0; i < NFIELDS; i++) {
        int32_t v = *ptr(&t, &k_fields[i]);
        if (v < k_fields[i].lo || v > k_fields[i].hi) return 1;       /* range */
    }
    if ((c->med_n & 1) == 0) return 2;                                 /* median window must be odd */
    int32_t gs = c->g_close_us - c->g_open_us; if (gs < 0) gs = -gs;
    int32_t ws = c->w_max_us - c->w_min_us;    if (ws < 0) ws = -ws;
    if (gs < 10 || ws < 10) return 3;                                  /* degenerate servo travel */
    if (c->w_hi - c->w_lo < 50) return 4;                              /* wrist window too small */
    if (c->rel_pm >= c->thr_pm) return 5;                              /* hysteresis must be positive */
    return 0;
}

const char *tri_cfg_errname(int code)
{
    switch (code) {
    case 0: return "OK"; case 1: return "RANGE"; case 2: return "MED_ODD";
    case 3: return "SERVO_SPAN"; case 4: return "WRIST_WINDOW"; case 5: return "HYSTERESIS";
    default: return "INVALID";
    }
}

int tri_cfg_set(tri_cfg_t *c, const char *key, int64_t v)
{
    for (size_t i = 0; i < NFIELDS; i++) {
        if (strcmp(key, k_fields[i].name) != 0) continue;
        if (v < k_fields[i].lo || v > k_fields[i].hi) return -2;
        *ptr(c, &k_fields[i]) = (int32_t)v;
        return 0;
    }
    return -1;
}

int tri_cfg_get(const tri_cfg_t *c, const char *key, int32_t *v)
{
    tri_cfg_t t = *c;
    for (size_t i = 0; i < NFIELDS; i++)
        if (strcmp(key, k_fields[i].name) == 0) { *v = *ptr(&t, &k_fields[i]); return 0; }
    return -1;
}

size_t tri_cfg_count(void) { return NFIELDS; }
const char *tri_cfg_name(size_t i) { return i < NFIELDS ? k_fields[i].name : NULL; }
