#include "tri_dev.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

#define OUT_MAX 400

static void emit(tri_dev_t *d, const char *fmt, ...)
{
    char b[OUT_MAX];
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(b, sizeof(b) - 1, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if ((size_t)n > sizeof(b) - 2) n = (int)sizeof(b) - 2;
    b[n++] = '\n';
    if (d->out) d->out(b, (size_t)n, d->out_u);
}

static int32_t sat32(int64_t v) { return v > 2147483647LL ? 2147483647 : (v < -2147483647LL ? -2147483647 : (int32_t)v); }

void tri_dev_init(tri_dev_t *d, const tri_cfg_t *cfg, tri_out_fn out, void *out_u)
{
    memset(d, 0, sizeof(*d));
    if (cfg && tri_cfg_validate(cfg) == 0) { d->cfg = *cfg; d->cfg_loaded_ok = true; }
    else tri_cfg_defaults(&d->cfg);
    tri_cal_reset(&d->cal);
    tri_ctrl_init(&d->ctrl);
    tri_filt_init(&d->filt, d->cfg.med_n, d->cfg.ema_a);
    d->out = out; d->out_u = out_u;
    d->idf_ver = "";
    d->prev_state = TRI_ST_DISARMED;
}

void tri_dev_hello(tri_dev_t *d)
{
    emit(d, "{\"t\":\"hello\",\"dev\":\"trisense\",\"fw\":\"%s\",\"proto\":%d,\"idf\":\"%s\","
            "\"st\":\"%s\",\"touch_gpio\":%d,\"grasp_gpio\":%d,\"wrist_gpio\":%d,\"line_max\":%d,\"nc14\":%d,\"cfg_ok\":%d}",
         TRI_FW_VERSION, TRI_PROTO_VERSION, d->idf_ver, tri_state_name(d->ctrl.state),
         TRI_PIN_TOUCH, TRI_PIN_GRASP_PWM, TRI_PIN_WRIST_PWM, TRI_LINE_MAX, d->limit_enabled ? 1 : 0, d->cfg_loaded_ok ? 1 : 0);
}

/* ---- sensor pipeline ----------------------------------------------------- */
static void noise_reset(tri_dev_t *d, int n)
{
    d->noise_on = true; d->noise_n = n; d->noise_cnt = 0;
    d->rmin = d->fmin = 0xFFFFFFFFu; d->rmax = d->fmax = 0;
    d->rsum = d->rsq = d->fsum = d->fsq = 0;
}

static void noise_finish(tri_dev_t *d)
{
    double n = d->noise_n;
    double rm = (double)d->rsum / n, fm = (double)d->fsum / n;
    double rs = sqrt(fmax(0.0, (double)d->rsq / n - rm * rm));
    double fs = sqrt(fmax(0.0, (double)d->fsq / n - fm * fm));
    emit(d, "{\"t\":\"noise\",\"seq\":%lu,\"n\":%d,\"state\":\"%s\",\"raw_min\":%lu,\"raw_max\":%lu,\"raw_mean\":%.1f,\"raw_std\":%.2f,"
            "\"flt_min\":%lu,\"flt_max\":%lu,\"flt_mean\":%.1f,\"flt_std\":%.2f}",
         (unsigned long)d->noise_seq, d->noise_n, tri_state_name(d->ctrl.state),
         (unsigned long)d->rmin, (unsigned long)d->rmax, rm, rs,
         (unsigned long)d->fmin, (unsigned long)d->fmax, fm, fs);
    d->noise_on = false;
}

static void emit_cal_rest(tri_dev_t *d)
{
    tri_cal_t *c = &d->cal;
    emit(d, "{\"t\":\"cal\",\"ph\":\"rest\",\"ok\":%d,\"err\":\"%s\",\"n\":%d,\"base\":%lu,\"dev\":%ld,\"sig10\":%ld,\"drift\":%ld}",
         c->rest_ok ? 1 : 0, tri_cal_errname(c->rest_err), c->nbuf,
         (unsigned long)c->baseline, (long)c->rest_dev, (long)c->sigma_x10, (long)c->drift);
}

void tri_dev_sample(tri_dev_t *d, uint64_t now, bool read_ok, uint32_t raw)
{
    const tri_cfg_t *cfg = &d->cfg;
    d->sample_us = now; d->read_ok_now = read_ok;
    if (!d->started) { d->started = true; d->last_good_us = now; }
    if (!read_ok) {
        d->n_fail++;
    } else {
        d->n_samples++; d->raw = raw;
        bool sat = (raw == 0 || raw == 0xFFFFFFFFu);
        bool implaus = d->cal.valid && (raw < d->cal.valid_lo || raw > d->cal.valid_hi);
        if (sat || implaus) d->bad_cnt++; else d->bad_cnt = 0;
        if (d->have_last && raw == d->last_raw) d->stuck_cnt++; else d->stuck_cnt = 0;
        d->last_raw = raw; d->have_last = true;
        d->flt = tri_filt_push(&d->filt, raw);
        if (!sat) {
            if (d->cal.phase != TRI_CAL_IDLE && tri_cal_feed(&d->cal, cfg, d->flt)) emit_cal_rest(d);
            if (d->noise_on) {
                if (raw < d->rmin) d->rmin = raw;
                if (raw > d->rmax) d->rmax = raw;
                if (d->flt < d->fmin) d->fmin = d->flt;
                if (d->flt > d->fmax) d->fmax = d->flt;
                d->rsum += raw; d->rsq += (uint64_t)raw * raw;
                d->fsum += d->flt; d->fsq += (uint64_t)d->flt * d->flt;
                if (++d->noise_cnt >= d->noise_n) noise_finish(d);
            }
        }
        if (d->bad_cnt == 0) d->last_good_us = now;
    }
    d->sample_stale = (now - d->last_good_us) > (uint64_t)cfg->stale_ms * 1000u;
    bool stuck = d->cal.valid && d->cal.rest_dev >= 3 && cfg->stuck_n > 0 && d->stuck_cnt >= cfg->stuck_n;
    d->sample_bad = d->bad_cnt >= cfg->fault_n || stuck;
    d->sample_ok = read_ok && d->bad_cnt == 0 && !d->sample_stale && !stuck;

    /* delta / compression index (counts and ratio, NOT force, NOT pF) */
    if (d->cal.valid || d->cal.rest_ok) {
        d->delta = sat32((int64_t)d->flt - (int64_t)d->cal.baseline);
        d->comp = d->cal.valid ? sat32((int64_t)d->delta * d->cal.sign) : d->delta;
        int64_t ci = d->cal.valid && d->cal.span > 0 ? (int64_t)d->comp * 1000 / d->cal.span : 0;
        d->ci_pm = ci > 2000 ? 2000 : (ci < -1000 ? -1000 : (int32_t)ci);
    } else { d->delta = d->comp = d->ci_pm = 0; }
}

/* ---- outputs ------------------------------------------------------------- */
void tri_dev_outputs(const tri_dev_t *d, tri_outputs_t *o)
{
    const tri_cfg_t *c = &d->cfg;
    o->pwm_on = d->ctrl.pwm_on;
    o->g_on = o->pwm_on && c->g_enable;
    o->w_on = o->pwm_on && c->w_enable;
    int64_t g = ((int64_t)(c->g_close_us - c->g_open_us) * d->ctrl.g_q) / (1000LL << 10);
    int64_t w = ((int64_t)(c->w_max_us - c->w_min_us) * d->ctrl.w_q) / (1000LL << 10);
    int gu = c->g_open_us + (int)g, wu = c->w_min_us + (int)w;
    if (gu < TRI_PULSE_ABS_MIN_US) gu = TRI_PULSE_ABS_MIN_US;
    if (gu > TRI_PULSE_ABS_MAX_US) gu = TRI_PULSE_ABS_MAX_US;
    if (wu < TRI_PULSE_ABS_MIN_US) wu = TRI_PULSE_ABS_MIN_US;
    if (wu > TRI_PULSE_ABS_MAX_US) wu = TRI_PULSE_ABS_MAX_US;
    o->g_us = gu; o->w_us = wu;
}

/* ---- telemetry ----------------------------------------------------------- */
static void emit_tel(tri_dev_t *d, uint64_t now)
{
    const tri_ctrl_t *c = &d->ctrl;
    long age = c->have_set ? (long)((now - c->last_set_us) / 1000) : -1;
    emit(d, "{\"t\":\"tel\",\"us\":%llu,\"st\":\"%s\",\"raw\":%lu,\"flt\":%lu,\"base\":%lu,\"d\":%ld,\"ci\":%ld,"
            "\"thr\":%ld,\"rq_g\":%ld,\"cm_g\":%ld,\"rq_w\":%ld,\"cm_w\":%ld,\"arm\":%d,\"act\":%d,\"lim\":%d,"
            "\"flt_r\":\"%s\",\"stop\":\"%s\",\"seq\":%lu,\"age\":%ld,\"prot\":%d,\"sok\":%d,\"cal\":%d,\"endstop\":%d}",
         (unsigned long long)now, tri_state_name(c->state), (unsigned long)d->raw, (unsigned long)d->flt,
         (unsigned long)((d->cal.valid || d->cal.rest_ok) ? d->cal.baseline : 0), (long)d->delta, (long)d->ci_pm,
         (long)(d->cal.valid ? d->cal.thr : 0), (long)c->g_req, (long)TRI_G(c), (long)c->w_req, (long)TRI_W(c),
         c->armed ? 1 : 0, c->active ? 1 : 0, c->limit ? 1 : 0,
         tri_fault_name(c->fault), tri_stop_name(c->stop_reason), (unsigned long)c->set_seq, age,
         (c->armed && !c->bench) ? 1 : 0, d->sample_ok ? 1 : 0, d->cal.valid ? 1 : 0, c->endstop ? 1 : 0);
}

void tri_dev_tick(tri_dev_t *d, uint64_t now)
{
    tri_in_t in = {
        .now_us = now, .sample_us = d->sample_us,
        .sample_ok = d->sample_ok, .sample_stale = d->sample_stale, .sample_bad = d->sample_bad,
        .cal_valid = d->cal.valid, .comp = d->comp, .thr = d->cal.thr, .rel = d->cal.rel,
    };
    tri_ctrl_step(&d->ctrl, &d->cfg, &in);
    const tri_ctrl_t *c = &d->ctrl;
    if (c->ev_limit) {
        d->pend_limit = true; d->pend_sample_us = c->ev_sample_us;
        d->pend_comp = c->ev_comp; d->pend_thr = d->cal.thr; d->pend_g = c->g_at_limit;
    }
    if (c->ev_unlimit) emit(d, "{\"t\":\"ev\",\"e\":\"LIMIT_CLEARED\",\"us\":%llu}", (unsigned long long)now);
    if (c->state != d->prev_state) {
        emit(d, "{\"t\":\"ev\",\"e\":\"STATE\",\"us\":%llu,\"from\":\"%s\",\"to\":\"%s\",\"flt_r\":\"%s\",\"stop\":\"%s\"}",
             (unsigned long long)now, tri_state_name(d->prev_state), tri_state_name(c->state),
             tri_fault_name(c->fault), tri_stop_name(c->stop_reason));
        d->prev_state = c->state;
    }
    if (d->cfg.tel_hz > 0 && (now - d->last_tel_us) >= 1000000ull / (uint64_t)d->cfg.tel_hz) {
        d->last_tel_us = now; emit_tel(d, now);
    }
}

void tri_dev_pwm_done(tri_dev_t *d, uint64_t now)
{
    if (!d->pend_limit) return;
    d->pend_limit = false;
    /* sample->PWM-register latency of the firmware path. NOT mechanical stop time. */
    emit(d, "{\"t\":\"ev\",\"e\":\"LIMIT\",\"us\":%llu,\"g\":%ld,\"comp\":%ld,\"thr\":%ld,\"lat_us\":%llu}",
         (unsigned long long)now, (long)d->pend_g, (long)d->pend_comp, (long)d->pend_thr,
         (unsigned long long)(now - d->pend_sample_us));
}

/* ---- protocol ------------------------------------------------------------ */
static void err_line(tri_dev_t *d, uint64_t now, const char *why)
{
    d->n_bad++;
    if (d->last_err_us == 0 || now - d->last_err_us >= 50000) {     /* rate limit garbage floods */
        d->last_err_us = now ? now : 1;
        emit(d, "{\"t\":\"err\",\"e\":\"%s\",\"bad\":%lu,\"ovf\":%lu}", why, (unsigned long)d->n_bad, (unsigned long)d->n_ovf);
    }
}

typedef struct { const tri_kv_t *kv; int n; bool has_seq; uint32_t seq; bool bad; } cmd_t;

static bool keys_ok(const cmd_t *c, const char *allowed)
{
    for (int i = 0; i < c->n; i++) {
        const char *p = allowed; size_t kl = strlen(c->kv[i].k); bool ok = false;
        while (*p) {
            const char *e = strchr(p, ' '); size_t l = e ? (size_t)(e - p) : strlen(p);
            if (l == kl && strncmp(p, c->kv[i].k, l) == 0) { ok = true; break; }
            if (!e) break;
            p = e + 1;
        }
        if (!ok) return false;
    }
    return true;
}

/* integer field with range; returns false if missing/wrong type/out of range */
static bool geti(const cmd_t *c, const char *k, int64_t lo, int64_t hi, int64_t *out)
{
    const tri_kv_t *e = tri_kv_find(c->kv, c->n, k);
    if (!e || e->is_str || e->i < lo || e->i > hi) return false;
    *out = e->i; return true;
}
static const char *gets(const cmd_t *c, const char *k)
{
    const tri_kv_t *e = tri_kv_find(c->kv, c->n, k);
    return (e && e->is_str) ? e->s : NULL;
}

static void ack(tri_dev_t *d, const char *cmd, const cmd_t *c, const char *err)
{
    char sq[24] = "";
    if (c->has_seq) snprintf(sq, sizeof(sq), "\"seq\":%lu,", (unsigned long)c->seq);
    if (err) emit(d, "{\"t\":\"ack\",\"c\":\"%s\",%s\"ok\":0,\"err\":\"%s\",\"st\":\"%s\"}", cmd, sq, err, tri_state_name(d->ctrl.state));
    else     emit(d, "{\"t\":\"ack\",\"c\":\"%s\",%s\"ok\":1,\"st\":\"%s\"}", cmd, sq, tri_state_name(d->ctrl.state));
}

static tri_in_t make_in(const tri_dev_t *d, uint64_t now)
{
    tri_in_t in = { .now_us = now, .sample_us = d->sample_us, .sample_ok = d->sample_ok,
                    .sample_stale = d->sample_stale, .sample_bad = d->sample_bad,
                    .cal_valid = d->cal.valid, .comp = d->comp, .thr = d->cal.thr, .rel = d->cal.rel };
    return in;
}

static void emit_status(tri_dev_t *d)
{
    const tri_cal_t *k = &d->cal; const tri_ctrl_t *c = &d->ctrl;
    emit(d, "{\"t\":\"status\",\"st\":\"%s\",\"flt_r\":\"%s\",\"stop\":\"%s\",\"cal\":%d,\"rest\":%d,\"ncap\":%d,\"base\":%lu,\"sign\":%d,"
            "\"span\":%ld,\"minp\":%ld,\"dev\":%ld,\"sig10\":%ld,\"drift\":%ld,\"thr\":%ld,\"rel\":%ld,\"vlo\":%lu,\"vhi\":%lu,"
            "\"bad\":%lu,\"ovf\":%lu,\"bseq\":%lu,\"ns\":%lu,\"nf\":%lu,\"nlim\":%lu,\"bench\":%d,\"cfg_ok\":%d}",
         tri_state_name(c->state), tri_fault_name(c->fault), tri_stop_name(c->stop_reason),
         k->valid ? 1 : 0, k->rest_ok ? 1 : 0, k->ncap, (unsigned long)k->baseline, k->sign,
         (long)k->span, (long)k->min_plat, (long)k->rest_dev, (long)k->sigma_x10, (long)k->drift,
         (long)k->thr, (long)k->rel, (unsigned long)k->valid_lo, (unsigned long)k->valid_hi,
         (unsigned long)d->n_bad, (unsigned long)d->n_ovf, (unsigned long)d->n_badseq,
         (unsigned long)d->n_samples, (unsigned long)d->n_fail, (unsigned long)c->n_limit,
         c->bench ? 1 : 0, d->cfg_loaded_ok ? 1 : 0);
}

static void cfg_dump(tri_dev_t *d)
{
    size_t n = tri_cfg_count(), i = 0; int part = 0;
    while (i < n) {
        char b[OUT_MAX]; int len = snprintf(b, sizeof(b), "{\"t\":\"cfg\",\"part\":%d", part++);
        for (int j = 0; j < 8 && i < n; j++, i++) {
            int32_t v = 0; const char *k = tri_cfg_name(i); tri_cfg_get(&d->cfg, k, &v);
            len += snprintf(b + len, sizeof(b) - (size_t)len, ",\"%s\":%ld", k, (long)v);
        }
        snprintf(b + len, sizeof(b) - (size_t)len, ",\"last\":%d}", i >= n ? 1 : 0);
        emit(d, "%s", b);
    }
}

static void cfg_changed(tri_dev_t *d, const char *key)
{
    if (!strcmp(key, "med_n") || !strcmp(key, "ema_a") || !strcmp(key, "os")) {         /* filtered distribution changed */
        tri_filt_init(&d->filt, d->cfg.med_n, d->cfg.ema_a);
        tri_cal_reset(&d->cal);
    } else if (!strcmp(key, "thr_pm") || !strcmp(key, "rel_pm")) {
        if (d->cal.valid) tri_cal_thresholds(&d->cal, &d->cfg);
    }
}

static void dispatch(tri_dev_t *d, const tri_kv_t *kv, int n, uint64_t now)
{
    const char *cmd = NULL;
    const tri_kv_t *ce = tri_kv_find(kv, n, "c");
    if (ce && ce->is_str) cmd = ce->s;
    if (!cmd) { err_line(d, now, "NO_CMD"); return; }
    cmd_t c = { .kv = kv, .n = n };
    const tri_kv_t *se = tri_kv_find(kv, n, "seq");
    if (se) {
        if (se->is_str || se->i < 0 || se->i > 4294967295LL) {
            if (strcmp(cmd, "STOP") && strcmp(cmd, "DISARM")) { err_line(d, now, "BAD_SEQ"); return; }
        } else {
            c.has_seq = true; c.seq = (uint32_t)se->i;
        }
    }
    tri_ctrl_t *ct = &d->ctrl;
    #define IS(x) (strcmp(cmd, x) == 0)
    #define KEYS(s) do { if (!keys_ok(&c, s)) { err_line(d, now, "BAD_KEY"); return; } } while (0)
    #define NEEDSEQ() do { if (!c.has_seq) { ack(d, cmd, &c, "SEQ_REQUIRED"); return; } } while (0)

    if (IS("SET")) {                                  /* hot path: no ack, state is in telemetry */
        KEYS("c seq g w en");
        int64_t g, w, en;
        if (!c.has_seq || !geti(&c, "g", 0, 1000, &g) || !geti(&c, "w", 0, 1000, &w) || !geti(&c, "en", 0, 1, &en)) {
            err_line(d, now, "SET_ARGS"); return;
        }
        if (ct->active && now - ct->last_set_us > (uint64_t)d->cfg.wd_ms * 1000u)
            tri_ctrl_stop(ct, TRI_STOP_COMMS);
        if (tri_ctrl_set(ct, now, c.seq, (int32_t)g, (int32_t)w, en != 0)) d->n_badseq++;
    } else if (IS("PING")) {
        KEYS("c seq");
        tri_ctrl_heartbeat(ct, now);                  /* heartbeat only: never grants permission to move */
        emit(d, "{\"t\":\"pong\",\"seq\":%lu,\"us\":%llu}", (unsigned long)(c.has_seq ? c.seq : 0), (unsigned long long)now);
    } else if (IS("HELLO")) {
        KEYS("c seq");
        tri_ctrl_hello(ct); tri_dev_hello(d);
    } else if (IS("STATUS")) {
        KEYS("c seq"); emit_status(d);
    } else if (IS("STOP")) {
        KEYS("c seq"); tri_ctrl_stop(ct, TRI_STOP_USER); ack(d, cmd, &c, NULL);
    } else if (IS("DISARM")) {
        KEYS("c seq"); tri_ctrl_disarm(ct); ack(d, cmd, &c, NULL);
    } else if (IS("ARM")) {
        KEYS("c seq mode"); NEEDSEQ();
        const char *m = gets(&c, "mode"); bool bench = false;
        if (m) { if (!strcmp(m, "bench")) bench = true; else if (strcmp(m, "normal")) { ack(d, cmd, &c, "MODE"); return; } }
        tri_in_t in = make_in(d, now);
        ack(d, cmd, &c, tri_ctrl_arm(ct, &d->cfg, &in, bench));
    } else if (IS("RELEASE")) {
        KEYS("c seq"); NEEDSEQ(); ack(d, cmd, &c, tri_ctrl_release(ct));
    } else if (IS("FAULT_RESET")) {
        KEYS("c seq"); NEEDSEQ(); ack(d, cmd, &c, tri_ctrl_fault_reset(ct));
    } else if (IS("CAL_START")) {
        KEYS("c seq"); NEEDSEQ();
        if (ct->armed || ct->fault) { ack(d, cmd, &c, "STATE"); return; }
        tri_cal_reset(&d->cal); tri_ctrl_set_calibrating(ct, true); ack(d, cmd, &c, NULL);
    } else if (IS("CAL_ABORT")) {
        KEYS("c seq"); NEEDSEQ();
        if (ct->armed) { ack(d, cmd, &c, "STATE"); return; }
        tri_cal_reset(&d->cal); tri_ctrl_set_calibrating(ct, false); ack(d, cmd, &c, NULL);
    } else if (IS("CAL_REST")) {
        KEYS("c seq n"); NEEDSEQ();
        int64_t nn = 200;
        if (tri_kv_find(kv, n, "n") && !geti(&c, "n", TRI_CAL_REST_MIN, TRI_CAL_REST_MAX, &nn)) { ack(d, cmd, &c, "N_RANGE"); return; }
        if (!ct->calibrating || ct->armed) { ack(d, cmd, &c, "STATE"); return; }
        int r = tri_cal_start_rest(&d->cal, (int)nn);
        ack(d, cmd, &c, r ? tri_cal_errname(r) : NULL);
    } else if (IS("CAL_PRESS")) {
        KEYS("c seq"); NEEDSEQ();
        if (!ct->calibrating) { ack(d, cmd, &c, "STATE"); return; }
        int r = tri_cal_start_cap(&d->cal); ack(d, cmd, &c, r ? tri_cal_errname(r) : NULL);
    } else if (IS("CAL_PRESS_END")) {
        KEYS("c seq"); NEEDSEQ();
        if (!ct->calibrating) { ack(d, cmd, &c, "STATE"); return; }
        int idx = -1; int r = tri_cal_end_cap(&d->cal, &idx);
        ack(d, cmd, &c, r ? tri_cal_errname(r) : NULL);
        if (!r) emit(d, "{\"t\":\"cal\",\"ph\":\"cap\",\"ok\":1,\"idx\":%d,\"peak\":%ld,\"plat\":%ld}", idx,
                     (long)d->cal.cap_peak[idx], (long)d->cal.cap_plat[idx]);
    } else if (IS("CAL_ACCEPT")) {
        KEYS("c seq"); NEEDSEQ();
        if (!ct->calibrating) { ack(d, cmd, &c, "STATE"); return; }
        int r = tri_cal_accept(&d->cal, &d->cfg);
        ack(d, cmd, &c, r ? tri_cal_errname(r) : NULL);
        if (!r) {
            tri_ctrl_set_calibrating(ct, false);
            emit(d, "{\"t\":\"cal\",\"ph\":\"accept\",\"ok\":1,\"sign\":%d,\"span\":%ld,\"minp\":%ld,\"thr\":%ld,\"rel\":%ld,"
                    "\"vlo\":%lu,\"vhi\":%lu,\"base\":%lu}", d->cal.sign, (long)d->cal.span, (long)d->cal.min_plat,
                 (long)d->cal.thr, (long)d->cal.rel, (unsigned long)d->cal.valid_lo, (unsigned long)d->cal.valid_hi,
                 (unsigned long)d->cal.baseline);
        } else emit(d, "{\"t\":\"cal\",\"ph\":\"accept\",\"ok\":0,\"err\":\"%s\"}", tri_cal_errname(r));
    } else if (IS("NOISE")) {
        KEYS("c seq n"); NEEDSEQ();
        int64_t nn = 200;
        if (!geti(&c, "n", 50, 2000, &nn)) { ack(d, cmd, &c, "N_RANGE"); return; }
        if (d->noise_on) { ack(d, cmd, &c, "BUSY"); return; }
        d->noise_seq = c.seq; noise_reset(d, (int)nn); ack(d, cmd, &c, NULL);
    } else if (IS("CFG")) {
        KEYS("c seq k v"); NEEDSEQ();
        const char *k = gets(&c, "k"); const tri_kv_t *v = tri_kv_find(kv, n, "v");
        if (!k || !v || v->is_str) { ack(d, cmd, &c, "ARGS"); return; }
        if (ct->armed || ct->calibrating || ct->fault) { ack(d, cmd, &c, "STATE"); return; }
        tri_cfg_t t = d->cfg;
        int r = tri_cfg_set(&t, k, v->i);
        if (r == -1) { ack(d, cmd, &c, "UNKNOWN_KEY"); return; }
        if (r == -2) { ack(d, cmd, &c, "RANGE"); return; }
        int vr = tri_cfg_validate(&t);
        if (vr) { ack(d, cmd, &c, tri_cfg_errname(vr)); return; }       /* cross-field check; cfg untouched */
        d->cfg = t; cfg_changed(d, k); ack(d, cmd, &c, NULL);
    } else if (IS("CFG_GET")) {
        KEYS("c seq k");
        const char *k = gets(&c, "k"); int32_t val;
        if (!k || tri_cfg_get(&d->cfg, k, &val)) { ack(d, cmd, &c, "UNKNOWN_KEY"); return; }
        emit(d, "{\"t\":\"cfg\",\"k\":\"%s\",\"v\":%ld}", k, (long)val);
    } else if (IS("CFG_DUMP")) {
        KEYS("c seq"); cfg_dump(d);
    } else if (IS("CFG_SAVE")) {
        KEYS("c seq"); NEEDSEQ();
        if (ct->armed || ct->calibrating) { ack(d, cmd, &c, "STATE"); return; }
        if (!d->save) { ack(d, cmd, &c, "NO_STORAGE"); return; }
        ack(d, cmd, &c, d->save(&d->cfg, d->save_u) ? "SAVE_FAILED" : NULL);
    } else if (IS("CFG_DEFAULT")) {
        KEYS("c seq"); NEEDSEQ();
        if (ct->armed || ct->calibrating || ct->fault) { ack(d, cmd, &c, "STATE"); return; }
        tri_cfg_defaults(&d->cfg);
        tri_filt_init(&d->filt, d->cfg.med_n, d->cfg.ema_a); tri_cal_reset(&d->cal);
        ack(d, cmd, &c, NULL);                         /* RAM only; CFG_SAVE persists */
    } else {
        err_line(d, now, "UNKNOWN_CMD");
    }
    #undef IS
    #undef KEYS
    #undef NEEDSEQ
}

static void handle_line(tri_dev_t *d, const char *line, size_t len, uint64_t now)
{
    tri_kv_t kv[TRI_KV_MAX];
    int n = tri_parse_obj(line, len, kv, TRI_KV_MAX);
    if (n < 0) { err_line(d, now, n == TRI_P_ERR_TOOMANY ? "TOO_MANY_KEYS" : (n == TRI_P_ERR_DUP ? "DUP_KEY" : "PARSE")); return; }
    dispatch(d, kv, n, now);
}

void tri_dev_rx(tri_dev_t *d, const uint8_t *data, size_t n, uint64_t now)
{
    for (size_t i = 0; i < n; i++) {
        char ch = (char)data[i];
        if (ch == '\n') {
            if (d->rx_over) { d->n_ovf++; err_line(d, now, "OVERSIZE"); }
            else if (d->rxn > 0) { d->rx[d->rxn] = 0; handle_line(d, d->rx, d->rxn, now); }
            d->rxn = 0; d->rx_over = false;
        } else if (d->rx_over) {
            /* discard until newline */
        } else if (d->rxn < TRI_LINE_MAX) {
            d->rx[d->rxn++] = ch;
        } else { d->rx_over = true; d->rxn = 0; }
    }
}
