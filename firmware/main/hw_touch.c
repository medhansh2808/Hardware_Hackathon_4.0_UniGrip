/* ESP32-S3 touch (hardware v2) via the ESP-IDF >= 5.5 driver (driver/touch_sens.h).
 * One-shot scanning per control tick: every read is fresh, timestamped by the
 * caller, and a failed scan is visible (no silent stale data). RAW counts are
 * used; filtering happens in the portable core. */
#include "hw.h"
#include "driver/touch_sens.h"
#include "esp_check.h"
#include "esp_log.h"

static const char *TAG = "touch";
static touch_sensor_handle_t  s_sens;
static touch_channel_handle_t s_chan;
static touch_sensor_sample_config_t s_sample_cfg[TOUCH_SAMPLE_CFG_NUM] = {
    TOUCH_SENSOR_V2_DEFAULT_SAMPLE_CONFIG(500, TOUCH_VOLT_LIM_L_0V5, TOUCH_VOLT_LIM_H_2V2)
};

esp_err_t hw_touch_init(void)
{
    touch_sensor_config_t sens_cfg = TOUCH_SENSOR_DEFAULT_BASIC_CONFIG(1, s_sample_cfg);
    ESP_RETURN_ON_ERROR(touch_sensor_new_controller(&sens_cfg, &s_sens), TAG, "new_controller");

    touch_channel_config_t chan_cfg = {
        .active_thresh = {2000},                 /* unused: we do our own thresholding on RAW */
        .charge_speed = TOUCH_CHARGE_SPEED_7,
        .init_charge_volt = TOUCH_INIT_CHARGE_VOLT_DEFAULT,
    };
    ESP_RETURN_ON_ERROR(touch_sensor_new_channel(s_sens, TRI_TOUCH_CHAN, &chan_cfg, &s_chan), TAG, "new_channel");

    touch_chan_info_t info = {};
    ESP_RETURN_ON_ERROR(touch_sensor_get_channel_info(s_chan, &info), TAG, "chan_info");
    if (info.chan_gpio != TRI_PIN_TOUCH) {
        ESP_LOGE(TAG, "touch channel %d maps to GPIO%d, expected GPIO%d", TRI_TOUCH_CHAN, (int)info.chan_gpio, TRI_PIN_TOUCH);
        return ESP_ERR_INVALID_STATE;
    }

    touch_sensor_filter_config_t filt = TOUCH_SENSOR_DEFAULT_FILTER_CONFIG();
    ESP_RETURN_ON_ERROR(touch_sensor_config_filter(s_sens, &filt), TAG, "filter");
    ESP_RETURN_ON_ERROR(touch_sensor_enable(s_sens), TAG, "enable");
    for (int i = 0; i < 3; i++) {               /* warm-up scans so the first reads are valid */
        ESP_RETURN_ON_ERROR(touch_sensor_trigger_oneshot_scanning(s_sens, 20), TAG, "warmup");
    }
    return ESP_OK;
}

bool hw_touch_read(uint32_t *raw, int oversample)
{
    uint64_t sum = 0;
    if (oversample < 1) oversample = 1;
    for (int i = 0; i < oversample; i++) {
        if (touch_sensor_trigger_oneshot_scanning(s_sens, 5) != ESP_OK) return false;
        uint32_t data[TOUCH_SAMPLE_CFG_NUM] = {0};
        if (touch_channel_read_data(s_chan, TOUCH_CHAN_DATA_TYPE_RAW, data) != ESP_OK) return false;
        sum += data[0];
    }
    *raw = (uint32_t)(sum / (uint64_t)oversample);
    return true;
}
