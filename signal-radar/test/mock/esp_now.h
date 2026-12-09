#pragma once
#include <cstdint>
typedef int esp_err_t;
#define ESP_OK 0
typedef void (*esp_now_recv_cb_t)(const uint8_t*, const uint8_t*, int);
inline esp_now_recv_cb_t& mock_cb() { static esp_now_recv_cb_t c = nullptr; return c; }
inline esp_err_t esp_now_init() { return ESP_OK; }
inline esp_err_t esp_now_register_recv_cb(esp_now_recv_cb_t c) { mock_cb() = c; return ESP_OK; }
