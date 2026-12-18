/* Host tests for the TriSense firmware core: sensor model + closed loop. */
#include "tri_dev.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>

static char  g_out[1 << 20]; static size_t g_on;
static FILE *g_dump;
static int   g_fail, g_pass;
#define CHECK(c, ...) do { if (c) g_pass++; else { g_fail++; printf("  FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static void out_fn(const char *l, size_t n, void *u)
{
    (void)u;
    if (g_on + n < sizeof(g_out) - 1) { memcpy(g_out + g_on, l, n); g_on += n; g_out[g_on] = 0; }
    if (g_dump) fwrite(l, 1, n, g_dump);
}
static void clr(void) { g_on = 0; g_out[0] = 0; }
static bool has(const char *s) { return strstr(g_out, s) != NULL; }

static uint32_t lcg = 12345;
static int rnd(int amp) { lcg = lcg * 1664525u + 1013904223u; return (int)((lcg >> 16) % (uint32_t)(2 * amp + 1)) - amp; }

typedef struct { tri_dev_t d; uint64_t t; uint32_t seq; int32_t sig; int noise; bool fail_reads; bool force_raw; uint32_t forced; } sim_t;
static sim_t S;

static void sim_init(const tri_cfg_t *cfg)
{
    memset(&S, 0, sizeof(S));
    tri_dev_init(&S.d, cfg, out_fn, NULL);
    S.t = 1000000; S.sig = 50000; S.noise = 4; clr();
}
static void send(const char *json)
{
    char b[512]; snprintf(b, sizeof(b), "%s\n", json);
    tri_dev_rx(&S.d, (const uint8_t *)b, strlen(b), S.t);
}
static void sendf(const char *fmt, ...)
{
    char b[300]; va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof(b), fmt, ap); va_end(ap); send(b);
}
#define SEQ() (++S.seq)
static void cmd(const char *c) { sendf("{\"c\":\"%s\",\"seq\":%u}", c, SEQ()); }
static void cfg_set(const char *k, int v) { sendf("{\"c\":\"CFG\",\"seq\":%u,\"k\":\"%s\",\"v\":%d}", SEQ(), k, v); }
static void set(int g, int w, int en) { sendf("{\"c\":\"SET\",\"seq\":%u,\"g\":%d,\"w\":%d,\"en\":%d}", SEQ(), g, w, en); }

/* one 10 ms control tick; contact model hook may adjust S.sig from the commanded grip */
typedef void (*plant_fn)(void);
static plant_fn g_plant;
static void tick(void)
{
    if (g_plant) g_plant();
    S.t += 10000;
    uint32_t raw = S.force_raw ? S.forced : (uint32_t)(S.sig + rnd(S.noise));
    tri_dev_sample(&S.d, S.t, !S.fail_reads, raw);
    tri_dev_tick(&S.d, S.t);
    tri_dev_pwm_done(&S.d, S.t + 150);
}
static void run_ms(int ms) { for (int i = 0; i < ms / 10; i++) tick(); }
static void ramp_to(int32_t target, int ms)
{
    int n = ms / 10; int32_t s0 = S.sig;
    for (int i = 1; i <= n; i++) { S.sig = s0 + (int32_t)((int64_t)(target - s0) * i / n); tick(); }
}

/* full calibration; dir=+1 count rises on compression; returns true if accepted */
static bool calibrate(int base, int dir, int amp, int ncaps)
{
    S.sig = base; clr();
    cmd("CAL_START"); cmd("CAL_REST"); sendf("{\"c\":\"CAL_REST\",\"seq\":%u,\"n\":200}", SEQ());
    run_ms(2600);
    if (!has("\"ph\":\"rest\",\"ok\":1")) return false;
    for (int i = 0; i < ncaps; i++) {
        cmd("CAL_PRESS"); ramp_to(base + dir * amp, 300); run_ms(600); ramp_to(base, 300); run_ms(300);
        cmd("CAL_PRESS_END");
    }
    clr(); cmd("CAL_ACCEPT");
    return has("\"ph\":\"accept\",\"ok\":1");
}

