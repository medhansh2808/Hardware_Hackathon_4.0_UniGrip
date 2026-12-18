/* Servo outputs on LEDC: 50 Hz, 14-bit. Safety properties:
 *  - at boot both pins are plain GPIO outputs held LOW: no pulses, no twitch
 *  - a pulse train exists only while the core says pwm_on for that axis
 *  - DISARM/fault-reset returns the pin to GPIO low (servo goes limp) */
#include "hw.h"
#include "driver/ledc.h"
#include "driver/gpio.h"
#include "esp_check.h"

#define SERVO_MODE   LEDC_LOW_SPEED_MODE
#define SERVO_TIMER  LEDC_TIMER_0
#define SERVO_RES    LEDC_TIMER_14_BIT
#define SERVO_HZ     50
#define PERIOD_US    (1000000 / SERVO_HZ)

typedef struct { int pin; ledc_channel_t ch; bool on; } axis_t;
static axis_t s_g = { TRI_PIN_GRASP_PWM, LEDC_CHANNEL_0, false };
static axis_t s_w = { TRI_PIN_WRIST_PWM, LEDC_CHANNEL_1, false };
static bool s_timer_ready;

static uint32_t us_to_duty(int us) { return (uint32_t)(((uint64_t)us * (1u << 14) + PERIOD_US / 2) / PERIOD_US); }

static void pin_low(int pin)
{
    ESP_ERROR_CHECK(gpio_reset_pin(pin));
    ESP_ERROR_CHECK(gpio_set_direction(pin, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(pin, 0));
}

void hw_servo_init(void)
{
    pin_low(s_g.pin);
    pin_low(s_w.pin);
}

static esp_err_t ensure_timer(void)
{
    if (s_timer_ready) return ESP_OK;
    ledc_timer_config_t t = {
        .speed_mode = SERVO_MODE, .duty_resolution = SERVO_RES, .timer_num = SERVO_TIMER,
        .freq_hz = SERVO_HZ, .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_RETURN_ON_ERROR(ledc_timer_config(&t), "servo", "timer");
    s_timer_ready = true;
    return ESP_OK;
}

static void axis_apply(axis_t *a, bool want_on, int us)
{
    if (want_on) {
        ESP_ERROR_CHECK(ensure_timer());
        if (!a->on) {
            ledc_channel_config_t c = {
                .gpio_num = a->pin, .speed_mode = SERVO_MODE, .channel = a->ch,
                .intr_type = LEDC_INTR_DISABLE, .timer_sel = SERVO_TIMER,
                .duty = us_to_duty(us), .hpoint = 0,
            };
            ESP_ERROR_CHECK(ledc_channel_config(&c));
            a->on = true;
        } else {
            ESP_ERROR_CHECK(ledc_set_duty(SERVO_MODE, a->ch, us_to_duty(us)));
            ESP_ERROR_CHECK(ledc_update_duty(SERVO_MODE, a->ch));
        }
    } else if (a->on) {
        ESP_ERROR_CHECK(ledc_stop(SERVO_MODE, a->ch, 0));
        pin_low(a->pin);
        a->on = false;
    }
}

void hw_servo_apply(const tri_outputs_t *o)
{
    axis_apply(&s_g, o->g_on, o->g_us);
    axis_apply(&s_w, o->w_on, o->w_us);
}
