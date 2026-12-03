// Gửi gói ESP-NOW từ TC-01, TC-02 hoặc TussiPod-5 tới Gateway (quảng bá, không cần địa chỉ MAC).
// Dùng sau khi đã ghi thẻ: "ghi thẻ trước, gửi sau" (hồ sơ 6.1). Gọi tc_gui_bat_dau() một lần trong setup().
#pragma once
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "tc_goi.h"

static const uint8_t TC_QUANG_BA[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
static uint32_t tc_seq[5] = {0};
static char tc_ten[8] = {0};

inline bool tc_gui_bat_dau(const char* ten, uint8_t kenh = 1) {
  strncpy(tc_ten, ten, 7);
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(kenh, WIFI_SECOND_CHAN_NONE);
  esp_wifi_set_max_tx_power(8);                        // 2 dBm (đơn vị 0,25 dBm), như bán kết
  if (esp_now_init() != ESP_OK) return false;
  esp_now_peer_info_t p = {};
  memcpy(p.peer_addr, TC_QUANG_BA, 6); p.channel = kenh; p.encrypt = false;
  return esp_now_add_peer(&p) == ESP_OK;
}

inline void tc_dau(TcDau& d, TcLoai loai) {
  d.magic = TC_MAGIC; d.ver = TC_VER; d.loai = loai; memcpy(d.src, tc_ten, 8); d.seq = ++tc_seq[loai];
}

inline bool tc_gui_phut(uint32_t t, uint16_t ev, float laeq, float la90, uint32_t up, const char* fw8) {
  TcMin m = {}; tc_dau(m.d, TC_MIN);
  m.t = t; m.ev = ev; m.laeq_x10 = (int16_t)lroundf(laeq * 10); m.la90_x10 = (int16_t)lroundf(la90 * 10); m.up = up;
  strncpy(m.fw, fw8, 8);
  return esp_now_send(TC_QUANG_BA, (const uint8_t*)&m, sizeof m) == ESP_OK;
}

inline bool tc_gui_su_kien(uint32_t t, uint16_t t_ms, float diem, float dai_s) {
  TcEv e = {}; tc_dau(e.d, TC_EV);
  e.t = t; e.t_ms = t_ms; e.score_x200 = (uint8_t)lroundf(diem * 200); e.dur_x10 = (uint8_t)lroundf(dai_s * 10);
  return esp_now_send(TC_QUANG_BA, (const uint8_t*)&e, sizeof e) == ESP_OK;
}

inline bool tc_gui_muc(uint32_t t, float db) {
  TcLvl l = {}; tc_dau(l.d, TC_LVL); l.t = t; l.db_x10 = (int16_t)lroundf(db * 10);
  return esp_now_send(TC_QUANG_BA, (const uint8_t*)&l, sizeof l) == ESP_OK;
}

inline bool tc_gui_pod(uint32_t t, char muc) {
  TcPod p = {}; tc_dau(p.d, TC_POD); p.t = t; p.s = muc;
  return esp_now_send(TC_QUANG_BA, (const uint8_t*)&p, sizeof p) == ESP_OK;
}
