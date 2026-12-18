/* TriSense - device core: sensor pipeline + calibration + controller + wire
 * protocol. Hardware-independent. The hardware layer feeds samples, bytes and
 * time, and applies tri_dev_outputs() to the PWM peripheral. */
#pragma once
#include "tri_cfg.h"
#include "tri_util.h"
#include "tri_cal.h"
#include "tri_ctrl.h"

typedef void (*tri_out_fn)(const char *line, size_t len, void *user);
typedef int  (*tri_save_fn)(const tri_cfg_t *cfg, void *user);   /* 0 = ok */

typedef struct {
    bool pwm_on, g_on, w_on;
    int  g_us, w_us;
} tri_outputs_t;

typedef struct {
    tri_cfg_t  cfg;
    tri_cal_t  cal;
    tri_ctrl_t ctrl;
    bool limit_enabled;
    tri_filt_t filt;
    /* sensor */
    uint32_t raw, flt, last_raw;
    bool     have_last, started, read_ok_now;
    uint64_t sample_us, last_good_us;
    int      bad_cnt, stuck_cnt;
    bool     sample_ok, sample_stale, sample_bad;
    int32_t  delta, comp, ci_pm;
    uint32_t n_samples, n_fail;
    /* noise bench */
    bool     noise_on; int noise_n, noise_cnt; uint32_t noise_seq; bool noise_has_seq;
    uint32_t rmin, rmax, fmin, fmax; uint64_t rsum, rsq, fsum, fsq;
    /* io */
    char     rx[TRI_LINE_MAX + 1]; size_t rxn; bool rx_over;
    uint32_t n_bad, n_ovf, n_badseq;
    uint64_t last_err_us, last_tel_us;
    tri_state_t prev_state;
    bool     pend_limit; uint64_t pend_sample_us; int32_t pend_comp, pend_thr, pend_g;
    /* hooks */
    tri_out_fn out; void *out_u;
    tri_save_fn save; void *save_u;
    const char *idf_ver;
    bool     cfg_loaded_ok;
} tri_dev_t;

void tri_dev_init(tri_dev_t *d, const tri_cfg_t *cfg_or_null, tri_out_fn out, void *out_u);
void tri_dev_sample(tri_dev_t *d, uint64_t now_us, bool read_ok, uint32_t raw);
void tri_dev_tick(tri_dev_t *d, uint64_t now_us);
void tri_dev_pwm_done(tri_dev_t *d, uint64_t now_us);     /* call right after PWM update */
void tri_dev_rx(tri_dev_t *d, const uint8_t *data, size_t n, uint64_t now_us);
void tri_dev_hello(tri_dev_t *d);
void tri_dev_outputs(const tri_dev_t *d, tri_outputs_t *o);
