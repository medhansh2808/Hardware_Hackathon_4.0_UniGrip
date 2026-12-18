/* TriSense - deterministic local grasp controller (no laptop dependency).
 * One normalized grip request 0..1000 (open->closed); tactile limit latch;
 * watchdog; fault handling. Pure logic, stepped at ~100 Hz. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include "tri_cfg.h"

typedef enum {
    TRI_ST_DISARMED = 0, TRI_ST_CALIBRATING, TRI_ST_READY, TRI_ST_CLOSING,
    TRI_ST_TACTILE_LIMIT, TRI_ST_HOLD, TRI_ST_OPENING, TRI_ST_FAULT
} tri_state_t;

typedef enum { TRI_F_NONE = 0, TRI_F_SENSOR_STALE, TRI_F_SENSOR_INVALID, TRI_F_MAX_CLOSE_TIME, TRI_F_ENDSTOP, TRI_F_NO_CONTACT } tri_fault_t;
typedef enum { TRI_STOP_NONE = 0, TRI_STOP_USER, TRI_STOP_COMMS, TRI_STOP_NOEN,
               TRI_STOP_ARMED, TRI_STOP_RELEASED, TRI_STOP_HELLO } tri_stop_t;

typedef struct {
    uint64_t now_us, sample_us;
    bool     sample_ok;       /* fresh, plausible sample this tick */
    bool     sample_stale;    /* sensor stale beyond stale_ms      */
    bool     sample_bad;      /* implausible/saturated/stuck >= fault_n */
    bool     cal_valid;
    int32_t  comp;            /* filtered delta toward compression, counts */
    int32_t  thr, rel;        /* effective limit / release, counts */
} tri_in_t;

typedef struct {
    tri_state_t state; tri_fault_t fault; tri_stop_t stop_reason;
    bool endstop; /* normally closed switch opened */
    bool armed, bench, calibrating, active, limit, releasing, need_en_low, pwm_on;
    int64_t g_q, w_q;                 /* commanded position, units * 1024 */
    int32_t g_req, w_req; bool en_req;
    uint32_t set_seq; bool seq_valid; bool have_set;
    uint64_t last_hb_us, last_set_us;
    int32_t g_at_limit; int on_cnt, off_cnt;
    uint64_t cap_since_us, closing_since_us, last_us;
    /* one-tick events */
    bool ev_limit, ev_unlimit; uint64_t ev_us, ev_sample_us; int32_t ev_comp;
    uint32_t n_limit;
} tri_ctrl_t;

#define TRI_G(c) ((int32_t)((c)->g_q >> 10))
#define TRI_W(c) ((int32_t)((c)->w_q >> 10))

const char *tri_state_name(tri_state_t s);
const char *tri_fault_name(tri_fault_t f);
const char *tri_stop_name(tri_stop_t s);

void tri_ctrl_init(tri_ctrl_t *c);
void tri_ctrl_set_calibrating(tri_ctrl_t *c, bool on);
/* command functions: return NULL on success or a short error string */
const char *tri_ctrl_arm(tri_ctrl_t *c, const tri_cfg_t *cfg, const tri_in_t *in, bool bench);
void        tri_ctrl_disarm(tri_ctrl_t *c);
void        tri_ctrl_stop(tri_ctrl_t *c, tri_stop_t why);
const char *tri_ctrl_release(tri_ctrl_t *c);
const char *tri_ctrl_fault_reset(tri_ctrl_t *c);
void        tri_ctrl_hello(tri_ctrl_t *c);               /* new host session */
void        tri_ctrl_heartbeat(tri_ctrl_t *c, uint64_t now_us);
/* returns 0 accepted, 1 dropped as stale/duplicate seq */
int         tri_ctrl_set(tri_ctrl_t *c, uint64_t now_us, uint32_t seq, int32_t g, int32_t w, bool en);
void        tri_ctrl_step(tri_ctrl_t *c, const tri_cfg_t *cfg, const tri_in_t *in);
