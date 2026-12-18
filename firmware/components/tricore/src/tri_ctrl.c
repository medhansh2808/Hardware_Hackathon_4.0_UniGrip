#include "tri_ctrl.h"
#include <string.h>

#define DEADBAND_UNITS 5

const char *tri_state_name(tri_state_t s)
{
    static const char *n[] = { "DISARMED", "CALIBRATING", "READY", "CLOSING",
                               "TACTILE_LIMIT", "HOLD", "OPENING", "FAULT" };
    return (unsigned)s < 8 ? n[s] : "?";
}
const char *tri_fault_name(tri_fault_t f)
{
    static const char *n[] = { "NONE", "SENSOR_STALE", "SENSOR_INVALID", "MAX_CLOSE_TIME", "ENDSTOP", "NO_CONTACT" };
    return (unsigned)f < 6 ? n[f] : "?";
}
const char *tri_stop_name(tri_stop_t s)
{
    static const char *n[] = { "NONE", "USER", "COMMS", "NO_ENABLE", "ARMED", "RELEASED", "HELLO" };
    return (unsigned)s < 7 ? n[s] : "?";
}

static int32_t clampi(int32_t v, int32_t lo, int32_t hi) { return v < lo ? lo : (v > hi ? hi : v); }

void tri_ctrl_init(tri_ctrl_t *c)
{
    memset(c, 0, sizeof(*c));
    c->state = TRI_ST_DISARMED;
    c->w_req = 500;
}

void tri_ctrl_set_calibrating(tri_ctrl_t *c, bool on)
{
    c->calibrating = on;
    if (!c->armed) c->state = on ? TRI_ST_CALIBRATING : TRI_ST_DISARMED;   /* acks report the new state at once */
}

const char *tri_ctrl_arm(tri_ctrl_t *c, const tri_cfg_t *cfg, const tri_in_t *in, bool bench)
{
    if (c->endstop) return "ENDSTOP";
    if (c->armed || c->calibrating) return "STATE";
    if (c->fault != TRI_F_NONE) return "FAULT";
    if (!bench) {
        if (!in->cal_valid) return "NO_CAL";
        if (!in->sample_ok || in->sample_stale || in->sample_bad) return "SENSOR";
    }
    c->armed = true; c->bench = bench; c->pwm_on = true;
    /* No position feedback exists: assume gripper physically OPEN and wrist at
     * mid-window when armed. Document: arm only in that pose. */
    c->g_q = 0;
    c->w_q = (int64_t)((cfg->w_lo + cfg->w_hi) / 2) << 10;
    c->g_req = 0; c->w_req = (cfg->w_lo + cfg->w_hi) / 2;
    c->active = false; c->limit = false; c->releasing = false;
    c->need_en_low = true; c->stop_reason = TRI_STOP_ARMED;
    c->on_cnt = c->off_cnt = 0; c->closing_since_us = 0;
    c->cap_since_us = 0; c->last_us = 0;
    c->state = TRI_ST_READY;
    return NULL;
}

void tri_ctrl_disarm(tri_ctrl_t *c)
{
    /* DISARM ceases PWM (servo goes limp: an object may drop) and clears any
     * fault latch, because nothing is energised any more. */
    c->armed = false; c->pwm_on = false; c->active = false; c->limit = false;
    c->releasing = false; c->bench = false; c->need_en_low = true;
    c->fault = TRI_F_NONE; c->stop_reason = TRI_STOP_USER; c->closing_since_us = 0;
    c->state = c->calibrating ? TRI_ST_CALIBRATING : TRI_ST_DISARMED;
}

void tri_ctrl_stop(tri_ctrl_t *c, tri_stop_t why)
{
    if (!c->armed) return;
    c->active = false; c->releasing = false; c->need_en_low = true;
    c->stop_reason = why; c->closing_since_us = 0;
}

const char *tri_ctrl_release(tri_ctrl_t *c)
{
    if (!c->armed) return "STATE";
    c->g_req = 0; c->releasing = true; c->active = false; c->need_en_low = true;
    return NULL;
}

