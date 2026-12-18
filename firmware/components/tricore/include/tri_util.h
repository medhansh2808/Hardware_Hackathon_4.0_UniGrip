/* TriSense - small integer filter + strict flat-JSON line parser. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

/* ---- median(N) -> EMA filter, integer only ------------------------------ */
typedef struct {
    uint32_t win[9];
    int      n, idx, cnt, a;      /* window size, write index, filled, alpha/256 */
    int64_t  ema_q8;
    bool     have;
} tri_filt_t;

void     tri_filt_init(tri_filt_t *f, int med_n, int ema_a);
uint32_t tri_filt_push(tri_filt_t *f, uint32_t x);
/* median of a[0..n-1]; sorts a in place */
uint32_t tri_median_u32(uint32_t *a, int n);

/* ---- strict flat JSON object parser -------------------------------------
 * {"key":"str","key2":-123,...}  keys [a-z0-9_]{1,7}, strings 0..15 printable
 * ASCII without backslash, ints up to 10 digits. No nesting/floats/escapes.
 * Anything else is rejected. */
#define TRI_KV_MAX 8
typedef struct {
    char    k[8];
    uint8_t is_str;
    char    s[16];
    int64_t i;
} tri_kv_t;

#define TRI_P_ERR_SYNTAX  (-1)
#define TRI_P_ERR_TOOMANY (-2)
#define TRI_P_ERR_DUP     (-3)

/* returns number of pairs (>=0) or a negative TRI_P_ERR_* */
int tri_parse_obj(const char *s, size_t len, tri_kv_t *kv, int maxkv);
const tri_kv_t *tri_kv_find(const tri_kv_t *kv, int n, const char *key);
