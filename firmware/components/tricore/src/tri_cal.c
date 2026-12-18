#include "tri_cal.h"
#include "tri_util.h"
#include <string.h>
#include <stdlib.h>

static int cmp_i32(const void *a, const void *b)
{
    int32_t x = *(const int32_t *)a, y = *(const int32_t *)b;
    return (x > y) - (x < y);
}
static int cmp_u32(const void *a, const void *b)
{
    uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
    return (x > y) - (x < y);
}
static int32_t iabs32(int32_t v) { return v < 0 ? -v : v; }

const char *tri_cal_errname(int e)
{
    switch (e) {
    case 0: return "OK";
    case TRI_CAL_E_STATE: return "STATE";
    case TRI_CAL_E_N: return "N_RANGE";
    case TRI_CAL_E_NOISY: return "NOISY_REST";
    case TRI_CAL_E_SHORT: return "CAPTURE_SHORT";
    case TRI_CAL_E_NOCONTACT: return "NO_CONTACT";
    case TRI_CAL_E_FEWCAPS: return "TOO_FEW_CAPTURES";
    case TRI_CAL_E_DIRECTION: return "DIRECTION_INCONSISTENT";
    case TRI_CAL_E_OVERLAP: return "OVERLAPS_REST_NOISE";
    case TRI_CAL_E_SPREAD: return "CAPTURES_INCONSISTENT";
    case TRI_CAL_E_DRIFT: return "DRIFT_TOO_LARGE";
    case TRI_CAL_E_DEAD: return "DEAD_SENSOR";
    case TRI_CAL_E_FULL: return "CAPTURE_LIMIT";
    default: return "ERR";
    }
}

void tri_cal_reset(tri_cal_t *c) { memset(c, 0, sizeof(*c)); c->sign = 1; }

int tri_cal_start_rest(tri_cal_t *c, int n)
{
    if (n < TRI_CAL_REST_MIN || n > TRI_CAL_REST_MAX) return TRI_CAL_E_N;
    c->phase = TRI_CAL_REST; c->nbuf = 0; c->ntarget = n;
    c->rest_ok = false; c->valid = false; c->ncap = 0; c->rest_err = 0;
    return 0;
}

static void finish_rest(tri_cal_t *c, const tri_cfg_t *cfg)
{
    int n = c->nbuf, h = n / 2;
    /* drift first (needs time order): medians of each half */
    qsort(c->buf, (size_t)h, sizeof(uint32_t), cmp_u32);
    int32_t m1 = (int32_t)c->buf[h / 2];
    qsort(c->buf + h, (size_t)(n - h), sizeof(uint32_t), cmp_u32);
    int32_t m2 = (int32_t)c->buf[h + (n - h) / 2];
    c->drift = m2 - m1;
    qsort(c->buf, (size_t)n, sizeof(uint32_t), cmp_u32);
    c->baseline = c->buf[n / 2];
    int32_t lo = (int32_t)c->buf[0], hi = (int32_t)c->buf[n - 1], b = (int32_t)c->baseline;
    c->rest_dev = iabs32(b - lo) > iabs32(hi - b) ? iabs32(b - lo) : iabs32(hi - b);
    /* MAD -> sigma (x10) */
    for (int i = 0; i < n; i++) { int32_t d = (int32_t)c->buf[i] - b; c->buf[i] = (uint32_t)iabs32(d); }
    qsort(c->buf, (size_t)n, sizeof(uint32_t), cmp_u32);
    c->sigma_x10 = (int32_t)(((int64_t)c->buf[n / 2] * 14826 + 500) / 1000);
    c->rest_err = 0;
    if (c->baseline == 0 || c->baseline >= 0xFFFFFF00u) c->rest_err = TRI_CAL_E_DEAD;
    else if ((int64_t)c->rest_dev * 1000 > (int64_t)c->baseline * cfg->cal_noise_pm) c->rest_err = TRI_CAL_E_NOISY;
    c->rest_ok = (c->rest_err == 0);
    c->phase = c->rest_ok ? TRI_CAL_REST_OK : TRI_CAL_IDLE;
}

int tri_cal_feed(tri_cal_t *c, const tri_cfg_t *cfg, uint32_t filtered)
{
    if (c->phase == TRI_CAL_REST) {
        c->buf[c->nbuf++] = filtered;
        if (c->nbuf >= c->ntarget) { finish_rest(c, cfg); return 1; }
    } else if (c->phase == TRI_CAL_CAP) {
        if (c->ncbuf < TRI_CAL_CAP_MAX) c->cbuf[c->ncbuf++] = filtered;
    }
    return 0;
}