const char *tri_ctrl_fault_reset(tri_ctrl_t *c)
{
    if (c->fault == TRI_F_NONE) return NULL;
    /* Never resumes motion: drops to DISARMED (PWM off). Re-calibrate/ARM again. */
    tri_ctrl_disarm(c);
    return NULL;
}

void tri_ctrl_hello(tri_ctrl_t *c)
{
    c->seq_valid = false; c->have_set = false;
    tri_ctrl_stop(c, TRI_STOP_HELLO);
}

void tri_ctrl_heartbeat(tri_ctrl_t *c, uint64_t now_us) { c->last_hb_us = now_us; }

int tri_ctrl_set(tri_ctrl_t *c, uint64_t now_us, uint32_t seq, int32_t g, int32_t w, bool en)
{
    if (c->seq_valid && (int32_t)(seq - c->set_seq) <= 0) return 1;       /* stale/duplicate: latest wins */
    c->seq_valid = true; c->set_seq = seq; c->have_set = true;
    c->g_req = g; c->w_req = w; c->en_req = en;
    c->last_hb_us = now_us; c->last_set_us = now_us;
    if (!en) {
        c->need_en_low = false;                              /* deadman released: next en=1 is a fresh activation */
        if (c->active) { c->active = false; c->stop_reason = TRI_STOP_NOEN; }
    } else if (c->armed && !c->active && !c->need_en_low && !c->releasing
               && c->fault == TRI_F_NONE) {
        c->active = true; c->stop_reason = TRI_STOP_NONE;
    }
    return 0;
}

static void raise_fault(tri_ctrl_t *c, tri_fault_t f)
{
    if (c->fault != TRI_F_NONE) return;
    c->fault = f; c->active = false; c->need_en_low = true;
    c->closing_since_us = 0;
}

