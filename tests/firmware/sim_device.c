/* Simulated TriSense device: the REAL firmware core (tricore) behind
 * stdin/stdout at 100 Hz with a modelled touch sensor. Used for host-side
 * development without hardware and for CLI end-to-end tests.
 *   sim_device [--contact UNITS] [--amp COUNTS] [--base COUNTS] [--noise N]
 * Extra sim-only control lines (not part of the device protocol):
 *   #press N   operator presses the pad by N counts (0 = release)
 *   #drop      sensor stops answering (stale);  #undrop */
#include "tri_dev.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <poll.h>

static void out(const char *l, size_t n, void *u) { (void)u; fwrite(l, 1, n, stdout); fflush(stdout); }
static uint64_t now_us(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (uint64_t)t.tv_sec * 1000000u + (uint64_t)t.tv_nsec / 1000u; }

int main(int argc, char **argv)
{
    int contact = 300, amp = 400, base = 50000, noise = 4, press = 0; bool drop = false;
    for (int i = 1; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--contact")) contact = atoi(argv[i + 1]);
        else if (!strcmp(argv[i], "--amp")) amp = atoi(argv[i + 1]);
        else if (!strcmp(argv[i], "--base")) base = atoi(argv[i + 1]);
        else if (!strcmp(argv[i], "--noise")) noise = atoi(argv[i + 1]);
    }
    static tri_dev_t d; tri_dev_init(&d, NULL, out, NULL); d.idf_ver = "sim";
    tri_dev_hello(&d);
    uint32_t lcg = 1; char line[512]; size_t ll = 0;
    uint64_t next = now_us();
    for (;;) {
        struct pollfd p = { .fd = 0, .events = POLLIN };
        int64_t wait = (int64_t)(next - now_us()) / 1000; if (wait < 0) wait = 0;
        if (poll(&p, 1, (int)wait) > 0 && (p.revents & POLLIN)) {
            char b[256]; ssize_t n = read(0, b, sizeof(b));
            if (n <= 0) return 0;
            for (ssize_t i = 0; i < n; i++) {
                if (b[i] != '\n') { if (ll < sizeof(line) - 1) line[ll++] = b[i]; continue; }
                line[ll] = 0;
                if (line[0] == '#') {
                    if (!strncmp(line, "#press ", 7)) press = atoi(line + 7);
                    else if (!strcmp(line, "#drop")) drop = true;
                    else if (!strcmp(line, "#undrop")) drop = false;
                } else { line[ll++] = '\n'; tri_dev_rx(&d, (uint8_t *)line, ll, now_us()); }
                ll = 0;
            }
        }
        uint64_t t = now_us();
        if (t < next) continue;
        next += 10000; if (t > next + 50000) next = t + 10000;
        int g = TRI_G(&d.ctrl);
        lcg = lcg * 1664525u + 1013904223u;
        int nz = (int)((lcg >> 16) % (uint32_t)(2 * noise + 1)) - noise;
        int sig = base + nz + press + ((g >= contact && d.ctrl.armed) ? amp : 0);
        tri_dev_sample(&d, t, !drop, (uint32_t)sig);
        tri_dev_tick(&d, t);
        tri_dev_pwm_done(&d, now_us());
    }
}
