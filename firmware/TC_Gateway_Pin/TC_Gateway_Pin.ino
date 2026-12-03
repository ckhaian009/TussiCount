// TussiCount 2.0 · Gateway ESP32-S3
// Nhận gói ESP-NOW từ TC-01, TC-02, TussiPod-5 và in mỗi gói thành một dòng JSON qua USB (115200 baud)
// đúng giao thức của TussiWeb (trang Nguồn dữ liệu). Không dùng Wi-Fi điểm phát, không cần Internet.
// Bản "Pin" (02/12): giống TC_Gateway, thêm sổ gói lưu NVS để chạy bằng sạc dự phòng không cần laptop.
//   Mỗi gói "min" của TC-02 đánh dấu seq vào bitmap (2048 phút ≈ 34 giờ/đoạn, tối đa 4 đoạn; TC-02 khởi động lại → đoạn mới).
//   Lưu NVS ngay sau mỗi gói "min" → rút nguồn chỉ mất tối đa gói đang xử lý. Khởi động lại Gateway giữ nguyên sổ.
//   Lệnh USB (Serial Monitor, Both NL & CR): GW?  → tóm tắt · GW THIEU → liệt kê seq thiếu · GW XOA → xoá sổ, bắt đầu lại.
// Board: ESP32S3 Dev Module, USB CDC On Boot: Enabled. Arduino-ESP32 core 3.x.
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <Preferences.h>
#include "tc_goi.h"

#define SO_DOAN 4
#define BIT_DOAN 2048
struct Doan { uint32_t base, maxs, t_dau, t_cuoi, nhan; uint8_t bm[BIT_DOAN / 8]; };
static Doan doan[SO_DOAN];
static uint32_t soDoan = 0, soEv = 0, tranSo = 0, gwBat = 0;
static Preferences nvs;

static void luu_dau() { nvs.putUInt("n", soDoan); nvs.putUInt("ev", soEv); nvs.putUInt("tr", tranSo); nvs.putUInt("gb", gwBat); }
static void luu_doan(uint32_t i) { char k[4] = {'d', (char)('0' + i), 0}; nvs.putBytes(k, &doan[i], sizeof(Doan)); }

static void so_mo() {
  nvs.begin("gwso", false);
  soDoan = nvs.getUInt("n", 0); soEv = nvs.getUInt("ev", 0); tranSo = nvs.getUInt("tr", 0); gwBat = nvs.getUInt("gb", 0) + 1;
  if (soDoan > SO_DOAN) soDoan = 0;
  memset(doan, 0, sizeof doan);
  for (uint32_t i = 0; i < soDoan; i++) { char k[4] = {'d', (char)('0' + i), 0};
    if (nvs.getBytes(k, &doan[i], sizeof(Doan)) != sizeof(Doan)) { soDoan = i; break; } }
  nvs.putUInt("gb", gwBat);
}

static void so_min(uint32_t seq, uint32_t t) {
  Doan* c = soDoan ? &doan[soDoan - 1] : nullptr;
  bool moi = !c || seq < c->base || seq + 5 < c->maxs || seq - c->base >= BIT_DOAN;
  if (moi) {
    if (soDoan >= SO_DOAN) { tranSo++; luu_dau(); return; }
    c = &doan[soDoan++]; memset(c, 0, sizeof(Doan)); c->base = seq; c->t_dau = t; luu_dau();
  }
  uint32_t o = seq - c->base;
  if (c->bm[o >> 3] & (1 << (o & 7))) return;           // gói trùng
  c->bm[o >> 3] |= 1 << (o & 7); c->nhan++;
  if (seq > c->maxs) c->maxs = seq;
  if (t > c->t_cuoi) c->t_cuoi = t;
  luu_doan(soDoan - 1);
}