void tri_ctrl_step(tri_ctrl_t *c, const tri_cfg_t *cfg, const tri_in_t *in)
{
    uint64_t now = in->now_us;
    int64_t dt = c->last_us ? (int64_t)(now - c->last_us) : 0;
    c->last_us = now;
    if (dt < 0) dt = 0;
    if (dt > 50000) dt = 50000;
    c->ev_limit = c->ev_unlimit = false;

    if (!c->armed) {
        c->pwm_on = false;
        c->state = c->calibrating ? TRI_ST_CALIBRATING : TRI_ST_DISARMED;
        return;
    }

    /* ---- supervision --------------------------------------------------- */
    if (c->endstop) raise_fault(c, TRI_F_ENDSTOP);
    if (!c->bench) {
        if (in->sample_stale) raise_fault(c, TRI_F_SENSOR_STALE);
        else if (in->sample_bad) raise_fault(c, TRI_F_SENSOR_INVALID);
    }
    if (c->active && (now - c->last_set_us) > (uint64_t)cfg->wd_ms * 1000u) {
        c->active = false; c->need_en_low = true; c->stop_reason = TRI_STOP_COMMS;   /* freeze, no queued moves */
        c->closing_since_us = 0;
    }

    /* ---- tactile limit (normal mode only; bench has NO tactile protection) */
    bool block_close = false;
    if (!c->bench) {
        if (!in->sample_ok || !in->cal_valid) {
            block_close = true;                              /* cannot evaluate: do not close further */
        } else if (!c->limit) {
            if (in->comp >= in->thr) {
                block_close = true; /* pause during confirmation */
                if (++c->on_cnt >= cfg->lim_on_n) {
                    c->limit = true; c->on_cnt = 0; c->off_cnt = 0;
                    c->g_at_limit = TRI_G(c);
                    c->g_q -= (int64_t)cfg->lim_backoff << 10;
                    if (c->g_q < 0) c->g_q = 0;
                    c->ev_limit = true; c->ev_us = now; c->ev_sample_us = in->sample_us;
                    c->ev_comp = in->comp; c->n_limit++;
                }
            } else c->on_cnt = 0;
        } else {
            if (in->comp <= in->rel && (c->releasing || (c->active && c->g_req < c->g_at_limit) ||
                    (c->g_q == 0 && c->g_req == 0)) &&
                (c->g_q == 0 || TRI_G(c) <= c->g_at_limit - cfg->lim_margin)) {
                if (++c->off_cnt >= cfg->lim_off_n) { c->limit = false; c->off_cnt = 0; c->ev_unlimit = true; }
            } else c->off_cnt = 0;
        }
    }

    /* ---- grip target + slew ------------------------------------------- */
    int64_t g_t = c->g_q;
    int32_t g_t_units = TRI_G(c);
    if (c->releasing) { g_t = 0; g_t_units = 0; }
    else if (c->active && c->fault == TRI_F_NONE) {
        g_t_units = clampi(c->g_req, 0, cfg->g_max);
        g_t = (int64_t)g_t_units << 10;
    }
    int64_t step_c = (int64_t)cfg->g_close_rate * dt * 1024 / 1000000;
    int64_t step_o = (int64_t)cfg->g_open_rate * dt * 1024 / 1000000;
    if (g_t > c->g_q) {
        if (!c->limit && !block_close && c->fault == TRI_F_NONE)
            c->g_q = (g_t - c->g_q > step_c) ? c->g_q + step_c : g_t;
    } else if (g_t < c->g_q) {
        c->g_q = (c->g_q - g_t > step_o) ? c->g_q - step_o : g_t;       /* opening is always allowed */
    }

    /* Reaching the configured close boundary cannot establish a grasp.
     * Give the filter 150ms at the boundary, without any extra closure. */
    if (!c->bench && cfg->g_enable && !c->limit && !c->releasing &&
        c->fault == TRI_F_NONE && TRI_G(c) >= cfg->g_max) {
        if (!c->cap_since_us) c->cap_since_us = now;
        if (now - c->cap_since_us >= 150000u) raise_fault(c, TRI_F_NO_CONTACT);
    } else c->cap_since_us = 0;

    /* ---- wrist (tracked separately, never during FAULT/stop) ------------ */
    if (c->active && !c->releasing && !c->cap_since_us && c->fault == TRI_F_NONE &&
        (c->bench || (in->sample_ok && in->cal_valid && (!c->limit || in->comp > in->rel)))) {
        int64_t w_t = (int64_t)clampi(c->w_req, cfg->w_lo, cfg->w_hi) << 10;
        int64_t ws = (int64_t)cfg->w_rate * dt * 1024 / 1000000;
        if (w_t > c->w_q) c->w_q = (w_t - c->w_q > ws) ? c->w_q + ws : w_t;
        else if (w_t < c->w_q) c->w_q = (c->w_q - w_t > ws) ? c->w_q - ws : w_t;
    }

    /* ---- release completion -------------------------------------------- */
    if (c->releasing && c->g_q == 0) {
        c->releasing = false; c->active = false; c->need_en_low = true;
        c->stop_reason = TRI_STOP_RELEASED;
    }

    /* ---- state classification ------------------------------------------ */
    int32_t diff = g_t_units - TRI_G(c);
    if (c->fault != TRI_F_NONE)      c->state = TRI_ST_FAULT;
    else if (c->releasing)           c->state = TRI_ST_OPENING;
    else if (!c->active)             c->state = c->limit ? TRI_ST_TACTILE_LIMIT : TRI_ST_READY;
    else if (diff < -DEADBAND_UNITS) c->state = TRI_ST_OPENING;
    else if (c->limit)               c->state = TRI_ST_TACTILE_LIMIT;
    else if (diff > DEADBAND_UNITS)  c->state = TRI_ST_CLOSING;
    else                             c->state = TRI_ST_HOLD;

    /* ---- max continuous closing time ------------------------------------ */
    if (c->state == TRI_ST_CLOSING) {
        if (c->closing_since_us == 0) c->closing_since_us = now ? now : 1;
        else if ((now - c->closing_since_us) > (uint64_t)cfg->max_close_ms * 1000u) {
            raise_fault(c, TRI_F_MAX_CLOSE_TIME); c->state = TRI_ST_FAULT;
        }
    } else c->closing_since_us = 0;
}
