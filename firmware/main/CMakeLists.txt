set(srcs "main.c" "hw_touch.c" "hw_servo.c" "hw_io.c" "hw_store.c")
idf_component_register(
    SRCS ${srcs}
    INCLUDE_DIRS "."
    PRIV_REQUIRES tricore esp_driver_touch_sens esp_driver_ledc esp_driver_gpio
                  esp_driver_usb_serial_jtag esp_driver_uart nvs_flash esp_timer esp_system log
)
