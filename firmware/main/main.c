/* TriSense firmware entry: single deterministic 100 Hz control task.
 * Per tick: host bytes -> touch sample -> core (filter/cal/controller) -> PWM.
 * Boot is always DISARMED with servo pins held low; nothing moves until the
 * host has calibrated and explicitly sent ARM and then an enabled SET. */
#include "hw.h"
#include "driver/gpio.h"
#include "sdkconfig.h"
static bool endstop_open(void) {
#if CONFIG_UG_NC_LIMIT
    return gpio_get_level(GPIO_NUM_14) != 0;
#else
    return false;
#endif
}
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define TICK_MS 10
static tri_dev_t s_dev;

static void out_cb(const char *l, size_t n, void *u) { (void)u; hw_io_write(l, n); }
static int  save_cb(const tri_cfg_t *c, void *u) { (void)u; return hw_store_save(c) == ESP_OK ? 0 : 1; }

void app_main(void)
{
    hw_servo_init();                                   /* FIRST: pins low, no pulses */
#if CONFIG_UG_NC_LIMIT
    gpio_config_t limit_pin = {.pin_bit_mask=1ULL<<GPIO_NUM_14, .mode=GPIO_MODE_INPUT,
        .pull_up_en=GPIO_PULLUP_ENABLE, .intr_type=GPIO_INTR_DISABLE};
    ESP_ERROR_CHECK(gpio_config(&limit_pin));
#endif
    bool nvs_ok = hw_store_init() == ESP_OK;
    tri_cfg_t cfg; bool have_cfg = nvs_ok && hw_store_load(&cfg) == 0;
    bool io_ok = hw_io_init() == ESP_OK;
    tri_dev_init(&s_dev, have_cfg ? &cfg : NULL, out_cb, NULL);
    s_dev.save = save_cb; s_dev.idf_ver = esp_get_idf_version();
#if CONFIG_UG_NC_LIMIT
    s_dev.limit_enabled = true;
#endif
    esp_err_t te = hw_touch_init();
    if (te != ESP_OK) ESP_LOGE("main", "touch init failed: %s (reads will fail -> sensor faults)", esp_err_to_name(te));
    if (!io_ok) { ESP_LOGE("main", "host link init failed"); return; }
    tri_dev_hello(&s_dev);

    TickType_t last = xTaskGetTickCount();
    uint8_t rx[64];
    for (;;) {
        uint64_t t_rx = (uint64_t)esp_timer_get_time();
        int n;
        s_dev.ctrl.endstop = endstop_open();
        for (int batch=0; batch<4 && (n = hw_io_read(rx, sizeof(rx))) > 0; ++batch) tri_dev_rx(&s_dev, rx, (size_t)n, t_rx);

        uint32_t raw = 0;
        bool ok = (te == ESP_OK) && hw_touch_read(&raw, s_dev.cfg.os);
        uint64_t ts = (uint64_t)esp_timer_get_time();         /* sample timestamp for latency accounting */
        tri_dev_sample(&s_dev, ts, ok, raw);
        s_dev.ctrl.endstop |= endstop_open();
        tri_dev_tick(&s_dev, ts);

        tri_outputs_t o; tri_dev_outputs(&s_dev, &o);
        hw_servo_apply(&o);
        tri_dev_pwm_done(&s_dev, (uint64_t)esp_timer_get_time());

        vTaskDelayUntil(&last, pdMS_TO_TICKS(TICK_MS));
    }
}