static void hold(int g, int w, int en, int ms)
{
    for (int i = 0; i < ms / 50; i++) { set(g, w, en); run_ms(50); }
}

static void arm_normal(void)
{
    clr(); sendf("{\"c\":\"ARM\",\"seq\":%u,\"mode\":\"normal\"}", SEQ());
}

/* ---- contact plant: gripper touches object when commanded grip >= 300 ---- */
static int g_contact_at = 300, g_dir = 1, g_amp = 400, g_base = 50000;
static void plant_contact(void)
{
    S.sig = g_base + ((TRI_G(&S.d.ctrl) >= g_contact_at) ? g_dir * g_amp : 0);
}

/* ======================================================================= */
static void test_parser(void)
{
    printf("parser/protocol robustness\n");
    sim_init(NULL);
    tri_kv_t kv[8]; int n;
    const char *okj = "{\"c\":\"SET\",\"g\":-5,\"s\":\"ab\"}"; n = tri_parse_obj(okj, strlen(okj), kv, 8); CHECK(n == 3 && kv[1].i == -5 && kv[2].is_str, "valid parse n=%d", n);
    const char *bad[] = { "nonsense", "{", "{\"c\":}", "{\"c\":\"x\\n\"}", "{\"c\":1.5}", "{\"c\":1,}", "{\"a\":1 \"b\":2}",
                          "{\"c\":12345678901}", "{\"C\":1}", "{\"c\":1}{", "[1,2]", "{\"abcdefghi\":1}" };
    for (size_t i = 0; i < sizeof(bad) / sizeof(bad[0]); i++) CHECK(tri_parse_obj(bad[i], strlen(bad[i]), kv, 8) < 0, "should reject: %s", bad[i]);
    CHECK(tri_parse_obj("{\"a\":1,\"a\":2}", 14, kv, 8) == TRI_P_ERR_DUP, "dup key");
    clr(); send("{\"c\":\"NOPE\"}");           CHECK(has("UNKNOWN_CMD"), "unknown cmd");
    clr(); S.t += 100000; send("{\"c\":\"SET\",\"seq\":1,\"g\":5000,\"w\":0,\"en\":1}"); CHECK(has("SET_ARGS"), "range check on SET");
    clr(); S.t += 100000; send("{\"c\":\"STOP\",\"bogus\":1}"); CHECK(has("BAD_KEY"), "unknown key rejected");
    char big[400]; memset(big, 'a', sizeof(big)); big[0] = '{'; big[399] = 0;
    clr(); S.t += 100000; tri_dev_rx(&S.d, (const uint8_t *)big, 399, S.t); send("");   /* newline ends oversize line */
    CHECK(has("OVERSIZE") && S.d.n_ovf == 1, "oversize discarded");
    clr(); S.t += 100000; send("{\"c\":\"STATUS\"}"); CHECK(has("\"t\":\"status\""), "parser recovers after oversize");
    clr(); send("{\"c\":\"ARM\"}"); CHECK(has("SEQ_REQUIRED"), "ARM requires seq");
}

static void test_cfg(void)
{
    printf("configuration\n");
    sim_init(NULL);
    clr(); cfg_set("g_close_us", 3000); CHECK(has("\"err\":\"RANGE\""), "absolute pulse clamp");
    clr(); cfg_set("g_close_us", 1505); CHECK(has("SERVO_SPAN"), "degenerate travel rejected");
    clr(); cfg_set("med_n", 4); CHECK(has("MED_ODD"), "median must be odd");
    clr(); cfg_set("rel_pm", 800); CHECK(has("HYSTERESIS"), "hysteresis must be positive");
    clr(); cfg_set("nonexistent", 1); CHECK(has("UNKNOWN_KEY"), "unknown cfg key");
    clr(); cfg_set("g_close_us", 1700); CHECK(has("\"ok\":1"), "valid cfg accepted");
    int32_t v; tri_cfg_get(&S.d.cfg, "g_close_us", &v); CHECK(v == 1700, "cfg applied");
    clr(); cmd("ARM"); sendf("{\"c\":\"ARM\",\"seq\":%u,\"mode\":\"bench\"}", SEQ());
    clr(); cfg_set("g_close_us", 1800); CHECK(has("\"err\":\"STATE\""), "no CFG while armed");
    tri_dev_t *d = &S.d; CHECK(d->ctrl.armed, "bench armed");
}

