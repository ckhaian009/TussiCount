// TussiCount 2.0 · Gateway ESP32-S3
// Nhận gói ESP-NOW từ TC-01, TC-02, TussiPod-5 và in mỗi gói thành một dòng JSON qua USB (115200 baud)
// đúng giao thức của TussiWeb (trang Nguồn dữ liệu). Không dùng Wi-Fi điểm phát, không cần Internet.
// Board: ESP32S3 Dev Module, USB CDC On Boot: Enabled. Arduino-ESP32 core 3.x.
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "tc_goi.h"

#define KENH_WIFI 1          // mọi thiết bị dùng cùng kênh
#define HANG_DOI  64

struct Muc { uint8_t len; uint8_t buf[64]; };
static Muc hang[HANG_DOI];
static volatile uint16_t dau = 0, cuoi = 0;
static volatile uint32_t tran = 0;      // số gói bị bỏ vì hàng đợi đầy

static void IRAM_ATTR nhan(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  if (len < (int)sizeof(TcDau) || len > 64) return;
  uint16_t k = (cuoi + 1) % HANG_DOI;
  if (k == dau) { tran++; return; }
  hang[cuoi].len = len; memcpy(hang[cuoi].buf, data, len); cuoi = k;
}

static void in_src(const TcDau& d) {
  char s[9]; memcpy(s, d.src, 8); s[8] = 0;
  for (char* p = s; *p; p++) if (*p == '"' || *p == '\\' || *p < 32) *p = '?';
  Serial.print("\"src\":\""); Serial.print(s); Serial.print("\"");
}

static void xu_ly(const uint8_t* b, int len) {
  TcDau d; memcpy(&d, b, sizeof d);
  if (d.magic != TC_MAGIC || d.ver != TC_VER) return;
  char line[200];
  switch (d.loai) {
    case TC_MIN: if (len < (int)sizeof(TcMin)) return; {
      TcMin m; memcpy(&m, b, sizeof m); m.fw[8] = 0;
      Serial.print("{\"type\":\"min\","); in_src(d);
      snprintf(line, sizeof line, ",\"t\":%lu,\"seq\":%lu,\"ev\":%u,\"laeq\":%.1f,\"la90\":%.1f,\"up\":%lu,\"fw\":\"%s\"}",
               (unsigned long)m.t, (unsigned long)d.seq, m.ev, m.laeq_x10 / 10.0, m.la90_x10 / 10.0, (unsigned long)m.up, m.fw);
      Serial.println(line); } break;
    case TC_EV: if (len < (int)sizeof(TcEv)) return; {
      TcEv e; memcpy(&e, b, sizeof e);
      Serial.print("{\"type\":\"ev\","); in_src(d);
      snprintf(line, sizeof line, ",\"t\":%lu.%03u,\"seq\":%lu,\"score\":%.3f,\"dur\":%.1f}",
               (unsigned long)e.t, e.t_ms, (unsigned long)d.seq, e.score_x200 / 200.0, e.dur_x10 / 10.0);
      Serial.println(line); } break;
    case TC_LVL: if (len < (int)sizeof(TcLvl)) return; {
      TcLvl l; memcpy(&l, b, sizeof l);
      Serial.print("{\"type\":\"lvl\","); in_src(d);
      snprintf(line, sizeof line, ",\"t\":%lu,\"db\":%.1f}", (unsigned long)l.t, l.db_x10 / 10.0);
      Serial.println(line); } break;
    case TC_POD: if (len < (int)sizeof(TcPod)) return; {
      TcPod p; memcpy(&p, b, sizeof p);
      if (p.s != 'X' && p.s != 'V' && p.s != 'D') return;
      Serial.print("{\"type\":\"pod\","); in_src(d);
      snprintf(line, sizeof line, ",\"t\":%lu,\"s\":\"%c\",\"seq\":%lu}", (unsigned long)p.t, p.s, (unsigned long)d.seq);
      Serial.println(line); } break;
  }
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(KENH_WIFI, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) { Serial.println("{\"type\":\"err\",\"src\":\"GW\",\"msg\":\"esp_now_init\"}"); return; }
  esp_now_register_recv_cb(nhan);
  Serial.print("{\"type\":\"gw\",\"src\":\"GW\",\"mac\":\""); Serial.print(WiFi.macAddress()); Serial.println("\"}");
}

void loop() {
  while (dau != cuoi) { xu_ly(hang[dau].buf, hang[dau].len); dau = (dau + 1) % HANG_DOI; }
  static uint32_t lan = 0;
  if (millis() - lan > 60000) {          // nhịp sống mỗi phút, kèm số gói bị bỏ
    lan = millis();
    Serial.printf("{\"type\":\"gw\",\"src\":\"GW\",\"up\":%lu,\"tran\":%lu}\n", (unsigned long)(millis() / 1000), (unsigned long)tran);
  }
  delay(2);
}