static void so_tom_tat() {
  uint32_t n = 0, m = 0;
  for (uint32_t i = 0; i < soDoan; i++) {
    Doan& c = doan[i]; uint32_t mau = c.maxs >= c.base ? c.maxs - c.base + 1 : 0;
    n += c.nhan; m += mau;
    Serial.printf("{\"type\":\"gwso\",\"src\":\"GW\",\"doan\":%lu,\"seq\":\"%lu-%lu\",\"nhan\":%lu,\"mau\":%lu,\"ti_le\":%.2f,\"t_dau\":%lu,\"t_cuoi\":%lu}\n",
      (unsigned long)(i + 1), (unsigned long)c.base, (unsigned long)c.maxs, (unsigned long)c.nhan, (unsigned long)mau,
      mau ? 100.0 * c.nhan / mau : 0.0, (unsigned long)c.t_dau, (unsigned long)c.t_cuoi);
  }
  Serial.printf("{\"type\":\"gwso\",\"src\":\"GW\",\"KET_QUA\":\"min TC-02 %lu/%lu (%.2f %%)\",\"so_doan\":%lu,\"ev\":%lu,\"vuot\":%lu,\"gw_bat\":%lu}\n",
    (unsigned long)n, (unsigned long)m, m ? 100.0 * n / m : 0.0, (unsigned long)soDoan, (unsigned long)soEv, (unsigned long)tranSo, (unsigned long)gwBat);
}

static void so_thieu() {
  for (uint32_t i = 0; i < soDoan; i++) { Doan& c = doan[i];
    Serial.printf("{\"type\":\"gwso\",\"doan\":%lu,\"thieu\":[", (unsigned long)(i + 1)); bool dau1 = true;
    for (uint32_t s = c.base; s <= c.maxs; s++) { uint32_t o = s - c.base;
      if (!(c.bm[o >> 3] & (1 << (o & 7)))) { Serial.printf(dau1 ? "%lu" : ",%lu", (unsigned long)s); dau1 = false; } }
    Serial.println("]}"); }
}

static void so_lenh() {
  static String l;
  while (Serial.available()) { char ch = (char)Serial.read(); if (ch == '\r') continue;
    if (ch != '\n') { if (l.length() < 16) l += ch; continue; }
    l.trim();
    if (l == "GW?") so_tom_tat();
    else if (l == "GW THIEU") so_thieu();
    else if (l == "GW XOA") { nvs.clear(); soDoan = soEv = tranSo = 0; gwBat = 1; memset(doan, 0, sizeof doan); luu_dau();
      Serial.println("{\"type\":\"gwso\",\"src\":\"GW\",\"msg\":\"DA XOA SO\"}"); }
    l = ""; }
}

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
      Serial.println(line);
      if (!strncmp(d.src, "TC-02", 5)) so_min(d.seq, m.t); } break;
    case TC_EV: if (len < (int)sizeof(TcEv)) return; {
      TcEv e; memcpy(&e, b, sizeof e);
      Serial.print("{\"type\":\"ev\","); in_src(d);
      if (!strncmp(d.src, "TC-02", 5)) soEv++;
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
  so_mo();
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(KENH_WIFI, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) { Serial.println("{\"type\":\"err\",\"src\":\"GW\",\"msg\":\"esp_now_init\"}"); return; }
  esp_now_register_recv_cb(nhan);
  delay(1500); so_tom_tat();
  Serial.print("{\"type\":\"gw\",\"src\":\"GW\",\"mac\":\""); Serial.print(WiFi.macAddress()); Serial.println("\"}");
}

void loop() {
  while (dau != cuoi) { xu_ly(hang[dau].buf, hang[dau].len); dau = (dau + 1) % HANG_DOI; }
  so_lenh();
  static uint32_t lan = 0;
  if (millis() - lan > 60000) {          // nhịp sống mỗi phút, kèm số gói bị bỏ
    lan = millis();
    Serial.printf("{\"type\":\"gw\",\"src\":\"GW\",\"up\":%lu,\"tran\":%lu}\n", (unsigned long)(millis() / 1000), (unsigned long)tran);
    nvs.putUInt("ev", soEv);
  }
  delay(2);
}