static void test_arm_and_bench(void)
{
    printf("arming, bench mode, outputs\n");
    tri_cfg_t c; tri_cfg_defaults(&c); c.g_open_us = 1900; c.g_close_us = 1100;   /* inverted direction */
    c.g_close_rate = 500; sim_init(&c);
    run_ms(200);
    CHECK(!S.d.ctrl.pwm_on, "no PWM at boot");
    arm_normal(); CHECK(has("NO_CAL"), "normal ARM refused without calibration");
    CHECK(!S.d.ctrl.armed && !S.d.ctrl.pwm_on, "still disarmed");
    clr(); sendf("{\"c\":\"ARM\",\"seq\":%u,\"mode\":\"bench\"}", SEQ());
    CHECK(has("\"ok\":1") && S.d.ctrl.pwm_on, "bench ARM ok");
    hold(800, 500, 1, 100);
    CHECK(!S.d.ctrl.active, "enable ignored: ARM needs fresh en=0 first");
    hold(800, 500, 0, 100); hold(800, 500, 1, 2000);
    CHECK(S.d.ctrl.active && TRI_G(&S.d.ctrl) == 800, "bench closes to request, g=%d", TRI_G(&S.d.ctrl));
    tri_outputs_t o; tri_dev_outputs(&S.d, &o);
    CHECK(o.g_us == 1900 + (1100 - 1900) * 800 / 1000, "inverted direction mapping us=%d", o.g_us);
    CHECK(o.g_on && !o.w_on, "wrist axis disabled by default (one axis at a time)");
    clr(); hold(800, 500, 1, 100);
    cmd("STATUS"); CHECK(has("\"bench\":1"), "status reports bench");
    CHECK(has("\"prot\":0"), "telemetry flags NO tactile protection in bench");
    cmd("DISARM"); tick(); tri_dev_outputs(&S.d, &o); CHECK(!o.pwm_on && S.d.ctrl.state == TRI_ST_DISARMED, "DISARM stops PWM");
}

static void test_calibration(void)
{
    printf("calibration accept/reject\n");
    sim_init(NULL); S.noise = 4;
    CHECK(calibrate(50000, +1, 400, 3), "rising-count calibration accepted");
    CHECK(S.d.cal.sign == 1 && S.d.cal.thr > 0 && S.d.cal.rel > 0 && S.d.cal.rel < S.d.cal.thr, "thr=%d rel=%d", S.d.cal.thr, S.d.cal.rel);
    CHECK(S.d.cal.valid_lo < 50000 && S.d.cal.valid_hi > 50400, "valid bounds bracket signal");
    printf("    rest dev=%d sigma=%.1f span=%d thr=%d rel=%d\n", S.d.cal.rest_dev, S.d.cal.sigma_x10 / 10.0, S.d.cal.span, S.d.cal.thr, S.d.cal.rel);

    sim_init(NULL); CHECK(calibrate(50000, -1, 400, 3) && S.d.cal.sign == -1, "falling-count direction detected");

    sim_init(NULL); S.noise = 300;                                   /* 0.6% of 50000 *peak*... but >2% dev needs more */
    S.noise = 1800;
    CHECK(!calibrate(50000, 1, 400, 3) && has("NOISY_REST"), "noisy rest rejected");

    sim_init(NULL); S.noise = 30;
    CHECK(!calibrate(50000, 1, 60, 3) && has("OVERLAPS_REST_NOISE"), "compression indistinguishable from noise rejected");

    sim_init(NULL); CHECK(!calibrate(50000, 1, 400, 2) && has("TOO_FEW_CAPTURES"), "needs >=3 captures");

    sim_init(NULL);                                                  /* inconsistent direction between captures */
    S.sig = 50000; cmd("CAL_START"); sendf("{\"c\":\"CAL_REST\",\"seq\":%u,\"n\":200}", SEQ()); run_ms(2600);
    for (int i = 0; i < 3; i++) {
        int dir = (i == 1) ? -1 : 1;
        cmd("CAL_PRESS"); ramp_to(50000 + dir * 400, 300); run_ms(600); ramp_to(50000, 300); run_ms(300); cmd("CAL_PRESS_END");
    }
    clr(); cmd("CAL_ACCEPT"); CHECK(has("DIRECTION_INCONSISTENT"), "mixed directions rejected");

    sim_init(NULL); S.sig = 50000; cmd("CAL_START"); sendf("{\"c\":\"CAL_REST\",\"seq\":%u,\"n\":200}", SEQ()); run_ms(2600);
    clr(); cmd("CAL_PRESS"); ramp_to(50400, 100); ramp_to(50000, 100); run_ms(200); cmd("CAL_PRESS_END");
    CHECK(has("CAPTURE_SHORT"), "brief tap not accepted as a held compression");

    sim_init(NULL); CHECK(calibrate(50000, 1, 400, 3), "cal ok");
    clr(); cmd("CAL_START"); CHECK(!S.d.cal.valid, "restarting calibration invalidates the old one");
}

