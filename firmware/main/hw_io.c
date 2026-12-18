/* Host link. Non-blocking by design: the control loop must never wait on USB.
 * Lines are written whole or not at all, so a disconnected host never leaves
 * half a JSON line in the TX ring. */
#include "hw.h"
#include "sdkconfig.h"

#if CONFIG_TRI_IO_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"

esp_err_t hw_io_init(void)
{
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = 1024;
    cfg.tx_buffer_size = 4096;
    return usb_serial_jtag_driver_install(&cfg);
}
int hw_io_read(uint8_t *buf, size_t n) { return usb_serial_jtag_read_bytes(buf, (uint32_t)n, 0); }
void hw_io_write(const char *s, size_t n)
{
    if (!usb_serial_jtag_is_connected()) return;          /* nobody listening: drop, don't fill the ring */
    usb_serial_jtag_write_bytes(s, n, 0);
}
#else
#include "driver/uart.h"
#define TRI_UART UART_NUM_0
esp_err_t hw_io_init(void)
{
    uart_config_t c = { .baud_rate = 115200, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE,
                        .stop_bits = UART_STOP_BITS_1, .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT };
    esp_err_t e = uart_driver_install(TRI_UART, 1024, 4096, 0, NULL, 0);
    if (e != ESP_OK) return e;
    return uart_param_config(TRI_UART, &c);
}
int hw_io_read(uint8_t *buf, size_t n) { return uart_read_bytes(TRI_UART, buf, (uint32_t)n, 0); }
void hw_io_write(const char *s, size_t n)
{
    size_t free_b = 0;
    if (uart_get_tx_buffer_free_size(TRI_UART, &free_b) != ESP_OK || free_b < n) return;   /* whole line or nothing */
    uart_write_bytes(TRI_UART, s, n);
}
#endif
