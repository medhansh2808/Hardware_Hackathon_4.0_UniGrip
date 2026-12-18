/* Persisted config only (servo endpoints, rates, thresholds ratios, ...).
 * Tactile calibration is intentionally NOT stored: a baseline is only valid
 * for the mechanical/electrical conditions it was taken in, so every session
 * recalibrates explicitly. */
#include "hw.h"
#include "nvs_flash.h"
#include "nvs.h"
#include <string.h>

#define NS  "trisense"
#define KEY "cfg"
#define MAGIC 0x54524953u   /* 'TRIS' */

typedef struct { uint32_t magic; uint32_t size; tri_cfg_t cfg; uint32_t hash; } blob_t;

static uint32_t fnv1a(const void *p, size_t n)
{
    const uint8_t *b = p; uint32_t h = 2166136261u;
    for (size_t i = 0; i < n; i++) { h ^= b[i]; h *= 16777619u; }
    return h;
}

esp_err_t hw_store_init(void)
{
    esp_err_t e = nvs_flash_init();
    /* Do not erase unrelated NVS data on initialisation failure. */
    return e;
}

int hw_store_load(tri_cfg_t *cfg)
{
    nvs_handle_t h;
    if (nvs_open(NS, NVS_READONLY, &h) != ESP_OK) return 1;
    blob_t b; size_t len = sizeof(b);
    esp_err_t e = nvs_get_blob(h, KEY, &b, &len);
    nvs_close(h);
    if (e != ESP_OK || len != sizeof(b) || b.magic != MAGIC || b.size != sizeof(tri_cfg_t)) return 2;
    if (b.hash != fnv1a(&b.cfg, sizeof(b.cfg))) return 3;
    if (tri_cfg_validate(&b.cfg) != 0) return 4;                /* never trust stored values blindly */
    *cfg = b.cfg;
    return 0;
}

esp_err_t hw_store_save(const tri_cfg_t *cfg)
{
    if (tri_cfg_validate(cfg) != 0) return ESP_ERR_INVALID_ARG;
    blob_t b = { .magic = MAGIC, .size = sizeof(tri_cfg_t), .cfg = *cfg };
    b.hash = fnv1a(&b.cfg, sizeof(b.cfg));
    nvs_handle_t h;
    esp_err_t e = nvs_open(NS, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_set_blob(h, KEY, &b, sizeof(b));
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e;
}
