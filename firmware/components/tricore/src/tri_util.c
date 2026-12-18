#include "tri_util.h"
#include <string.h>

uint32_t tri_median_u32(uint32_t *a, int n)
{
    for (int i = 1; i < n; i++) {                 /* insertion sort, n is small or sorted once */
        uint32_t v = a[i]; int j = i - 1;
        while (j >= 0 && a[j] > v) { a[j + 1] = a[j]; j--; }
        a[j + 1] = v;
    }
    return a[n / 2];
}

void tri_filt_init(tri_filt_t *f, int med_n, int ema_a)
{
    memset(f, 0, sizeof(*f));
    f->n = (med_n < 1) ? 1 : (med_n > 9 ? 9 : med_n);
    f->a = (ema_a < 1) ? 1 : (ema_a > 256 ? 256 : ema_a);
}

uint32_t tri_filt_push(tri_filt_t *f, uint32_t x)
{
    f->win[f->idx] = x;
    f->idx = (f->idx + 1) % f->n;
    if (f->cnt < f->n) f->cnt++;
    uint32_t tmp[9];
    memcpy(tmp, f->win, sizeof(uint32_t) * (size_t)f->cnt);
    uint32_t med = tri_median_u32(tmp, f->cnt);
    if (!f->have) { f->ema_q8 = (int64_t)med * 256; f->have = true; }
    else f->ema_q8 += ((int64_t)med * 256 - f->ema_q8) * f->a / 256;
    return (uint32_t)((f->ema_q8 + 128) >> 8);
}

/* ---- parser ------------------------------------------------------------ */
static size_t skip_ws(const char *s, size_t i, size_t n)
{
    while (i < n && (s[i] == ' ' || s[i] == '\t' || s[i] == '\r')) i++;
    return i;
}

int tri_parse_obj(const char *s, size_t n, tri_kv_t *kv, int maxkv)
{
    size_t i = skip_ws(s, 0, n);
    int cnt = 0;
    if (i >= n || s[i] != '{') return TRI_P_ERR_SYNTAX;
    i = skip_ws(s, i + 1, n);
    if (i < n && s[i] == '}') { i++; goto tail; }
    for (;;) {
        if (cnt >= maxkv) return TRI_P_ERR_TOOMANY;
        tri_kv_t *e = &kv[cnt];
        memset(e, 0, sizeof(*e));
        if (i >= n || s[i] != '"') return TRI_P_ERR_SYNTAX;
        i++;
        size_t kl = 0;
        while (i < n && s[i] != '"') {
            char ch = s[i];
            if (!((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') || ch == '_')) return TRI_P_ERR_SYNTAX;
            if (kl >= 7) return TRI_P_ERR_SYNTAX;
            e->k[kl++] = ch; i++;
        }
        if (i >= n || kl == 0) return TRI_P_ERR_SYNTAX;
        i = skip_ws(s, i + 1, n);                       /* past closing quote */
        if (i >= n || s[i] != ':') return TRI_P_ERR_SYNTAX;
        i = skip_ws(s, i + 1, n);
        if (i >= n) return TRI_P_ERR_SYNTAX;
        if (s[i] == '"') {
            i++; size_t vl = 0; e->is_str = 1;
            while (i < n && s[i] != '"') {
                unsigned char ch = (unsigned char)s[i];
                if (ch < 0x20 || ch > 0x7e || ch == '\\') return TRI_P_ERR_SYNTAX;
                if (vl >= 15) return TRI_P_ERR_SYNTAX;
                e->s[vl++] = (char)ch; i++;
            }
            if (i >= n) return TRI_P_ERR_SYNTAX;
            i++;
        } else {
            bool neg = false; int digits = 0; int64_t v = 0;
            if (s[i] == '-') { neg = true; i++; }
            while (i < n && s[i] >= '0' && s[i] <= '9') {
                if (++digits > 10) return TRI_P_ERR_SYNTAX;
                v = v * 10 + (s[i] - '0'); i++;
            }
            if (digits == 0) return TRI_P_ERR_SYNTAX;
            e->i = neg ? -v : v;
        }
        for (int j = 0; j < cnt; j++) if (strcmp(kv[j].k, e->k) == 0) return TRI_P_ERR_DUP;
        cnt++;
        i = skip_ws(s, i, n);
        if (i >= n) return TRI_P_ERR_SYNTAX;
        if (s[i] == ',') { i = skip_ws(s, i + 1, n); continue; }
        if (s[i] == '}') { i++; break; }
        return TRI_P_ERR_SYNTAX;
    }
tail:
    i = skip_ws(s, i, n);
    return (i == n) ? cnt : TRI_P_ERR_SYNTAX;
}

const tri_kv_t *tri_kv_find(const tri_kv_t *kv, int n, const char *key)
{
    for (int i = 0; i < n; i++) if (strcmp(kv[i].k, key) == 0) return &kv[i];
    return NULL;
}