static void closed_loop_setup(void)
{
    sim_init(NULL); S.noise = 4; g_base = 50000; g_dir = 1; g_amp = 400; g_contact_at = 300; g_plant = NULL;
    cfg_set("g_close_rate", 250);
    CHECK(calibrate(50000, 1, 400, 3), "closed-loop cal");
    S.sig = 50000; run_ms(200);
    arm_normal(); CHECK(has("\"ok\":1"), "normal ARM after calibration");
}
static void activate(int g, int w)
{
    set(g, w, 0); run_ms(20); set(g, w, 1); run_ms(10);
}

static void test_tactile_limit(void)
{
    printf("tactile limit latch / hysteresis / release\n");
    closed_loop_setup();
    g_plant = plant_contact; clr();
    activate(1000, 500);
    for (int i = 0; i < 150; i++) { set(1000, 500, 1); run_ms(10); }
    int g = TRI_G(&S.d.ctrl);
    CHECK(S.d.ctrl.limit && S.d.ctrl.state == TRI_ST_TACTILE_LIMIT, "limit latched, state=%s", tri_state_name(S.d.ctrl.state));
    CHECK(g >= 300 && g <= 330, "closure stopped just past contact g=%d (contact at 300)", g);
    CHECK(has("\"e\":\"LIMIT\"") && has("\"lat_us\":"), "LIMIT event with firmware latency logged");
    for (int i = 0; i < 200; i++) { set(1000, 500, 1); run_ms(10); }
    CHECK(TRI_G(&S.d.ctrl) == g, "no creep while requested closed: g=%d", TRI_G(&S.d.ctrl));
    /* try to open a little (less than margin): stays latched */
    for (int i = 0; i < 20; i++) { set(g - 40, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.limit, "latched until opened by margin");
    /* open fully: contact disappears (plant), latch clears after debounce */
    for (int i = 0; i < 200; i++) { set(0, 500, 1); run_ms(10); }
    CHECK(!S.d.ctrl.limit && TRI_G(&S.d.ctrl) == 0, "limit released after intentional open, g=%d lim=%d", TRI_G(&S.d.ctrl), S.d.ctrl.limit);
    CHECK(has("LIMIT_CLEARED"), "release event");
    for (int i = 0; i < 150; i++) { set(1000, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.limit, "re-latches on second grasp");
    /* object removed while holding limit: hysteresis, still need an open command */
    g_plant = NULL; S.sig = 50000; run_ms(300); set(1000, 500, 1);
    CHECK(S.d.ctrl.limit && S.d.ctrl.state == TRI_ST_TACTILE_LIMIT, "does not auto-resume closing when signal vanishes");
    g_plant = NULL;
}

static void test_watchdog_and_stop(void)
{
    printf("watchdog, STOP, fresh activation, RELEASE\n");
    closed_loop_setup(); g_plant = NULL; S.sig = 50000;
    activate(200, 500); for (int i = 0; i < 40; i++) { set(200, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.active && TRI_G(&S.d.ctrl) > 50, "tracking");
    int g0 = TRI_G(&S.d.ctrl);
    run_ms(500);                                                      /* host goes silent */
    CHECK(!S.d.ctrl.active && S.d.ctrl.stop_reason == TRI_STOP_COMMS, "watchdog stops: %s", tri_stop_name(S.d.ctrl.stop_reason));
    int g1 = TRI_G(&S.d.ctrl);
    run_ms(500); CHECK(TRI_G(&S.d.ctrl) == g1 && g1 >= g0 && g1 <= 200, "position frozen after comms loss (g=%d)", g1);
    set(900, 500, 1); run_ms(300);
    CHECK(!S.d.ctrl.active && TRI_G(&S.d.ctrl) == g1, "stale en=1 does not resume motion (needs fresh activation)");
    set(900, 500, 0); run_ms(20); set(900, 500, 1); run_ms(50);
    CHECK(S.d.ctrl.active, "en low->high re-activates");
    for (int i = 0; i < 20; i++) { set(900, 500, 1); run_ms(10); }
    clr(); cmd("STOP"); run_ms(10); int g2 = TRI_G(&S.d.ctrl);
    CHECK(has("\"c\":\"STOP\"") && !S.d.ctrl.active, "STOP acknowledged");
    for (int i = 0; i < 10; i++) { set(900, 500, 1); run_ms(10); }
    CHECK(TRI_G(&S.d.ctrl) == g2, "frozen after STOP even while host keeps sending en=1");
    /* ping is a heartbeat, never permission */
    cmd("RELEASE"); run_ms(2000);
    CHECK(TRI_G(&S.d.ctrl) == 0 && S.d.ctrl.state == TRI_ST_READY, "RELEASE opens fully, state=%s g=%d", tri_state_name(S.d.ctrl.state), TRI_G(&S.d.ctrl));
    /* stale / duplicate sequence ids ignored */
    sendf("{\"c\":\"SET\",\"seq\":%u,\"g\":10,\"w\":500,\"en\":0}", S.seq + 50); uint32_t before = S.d.n_badseq;
    sendf("{\"c\":\"SET\",\"seq\":%u,\"g\":900,\"w\":500,\"en\":1}", S.seq + 10);
    CHECK(S.d.n_badseq == before + 1 && S.d.ctrl.g_req == 10, "out-of-order SET dropped (latest wins)");
    cmd("HELLO"); S.t += 1000;
    sendf("{\"c\":\"SET\",\"seq\":1,\"g\":0,\"w\":500,\"en\":0}"); CHECK(S.d.ctrl.set_seq == 1, "HELLO resets sequence tracking");
}

static void test_sensor_faults(void)
{
    printf("sensor faults\n");
    closed_loop_setup(); g_plant = NULL; S.sig = 50000;
    activate(150, 500); for (int i = 0; i < 40; i++) { set(1000, 500, 1); run_ms(10); }
    int g = TRI_G(&S.d.ctrl);
    S.fail_reads = true;
    for (int i = 0; i < 6; i++) { set(1000, 500, 1); run_ms(10); }
    CHECK(TRI_G(&S.d.ctrl) <= g + 8, "closing blocked immediately when samples stop (g %d -> %d)", g, TRI_G(&S.d.ctrl));
    for (int i = 0; i < 20; i++) { set(1000, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.state == TRI_ST_FAULT && S.d.ctrl.fault == TRI_F_SENSOR_STALE, "stale sensor -> FAULT (%s)", tri_fault_name(S.d.ctrl.fault));
    int gf = TRI_G(&S.d.ctrl);
    for (int i = 0; i < 30; i++) { set(1000, 800, 1); run_ms(10); }
    CHECK(TRI_G(&S.d.ctrl) == gf && TRI_W(&S.d.ctrl) == 500, "no closure/wrist motion in FAULT");
    S.fail_reads = false; run_ms(100);
    CHECK(S.d.ctrl.state == TRI_ST_FAULT, "fault is latched, no auto-resume");
    cmd("RELEASE"); run_ms(2500); CHECK(TRI_G(&S.d.ctrl) == 0 && S.d.ctrl.fault, "controlled release still possible in FAULT");
    cmd("FAULT_RESET"); tick(); CHECK(S.d.ctrl.state == TRI_ST_DISARMED && !S.d.ctrl.pwm_on, "FAULT_RESET -> DISARMED, PWM off");

    closed_loop_setup(); g_plant = NULL; S.sig = 50000; activate(100, 500);
    S.force_raw = true; S.forced = 0; for (int i = 0; i < 12; i++) { set(100, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.fault == TRI_F_SENSOR_INVALID, "saturated/zero reading -> SENSOR_INVALID (%s)", tri_fault_name(S.d.ctrl.fault));
    S.force_raw = false;

    closed_loop_setup(); g_plant = NULL; S.sig = 50000; activate(100, 500);
    S.sig = 90000; for (int i = 0; i < 12; i++) { set(100, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.fault == TRI_F_SENSOR_INVALID, "implausible jump outside calibrated bounds -> SENSOR_INVALID");
}

static void test_max_close_time(void)
{
    printf("max approach time\n");
    tri_cfg_t c; tri_cfg_defaults(&c); c.g_close_rate = 100; c.max_close_ms = 2000; sim_init(&c);
    clr(); sendf("{\"c\":\"ARM\",\"seq\":%u,\"mode\":\"bench\"}", SEQ());
    set(1000, 500, 0); run_ms(20);
    for (int i = 0; i < 350; i++) { set(1000, 500, 1); run_ms(10); }
    CHECK(S.d.ctrl.fault == TRI_F_MAX_CLOSE_TIME && TRI_G(&S.d.ctrl) < 400, "continuous closing too long -> FAULT, g=%d", TRI_G(&S.d.ctrl));
}

static void test_boot_and_wrist(void)
{
    printf("boot state, wrist clamp\n");
    sim_init(NULL); run_ms(100);
    tri_outputs_t o; tri_dev_outputs(&S.d, &o);
    CHECK(!o.pwm_on && S.d.ctrl.state == TRI_ST_DISARMED, "fresh boot: DISARMED, no PWM, no auto-cal");
    CHECK(!S.d.cal.valid, "no calibration after boot");
    tri_cfg_t c; tri_cfg_defaults(&c); c.w_enable = 1; c.w_lo = 200; c.w_hi = 800; c.w_rate = 2000;
    sim_init(&c); clr(); sendf("{\"c\":\"ARM\",\"seq\":%u,\"mode\":\"bench\"}", SEQ());
    set(0, 0, 0); run_ms(20); set(0, 0, 1); for (int i = 0; i < 100; i++) { set(0, 0, 1); run_ms(10); }
    CHECK(TRI_W(&S.d.ctrl) == 200, "wrist clamped to w_lo, w=%d", TRI_W(&S.d.ctrl));
    for (int i = 0; i < 100; i++) { set(0, 1000, 1); run_ms(10); }
    CHECK(TRI_W(&S.d.ctrl) == 800, "wrist clamped to w_hi, w=%d", TRI_W(&S.d.ctrl));
}

static void test_filter_delay(void)
{
    printf("filter step response (measured, not promised)\n");
    tri_cfg_t c; tri_cfg_defaults(&c);
    int meds[] = { 1, 3, 5, 7 }, emas[] = { 256, 128, 64 };
    for (size_t m = 0; m < 4; m++) for (size_t e = 0; e < 3; e++) {
        tri_filt_t f; tri_filt_init(&f, meds[m], emas[e]);
        for (int i = 0; i < 30; i++) tri_filt_push(&f, 1000);
        int n90 = -1; for (int i = 1; i <= 100; i++) { uint32_t y = tri_filt_push(&f, 2000); if (n90 < 0 && y >= 1900) n90 = i; }
        printf("    median=%d ema_a=%3d -> 90%% of a step after %2d samples (%d ms @100 Hz)\n", meds[m], emas[e], n90, n90 * 10);
        if (meds[m] == 5 && emas[e] == 128) CHECK(n90 > 0 && n90 <= 8, "default filter delay %d samples", n90);
    }
    (void)c;
}

static void test_unigrip(void)
{
    printf("UniGrip: watchdog, endstop, cap and wrist\n");
    closed_loop_setup(); activate(900,500);
    for(int i=0;i<6;i++){cmd("PING"); run_ms(100);}
    CHECK(!S.d.ctrl.active && S.d.ctrl.stop_reason==TRI_STOP_COMMS, "PING cannot extend motion");
    activate(900,500); S.t += 400000; set(900,500,1);
    CHECK(!S.d.ctrl.active, "late SET before tick cannot hide timeout");
    activate(900,500);
    send("{\"c\":\"STOP\",\"seq\":-10}");
    CHECK(!S.d.ctrl.active, "STOP despite bad seq");
    cmd("CAL_ABORT"); CHECK(S.d.cal.valid, "cannot invalidate calibration while armed");
    activate(900,500); int before=TRI_G(&S.d.ctrl);
    S.d.ctrl.endstop=true; run_ms(10);
    CHECK(S.d.ctrl.fault==TRI_F_ENDSTOP && TRI_G(&S.d.ctrl)==before, "limit inhibits immediately");
    cmd("RELEASE");run_ms(600); CHECK(TRI_G(&S.d.ctrl)==0, "release permitted at switch");
    send("{\"c\":\"DISARM\",\"seq\":-1}"); CHECK(!S.d.ctrl.armed, "DISARM despite bad seq");
    arm_normal();CHECK(!S.d.ctrl.armed,"open switch refuses ARM");
    S.d.ctrl.endstop=false;cfg_set("os",2);CHECK(!S.d.cal.valid,"oversampling change drops calibration");
    closed_loop_setup();S.d.cfg.g_max=125;activate(1000,500);
    for(int i=0;i<100;i++){set(1000,500,1);run_ms(10);}
    CHECK(TRI_G(&S.d.ctrl)==125 && S.d.ctrl.fault==TRI_F_NO_CONTACT,"blind close bounded");
    cmd("RELEASE");run_ms(500);CHECK(TRI_G(&S.d.ctrl)==0,"release after missed contact");
    closed_loop_setup();S.d.cfg.lim_on_n=3;activate(900,500);
    tri_ctrl_t *c=&S.d.ctrl;
    tri_in_t in={.sample_ok=true,.cal_valid=true,.comp=150,.thr=100,.rel=50,.now_us=S.t+10000};
    int64_t g=c->g_q;
    for(int i=0;i<3;i++){in.now_us+=10000;tri_ctrl_step(c,&S.d.cfg,&in);}
    CHECK(c->limit && c->g_q==g,"no advance during contact confirmation");
    in.comp=0; c->w_req=800; int64_t w=c->w_q;
    for(int i=0;i<7;i++){in.now_us+=10000;tri_ctrl_step(c,&S.d.cfg,&in);}
    CHECK(c->limit && w==c->w_q,"wrist inhibited when latched contact disappears");
    tri_ctrl_release(c);
    for(int i=0;i<25;i++){in.now_us+=10000;tri_ctrl_step(c,&S.d.cfg,&in);}
    CHECK(!c->limit && TRI_G(c)==0,"early contact clears after full opening");
}

int main(void)
{
    g_dump = fopen("/tmp/tri_out.jsonl", "w");
    test_parser(); test_cfg(); test_arm_and_bench(); test_calibration();
    test_tactile_limit(); test_watchdog_and_stop(); test_sensor_faults();
    test_max_close_time(); test_boot_and_wrist(); test_filter_delay();
    test_unigrip();
    fclose(g_dump);
    printf("\n%d checks passed, %d failed\n", g_pass, g_fail);
    return g_fail ? 1 : 0;
}