int tri_cal_start_cap(tri_cal_t *c)
{
    if (c->phase != TRI_CAL_REST_OK) return TRI_CAL_E_STATE;
    if (c->ncap >= TRI_CAL_NCAPS) return TRI_CAL_E_FULL;
    c->ncbuf = 0; c->phase = TRI_CAL_CAP;
    return 0;
}

int tri_cal_end_cap(tri_cal_t *c, int *idx)
{
    if (c->phase != TRI_CAL_CAP) return TRI_CAL_E_STATE;
    c->phase = TRI_CAL_REST_OK;
    int n = c->ncbuf;
    if (n < 30) return TRI_CAL_E_SHORT;
    int32_t b = (int32_t)c->baseline, peak = 0;
    for (int i = 0; i < n; i++) {
        int32_t d = (int32_t)c->cbuf[i] - b;
        if (iabs32(d) > iabs32(peak)) peak = d;
    }
    if (peak == 0) return TRI_CAL_E_NOCONTACT;
    int s = peak > 0 ? 1 : -1;
    int32_t held[TRI_CAL_CAP_MAX]; int nh = 0;
    for (int i = 0; i < n; i++) {
        int32_t d = (int32_t)c->cbuf[i] - b;
        if ((int64_t)d * s * 2 >= (int64_t)iabs32(peak)) held[nh++] = d;
    }
    if (nh < 15) return TRI_CAL_E_SHORT;                 /* contact not held long enough */
    qsort(held, (size_t)nh, sizeof(int32_t), cmp_i32);
    c->cap_peak[c->ncap] = peak;
    c->cap_plat[c->ncap] = held[nh / 2];
    if (idx) *idx = c->ncap;
    c->ncap++;
    return 0;
}

void tri_cal_thresholds(tri_cal_t *c, const tri_cfg_t *cfg)
{
    int32_t dev = c->rest_dev > 0 ? c->rest_dev : 1;
    int32_t thr = (int32_t)((int64_t)c->span * cfg->thr_pm / 1000);
    if (thr < 2 * dev) thr = 2 * dev;                         /* noise guard */
    int32_t cap = (int32_t)((int64_t)c->min_plat * 8 / 10);   /* stay below weakest plateau */
    if (thr > cap) thr = cap;
    int32_t rel = (int32_t)((int64_t)c->span * cfg->rel_pm / 1000);
    if (rel > thr * 3 / 4) rel = thr * 3 / 4;
    if (rel < dev) rel = dev;                                 /* must be reachable at rest */
    if (rel >= thr) rel = thr - 1;
    c->thr = thr; c->rel = rel;
}

int tri_cal_accept(tri_cal_t *c, const tri_cfg_t *cfg)
{
    if (c->phase != TRI_CAL_REST_OK || !c->rest_ok) return TRI_CAL_E_STATE;
    if (c->ncap < 3) return TRI_CAL_E_FEWCAPS;
    int s = c->cap_plat[0] > 0 ? 1 : -1;
    int32_t mn = 0x7fffffff, mx = 0, a[TRI_CAL_NCAPS];
    for (int i = 0; i < c->ncap; i++) {
        if ((c->cap_plat[i] > 0 ? 1 : -1) != s) return TRI_CAL_E_DIRECTION;
        a[i] = iabs32(c->cap_plat[i]);
        if (a[i] < mn) mn = a[i];
        if (a[i] > mx) mx = a[i];
    }
    int32_t dev = c->rest_dev > 0 ? c->rest_dev : 1;
    if (mn < cfg->cal_min_span || (int64_t)mn * 10 < (int64_t)cfg->cal_ratio_x10 * dev) return TRI_CAL_E_OVERLAP;
    if (mn * 2 < mx) return TRI_CAL_E_SPREAD;
    if (iabs32(c->drift) * 10 > mn) return TRI_CAL_E_DRIFT;
    qsort(a, (size_t)c->ncap, sizeof(int32_t), cmp_i32);
    c->sign = s; c->min_plat = mn; c->span = a[c->ncap / 2];
    int64_t b = c->baseline, m4 = (int64_t)mx * 4;
    int64_t lo = b - m4, hi = b + m4;
    c->valid_lo = lo < 1 ? 1u : (uint32_t)lo;
    c->valid_hi = hi > 0xFFFFFFF0LL ? 0xFFFFFFF0u : (uint32_t)hi;
    tri_cal_thresholds(c, cfg);
    c->valid = true; c->phase = TRI_CAL_IDLE;
    return 0;
}
