#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include "esp_err.h"
#include "tri_dev.h"

/* touch: TOUCH13 / GPIO13 via 470R. Returns false if the scan failed/timed out. */
esp_err_t hw_touch_init(void);
bool      hw_touch_read(uint32_t *raw, int oversample);

/* servos: pins are driven LOW (no pulses) until a pulse train is explicitly enabled */
void      hw_servo_init(void);
void      hw_servo_apply(const tri_outputs_t *o);

/* host link */
esp_err_t hw_io_init(void);
int       hw_io_read(uint8_t *buf, size_t n);          /* non-blocking */
void      hw_io_write(const char *s, size_t n);        /* never blocks; whole line or nothing */

/* persisted configuration (calibration is deliberately NOT persisted) */
esp_err_t hw_store_init(void);
int       hw_store_load(tri_cfg_t *cfg);               /* 0 = valid config loaded */
esp_err_t hw_store_save(const tri_cfg_t *cfg);
