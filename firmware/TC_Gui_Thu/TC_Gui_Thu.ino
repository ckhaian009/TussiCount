// TussiCount 2.0 · Bộ gửi thử cho phép thử 10.000 gói (việc fk33).
// Nạp vào một bo thứ hai; Gateway đếm số gói nhận và số thứ tự bị hụt. Mỗi 200 ms gửi một gói "min" giả.
#include "tc_espnow_gui.h"

static const uint32_t TONG = 10000;
static uint32_t da_gui = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println(tc_gui_bat_dau("TEST-01") ? "ESP-NOW sẵn sàng" : "Lỗi khởi tạo ESP-NOW");
}

void loop() {
  if (da_gui < TONG) {
    tc_gui_phut(1800000000UL + da_gui, da_gui % 3, 50.0f, 42.0f, millis() / 1000, "testtest");
    da_gui++;
    if (da_gui % 1000 == 0) Serial.printf("Đã gửi %lu gói\n", (unsigned long)da_gui);
  }
  delay(200);
}
