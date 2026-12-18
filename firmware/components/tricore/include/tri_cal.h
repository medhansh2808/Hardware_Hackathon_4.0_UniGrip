/* TriSense - tactile calibration: rest baseline/noise, repeated compression
 * captures, direction, span, validity bounds, threshold/hysteresis.
 * Works on the FILTERED sensor value. Counts are raw touch counts, never
 * force and never pF. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include "tri_cfg.h"

#define TRI_CAL_REST_MIN   200
#define TRI_CAL_REST_MAX   500
#define TRI_CAL_CAP_MAX    300   /* samples per compression capture (3 s @100 Hz) */
#define TRI_CAL_NCAPS      8

typedef enum { TRI_CAL_IDLE = 0, TRI_CAL_REST, TRI_CAL_REST_OK, TRI_CAL_CAP } tri_cal_phase_t;

/* error codes (negative) */
#define TRI_CAL_E_STATE     (-1)
#define TRI_CAL_E_N         (-2)
#define TRI_CAL_E_NOISY     (-3)
#define TRI_CAL_E_SHORT     (-4)   /* capture too short / contact not held */
#define TRI_CAL_E_NOCONTACT (-5)
#define TRI_CAL_E_FEWCAPS   (-6)
#define TRI_CAL_E_DIRECTION (-7)
#define TRI_CAL_E_OVERLAP   (-8)   /* compression not separable from rest noise */
#define TRI_CAL_E_SPREAD    (-9)
#define TRI_CAL_E_DRIFT     (-10)
#define TRI_CAL_E_DEAD      (-11)  /* baseline zero/saturated */
#define TRI_CAL_E_FULL      (-12)

typedef struct {
    tri_cal_phase_t phase;
    bool     valid;          /* accepted calibration */
    bool     rest_ok;
    /* rest */
    uint32_t baseline;
    int32_t  rest_dev;       /* max |x - baseline| over rest samples (counts) */
    int32_t  sigma_x10;      /* 1.4826*MAD, x10 */
    int32_t  drift;          /* median(2nd half) - median(1st half), signed */
    int      rest_err;
    /* captures (signed delta from baseline, counts) */
    int      ncap;
    int32_t  cap_peak[TRI_CAL_NCAPS];
    int32_t  cap_plat[TRI_CAL_NCAPS];
    /* final */
    int      sign;           /* +1: count rises with compression, -1: falls */
    int32_t  span;           /* median |plateau| */
    int32_t  min_plat;
    int32_t  thr, rel;       /* effective limit / release (counts toward compression) */
    uint32_t valid_lo, valid_hi;  /* plausible raw range */
    /* work buffers */
    uint32_t buf[TRI_CAL_REST_MAX];
    int      nbuf, ntarget;
    uint32_t cbuf[TRI_CAL_CAP_MAX];
    int      ncbuf;
} tri_cal_t;

void tri_cal_reset(tri_cal_t *c);
int  tri_cal_start_rest(tri_cal_t *c, int n);
/* feed one filtered sample; returns 1 on the sample that completes the rest
 * phase (check c->rest_ok / c->rest_err), else 0 */
int  tri_cal_feed(tri_cal_t *c, const tri_cfg_t *cfg, uint32_t filtered);
int  tri_cal_start_cap(tri_cal_t *c);
/* returns 0 ok (capture index in *idx) or negative TRI_CAL_E_* */
int  tri_cal_end_cap(tri_cal_t *c, int *idx);
int  tri_cal_accept(tri_cal_t *c, const tri_cfg_t *cfg);
void tri_cal_thresholds(tri_cal_t *c, const tri_cfg_t *cfg);
const char *tri_cal_errname(int e);
