/*
  TP5_Van_hanh — firmware vận hành trạm tự kiểm tra ẩn danh TussiPod-5 (TussiCount 2.0, việc fk30).
  Bo: ESP32S3 Dev Module, USB CDC On Boot: Enabled, Flash 16MB, PSRAM OPI, Partition "16M Flash (3MB APP/9.9MB FATFS)".
  Thư viện cần có: TussiCount_v3_inferencing 1.0.8 (đã cài), "Adafruit ST7735 and ST7789 Library" và "Adafruit GFX Library"
  (Library Manager, cài kèm phụ thuộc). Mã QR do tc_qr.h tự tạo, không cần thư viện QR.

  Luồng 6 bước của một lượt:
    1. CHỜ        Màn hình mời bấm BẮT ĐẦU. LED vòng xanh dương nhạt.
    2. ĐO NHIỆT   Đưa trán cách cảm biến 1,5–6 cm (VL6180X đo khoảng cách); MLX90614 lấy mẫu đến khi 8 mẫu lệch ≤ 0,3 °C.
    3. NGHE HO    Ho nhẹ 2–3 lần vào ống ngậm trong 6 giây. Âm thanh chỉ nằm trong RAM, chấm bằng mô hình v3 rồi xoá ngay.
    4. HỎI        3 nhóm câu CÓ/KHÔNG: số ngày ho (1–3 câu), đau họng/sổ mũi, mệt/đau người.
    5. TÍNH MỨC   Quy tắc Xanh/Vàng/Đỏ (tc_sang_loc.h), tạo đường dẫn phiếu có mã HMAC, tạo mã QR.
    6. PHIẾU      Hiện QR + mức, LED vòng theo mức, gửi gói ESP-NOW chỉ có mức X/V/D, quạt hút 20 giây.
                  Về CHỜ sau 60 giây hoặc khi bấm BẮT ĐẦU.
  Bấm KHÔNG giữ 2 giây ở bất kỳ bước nào: huỷ lượt, về CHỜ, không gửi gì.

  Không lưu âm thanh, không có thẻ nhớ. Trạm chỉ nhớ số thứ tự lượt và hai tham số hiệu chỉnh (NVS).
  Lệnh USB (Serial Monitor 115200, Both NL & CR):
    TP?          trạng thái, tham số, bộ đếm cắt đỉnh
    BU <x>       đặt độ bù nhiệt (°C), ví dụ BU 1.8 — lấy bằng nhiệt kế y tế trừ số đọc thô của trạm
    NG <x>       đặt ngưỡng tiếng ho (0,05–0,99)
    GIO <unix>   đặt giờ (giây Unix) nếu không nghe được gói của TC-01/TC-02
    CAT XOA      đặt lại bộ đếm cắt đỉnh
  Mỗi lượt in một dòng LUOT,... để ghi biên bản nghiệm thu Mục XIII (không có họ tên).
*/
#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <Preferences.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include "driver/i2s_std.h"
#include "esp_heap_caps.h"
#include "tc_goi.h"
#include "tc_espnow_gui.h"
#include "tc_sang_loc.h"
#include "tc_qr.h"
#include "tp5_luong.h"
#include "khoa_tram.h"
#include <TussiCount_v3_inferencing.h>

#define PHIEN_BAN_FW "tp5-van-hanh-1.1"   // 1.1 (04/12): phiếu v=2 có giờ đo; cảnh báo khi còn dùng khoá mẫu
static const char* KHOA_MAU = "tram-thu-P5-01"; // khoá công khai trong khoa_tram_mau.h, chỉ để thử
static bool khoaMau = false;
static const char* GOC_PHIEU = "https://ckhaian009.github.io/TussiCount/";

// ---------- Chân (Bảng 2, sơ đồ TussiPod-5) ----------
#define MIC_SCK 4
#define MIC_WS 5
#define MIC_SD 6
#define NUT_BD 7
#define I2C0_SDA 8
#define I2C0_SCL 9
#define LED_DIN 10
#define QUAT 11
#define NUT_CO 12
#define NUT_KHONG 13
#define TFT_CS 14
#define TFT_DC 15
#define TFT_SCK 16
#define TFT_MOSI 17
#define TFT_RST 18
#define TFT_BL 21
#define I2C1_SDA 1
#define I2C1_SCL 2

// ---------- Tham số ----------
static const uint32_t TAN_SO = 16000;
static const uint32_t CUA_SO = 16000, BUOC = 8000;      // 1 s, bước 0,5 s (như TC-02)
static const uint32_t GIAY_NGHE = 6;                     // 6 s → 11 cửa sổ
static const int HE_SO_POD = 1;                          // ống ngậm sát miệng: không khuếch đại số
static const uint32_t MS_DO_NHIET_TOI_DA = 20000, MS_HOI_TOI_DA = 30000, MS_PHIEU = 60000, MS_QUAT = 20000;
static const int SO_LED = 12;
static const uint8_t SANG_LED = 60;                      // ≤ 30 % (≈ 77/255)

// ---------- Trạng thái ----------
enum Buoc { CHO, DO_NHIET, NGHE, HOI, PHIEU };
static Buoc buoc = CHO;
static uint32_t msBuoc = 0, msBatDau = 0, msQuatTat = 0;
static Preferences nvs;
static float buNhiet = 0.0f, nguongHo = 0.85f;
static uint32_t soLuot = 0;
static uint64_t tongMauNghe = 0, mauCatDinh = 0;
static tp5::DoNhiet doNhiet;
static tp5::CauHoi cauHoi;
static float nhietTho = NAN; static int tX10 = 0, soHo = 0; static char muc = 'X';
static bool coVL = false, coMLX = false, coManHinh = false;
static volatile int64_t gocUnix = 0;                     // giây Unix tại millis() = 0; 0 = chưa có giờ
static char duongDan[200];

static SPIClass spiTft(FSPI);
static Adafruit_ST7789 tft(&spiTft, TFT_CS, TFT_DC, TFT_RST);
static i2s_chan_handle_t rx = nullptr;
static int16_t* amThanh = nullptr;                      // PSRAM, chỉ giữ trong lúc chấm
static float* cuaSo = nullptr;
static int chiSoCough = -1;

// ======================================================================== LED vòng WS2812B (RMT, 10 MHz)
static void ledVong(uint8_t r, uint8_t g, uint8_t b, int so = SO_LED) {
  static rmt_data_t d[SO_LED * 24];
  int k = 0;
  for (int i = 0; i < SO_LED; i++) {
    uint8_t mau[3] = {i < so ? g : (uint8_t)0, i < so ? r : (uint8_t)0, i < so ? b : (uint8_t)0};   // thứ tự GRB
    for (int c = 0; c < 3; c++)
      for (int bit = 7; bit >= 0; bit--, k++) {
        bool mot = (mau[c] >> bit) & 1;
        d[k].level0 = 1; d[k].duration0 = mot ? 8 : 4; d[k].level1 = 0; d[k].duration1 = mot ? 4 : 8;
      }
  }
  rmtWrite(LED_DIN, d, SO_LED * 24, RMT_WAIT_FOR_EVER);
}

// ======================================================================== VL6180X (khoảng cách) và MLX90614 (nhiệt)
static void vlGhi(uint16_t reg, uint8_t v) {
  Wire.beginTransmission(0x29); Wire.write(reg >> 8); Wire.write(reg & 0xFF); Wire.write(v); Wire.endTransmission();
}
static int vlDoc(uint16_t reg) {
  Wire.beginTransmission(0x29); Wire.write(reg >> 8); Wire.write(reg & 0xFF);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom((uint8_t)0x29, (uint8_t)1) != 1) return -1;
  return Wire.read();
}
static bool vlKhoiDong() {
  if (vlDoc(0x000) != 0xB4) return false;
  if (vlDoc(0x016) == 1) {                     // thiết lập bắt buộc sau khi cấp điện (AN4545 của ST)
    static const uint16_t R[][2] = {
      {0x0207, 0x01}, {0x0208, 0x01}, {0x0096, 0x00}, {0x0097, 0xfd}, {0x00e3, 0x00}, {0x00e4, 0x04}, {0x00e5, 0x02},
      {0x00e6, 0x01}, {0x00e7, 0x03}, {0x00f5, 0x02}, {0x00d9, 0x05}, {0x00db, 0xce}, {0x00dc, 0x03}, {0x00dd, 0xf8},
      {0x009f, 0x00}, {0x00a3, 0x3c}, {0x00b7, 0x00}, {0x00bb, 0x3c}, {0x00b2, 0x09}, {0x00ca, 0x09}, {0x0198, 0x01},
      {0x01b0, 0x17}, {0x01ad, 0x00}, {0x00ff, 0x05}, {0x0100, 0x05}, {0x0199, 0x05}, {0x01a6, 0x1b}, {0x01ac, 0x3e},
      {0x01a7, 0x1f}, {0x0030, 0x00},
      {0x0011, 0x10}, {0x010a, 0x30}, {0x003f, 0x46}, {0x0031, 0xFF}, {0x0040, 0x63}, {0x002e, 0x01}, {0x001b, 0x09},
      {0x003e, 0x31}, {0x0014, 0x24}};
    for (auto& x : R) vlGhi(x[0], (uint8_t)x[1]);
    vlGhi(0x016, 0x00);
  }
  return true;
}
static int vlKhoangCach() {                    // mm, hoặc -1
  vlGhi(0x018, 0x01);
  uint32_t t0 = millis();
  while (((vlDoc(0x04F)) & 0x07) != 4) { if (millis() - t0 > 60) return -1; delay(2); }
  int r = vlDoc(0x062);
  vlGhi(0x015, 0x07);
  return r;
}
static float mlxDoc(uint8_t reg) {             // 0x06 môi trường, 0x07 vật
  Wire1.beginTransmission(0x5A); Wire1.write(reg);
  if (Wire1.endTransmission(false) != 0 || Wire1.requestFrom((uint8_t)0x5A, (uint8_t)3) != 3) return NAN;
  uint16_t v = Wire1.read() | (Wire1.read() << 8); Wire1.read();
  if (v & 0x8000) return NAN;
  return v * 0.02f - 273.15f;
}

// ======================================================================== micro và mô hình
static bool khoiMic() {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  cc.dma_desc_num = 8; cc.dma_frame_num = 512;
  if (i2s_new_channel(&cc, nullptr, &rx) != ESP_OK) return false;
  i2s_std_config_t sc = {
    .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(TAN_SO),
    .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO),
    .gpio_cfg = {
      .mclk = I2S_GPIO_UNUSED, .bclk = (gpio_num_t)MIC_SCK, .ws = (gpio_num_t)MIC_WS,
      .dout = I2S_GPIO_UNUSED, .din = (gpio_num_t)MIC_SD,
      .invert_flags = {.mclk_inv = false, .bclk_inv = false, .ws_inv = false},
    },
  };
  sc.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;
  if (i2s_channel_init_std_mode(rx, &sc) != ESP_OK) return false;
  return i2s_channel_enable(rx) == ESP_OK;
}
static void boMauCu() {                        // xả phần đã nằm trong DMA trước khi bắt đầu nghe
  static int32_t raw[512]; size_t got = 0;
  for (int i = 0; i < 8; i++) i2s_channel_read(rx, raw, sizeof raw, &got, 0);
}
static int lay(size_t off, size_t len, float* out) { memcpy(out, cuaSo + off, len * sizeof(float)); return 0; }
static float cham() {
  signal_t sig; sig.total_length = CUA_SO; sig.get_data = &lay;
  ei_impulse_result_t r = {0};
  if (process_impulse(&impulse_handle_1156522_7, &sig, &r, false) != EI_IMPULSE_OK) return -1.0f;
  return r.classification[chiSoCough].value;
}

// ======================================================================== màn hình
static void manHinh(uint16_t nen, const char* d1, const char* d2 = "", const char* d3 = "", uint16_t chu = ST77XX_WHITE) {
  if (!coManHinh) return;
  tft.fillScreen(nen); tft.setTextColor(chu); tft.setTextWrap(false);
  const char* d[3] = {d1, d2, d3};
  for (int i = 0; i < 3; i++) {
    int co = i == 0 ? 3 : 2; tft.setTextSize(co);
    int w = strlen(d[i]) * 6 * co; tft.setCursor(w < 240 ? (240 - w) / 2 : 0, 90 + i * 50); tft.print(d[i]);
  }
}
static void dongDuoi(const char* s, uint16_t mau = ST77XX_WHITE) {
  if (!coManHinh) return;
  tft.fillRect(0, 280, 240, 40, ST77XX_BLACK); tft.setTextSize(2); tft.setTextColor(mau);
  int w = strlen(s) * 12; tft.setCursor(w < 240 ? (240 - w) / 2 : 0, 292); tft.print(s);
}
static void veQR(const char* url, char m) {
  static tcqr::Ma q;
  if (!tcqr::tao(q, url, strlen(url), tcqr::SUA_L)) { Serial.println("LOI: duong dan qua dai cho QR"); return; }
  if (!coManHinh) return;
  int le = 2, k = 220 / (q.canh + 2 * le), w = k * (q.canh + 2 * le), x0 = (240 - w) / 2, y0 = 8;
  tft.fillScreen(ST77XX_BLACK);
  tft.fillRect(x0, y0, w, w, ST77XX_WHITE);
  for (int y = 0; y < q.canh; y++)
    for (int x = 0; x < q.canh; x++)
      if (q.o[y][x]) tft.fillRect(x0 + (x + le) * k, y0 + (y + le) * k, k, k, ST77XX_BLACK);
  uint16_t mau = m == 'D' ? ST77XX_RED : m == 'V' ? ST77XX_YELLOW : ST77XX_GREEN;
  const char* ten = m == 'D' ? "DO" : m == 'V' ? "VANG" : "XANH";
  tft.setTextSize(4); tft.setTextColor(mau);
  tft.setCursor((240 - (int)strlen(ten) * 24) / 2, y0 + w + 10); tft.print(ten);
  tft.setTextSize(2); tft.setTextColor(ST77XX_WHITE);
  tft.setCursor(18, y0 + w + 52); tft.print("Quet ma xem phieu");
}

// ======================================================================== giờ từ gói của TC-01/TC-02
static void khiNhanGoi(const esp_now_recv_info_t*, const uint8_t* b, int len) {
  if (len < (int)sizeof(TcMin)) return;
  TcMin m; memcpy(&m, b, sizeof m);
  if (m.d.magic != TC_MAGIC || m.d.loai != TC_MIN || m.t < 1700000000UL) return;
  gocUnix = (int64_t)m.t - (int64_t)(millis() / 1000);
}
static uint32_t gioUnix() { return gocUnix ? (uint32_t)(gocUnix + millis() / 1000) : 0; }

// ======================================================================== nút (chống dội 30 ms)
struct Nut {
  int chan; bool on = HIGH, cu = HIGH; uint32_t ms = 0, msXuong = 0;
  bool bam() {                                 // cạnh xuống
    bool v = digitalRead(chan); uint32_t t = millis();
    if (v != cu) { cu = v; ms = t; }
    if (t - ms > 30 && v != on) { on = v; if (v == LOW) { msXuong = t; return true; } }
    return false;
  }
  bool giu(uint32_t lau) { return on == LOW && millis() - msXuong >= lau; }
};
static Nut nutBD{NUT_BD}, nutCo{NUT_CO}, nutKhong{NUT_KHONG};

// ======================================================================== các bước
static void sang(Buoc b) { buoc = b; msBuoc = millis(); }

static void veCho() {
  sang(CHO);
  ledVong(0, 0, SANG_LED / 3);
  manHinh(ST77XX_BLACK, "TussiPod-5", "Tu kiem tra", "an danh", ST77XX_CYAN);
  dongDuoi(khoaMau ? "KHOA MAU - CHI THU" : "Bam BAT DAU");
}

static void batDauDoNhiet() {
  sang(DO_NHIET); msBatDau = millis(); doNhiet.dat_lai(); nhietTho = NAN;
  ledVong(SANG_LED, SANG_LED / 2, 0);
  manHinh(ST77XX_BLACK, "1. Do nhiet", "Dua tran sat", "cam bien");
  dongDuoi(coVL ? "Cach 2-5 cm" : "Giu yen 3 giay");
}

static void nghe() {                           // bước 3, chặn ~6 s ghi + ~1,3 s chấm
  sang(NGHE);
  manHinh(ST77XX_BLACK, "2. Nghe ho", "Ho nhe 2-3 lan", "vao ong ngam");
  boMauCu();
  static int32_t raw[512];
  uint32_t n = 0, can = TAN_SO * GIAY_NGHE, cat = 0;
  int conLai = -1;
  while (n < can) {
    size_t got = 0;
    if (i2s_channel_read(rx, raw, sizeof raw, &got, 1000) != ESP_OK) break;
    for (size_t i = 0; i < got / 4 && n < can; i++) {
      int32_t v = (int32_t)(((int64_t)raw[i] * HE_SO_POD) >> 16);
      if (v >= 32767) { v = 32767; cat++; } else if (v <= -32767) { v = v < -32768 ? -32768 : v; cat++; }
      amThanh[n++] = (int16_t)v;
    }
    int s = (int)((can - n) / TAN_SO) + 1;
    if (s != conLai) { conLai = s; char b[8]; snprintf(b, sizeof b, "%d", s); dongDuoi(b, ST77XX_YELLOW);
      ledVong(SANG_LED, SANG_LED, SANG_LED, (int)((uint64_t)SO_LED * n / can)); }
  }
  tongMauNghe += n; mauCatDinh += cat;
  dongDuoi("Dang xu ly...");
  float p[24]; int sw = 0;
  for (uint32_t bd = 0; bd + CUA_SO <= n && sw < 24; bd += BUOC) {
    for (uint32_t k = 0; k < CUA_SO; k++) cuaSo[k] = (float)amThanh[bd + k];
    p[sw++] = cham();
  }
  memset(amThanh, 0, sizeof(int16_t) * TAN_SO * GIAY_NGHE);   // xoá âm thanh ngay sau khi chấm
  memset(cuaSo, 0, sizeof(float) * CUA_SO);
  soHo = tp5::dem_tieng_ho(p, sw, nguongHo);
  Serial.printf("NGHE,%lu cua so,", (unsigned long)sw);
  for (int i = 0; i < sw; i++) Serial.printf("%.3f%s", p[i], i + 1 < sw ? " " : "");
  Serial.printf(",ho=%d,cat_dinh=%lu/%lu\n", soHo, (unsigned long)cat, (unsigned long)n);

  sang(HOI); cauHoi.dat_lai();
  ledVong(0, 0, SANG_LED);
}

static void veCau() {
  manHinh(ST77XX_BLACK, "3. Cau hoi", cauHoi.dong1(), cauHoi.dong2());
  dongDuoi("CO  /  KHONG");
}

static void raPhieu() {                        // bước 5 và 6
  soLuot++; nvs.putUInt("luot", soLuot);
  muc = tc::muc(tX10, soHo, cauHoi.ho_ngay, cauHoi.hong, cauHoi.met);
  int n = tc::duong_dan_phieu(duongDan, sizeof duongDan, GOC_PHIEU, KHOA_TRAM, MA_TRAM, (int)(soLuot % 10000), gioUnix(), tX10, soHo,
                              cauHoi.ho_ngay, cauHoi.hong, cauHoi.met);
  if (n < 0) { Serial.println("LOI: khong tao duoc duong dan phieu"); veCho(); return; }
  veQR(duongDan, muc);
  uint32_t msQR = millis() - msBatDau;
  if (muc == 'D') ledVong(SANG_LED, 0, 0); else if (muc == 'V') ledVong(SANG_LED, SANG_LED * 2 / 3, 0); else ledVong(0, SANG_LED, 0);
  bool gui = tc_gui_pod(gioUnix(), muc);
  digitalWrite(QUAT, HIGH); msQuatTat = millis() + MS_QUAT;
  Serial.printf("LUOT,%04lu,nhiet_tho=%.2f,bu=%.2f,t=%d.%d,c=%d,q=%d%d%d,s=%c,ms_den_QR=%lu,espnow=%s,gio=%lu\n",
                (unsigned long)(soLuot % 10000), nhietTho, buNhiet, tX10 / 10, tX10 % 10, soHo, cauHoi.ho_ngay, cauHoi.hong,
                cauHoi.met, muc, (unsigned long)msQR, gui ? "OK" : "LOI", (unsigned long)gioUnix());
  Serial.println(duongDan);
  sang(PHIEU);
}

// ======================================================================== lệnh USB
static void lenhUsb() {
  static String l;
  while (Serial.available()) {
    char ch = (char)Serial.read();
    if (ch == '\r') continue;
    if (ch != '\n') { if (l.length() < 40) l += ch; continue; }
    l.trim();
    if (l == "TP?") {
      Serial.printf("TP %s · tram %s · luot %lu · bu %.2f °C · nguong %.2f · VL6180X %s · MLX90614 %s · man hinh %s · gio %lu · "
                    "cat dinh %llu/%llu (%.4f %%) · khoa %s\n", PHIEN_BAN_FW, MA_TRAM, (unsigned long)soLuot, buNhiet, nguongHo,
                    coVL ? "co" : "KHONG", coMLX ? "co" : "KHONG", coManHinh ? "bat" : "tat", (unsigned long)gioUnix(),
                    mauCatDinh, tongMauNghe, tongMauNghe ? 100.0 * mauCatDinh / tongMauNghe : 0.0, khoaMau ? "MAU" : "rieng");
    } else if (l.startsWith("BU ")) {
      float v = l.substring(3).toFloat();
      if (v > -5 && v < 8) { buNhiet = v; nvs.putFloat("bu", v); Serial.printf("BU = %.2f\n", v); } else Serial.println("BU ngoai khoang -5..8");
    } else if (l.startsWith("NG ")) {
      float v = l.substring(3).toFloat();
      if (v >= 0.05f && v <= 0.99f) { nguongHo = v; nvs.putFloat("ng", v); Serial.printf("NG = %.2f\n", v); } else Serial.println("NG ngoai khoang 0.05..0.99");
    } else if (l.startsWith("GIO ")) {
      long v = l.substring(4).toInt();
      if (v > 1700000000L) { gocUnix = (int64_t)v - (int64_t)(millis() / 1000); Serial.printf("GIO = %ld\n", v); }
    } else if (l == "CAT XOA") { mauCatDinh = tongMauNghe = 0; Serial.println("Da dat lai bo dem cat dinh"); }
    l = "";
  }
}

// ======================================================================== setup / loop
void setup() {
  Serial.begin(115200);
  uint32_t t = millis(); while (!Serial && millis() - t < 2000) delay(10);
  Serial.printf("\n##### TussiPod-5 %s · tram %s\n", PHIEN_BAN_FW, MA_TRAM);
  khoaMau = strcmp(KHOA_TRAM, KHOA_MAU) == 0;
  if (khoaMau) Serial.println("CANH BAO: dang dung KHOA MAU cong khai (khoa_tram_mau.h). Doi khoa that trong khoa_tram.h truoc nghiem thu.");
  pinMode(QUAT, OUTPUT); digitalWrite(QUAT, LOW);
  pinMode(NUT_BD, INPUT_PULLUP); pinMode(NUT_CO, INPUT_PULLUP); pinMode(NUT_KHONG, INPUT_PULLUP);
  pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
  rmtInit(LED_DIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 10000000);
  ledVong(0, 0, 0);

  nvs.begin("tp5", false);
  soLuot = nvs.getUInt("luot", 0); buNhiet = nvs.getFloat("bu", 0.0f); nguongHo = nvs.getFloat("ng", 0.85f);

  Wire.begin(I2C0_SDA, I2C0_SCL, 400000);
  Wire1.begin(I2C1_SDA, I2C1_SCL, 100000);
  coVL = vlKhoiDong();
  coMLX = !isnan(mlxDoc(0x06));

  spiTft.begin(TFT_SCK, -1, TFT_MOSI, TFT_CS);
  tft.init(240, 320); tft.setRotation(0);
  coManHinh = true;                            // ST7789 không đọc lại được; chưa lắp thì vẫn chạy, xem kết quả ở Serial

  for (size_t k = 0; k < impulse_handle_1156522_7.impulse->label_count; k++)
    if (strcmp(impulse_handle_1156522_7.impulse->categories[k], "cough") == 0) chiSoCough = k;
  amThanh = (int16_t*)heap_caps_malloc(sizeof(int16_t) * TAN_SO * GIAY_NGHE, MALLOC_CAP_SPIRAM);
  cuaSo = (float*)heap_caps_malloc(sizeof(float) * CUA_SO, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!cuaSo) cuaSo = (float*)heap_caps_malloc(sizeof(float) * CUA_SO, MALLOC_CAP_SPIRAM);
  bool micOk = khoiMic();

  bool espOk = tc_gui_bat_dau(MA_TRAM, 1);
  if (espOk) esp_now_register_recv_cb(khiNhanGoi);

  Serial.printf("VL6180X %s · MLX90614 %s · micro %s · mo hinh %s · bo nho %s · ESP-NOW %s · luot %lu · bu %.2f · nguong %.2f\n",
                coVL ? "OK" : "KHONG THAY", coMLX ? "OK" : "KHONG THAY", micOk ? "OK" : "LOI", chiSoCough >= 0 ? "OK" : "LOI",
                (amThanh && cuaSo) ? "OK" : "LOI", espOk ? "OK" : "LOI", (unsigned long)soLuot, buNhiet, nguongHo);
  if (!micOk || chiSoCough < 0 || !amThanh || !cuaSo) {
    manHinh(ST77XX_RED, "LOI", !micOk ? "micro" : chiSoCough < 0 ? "mo hinh" : "bo nho");
    for (;;) { ledVong(SANG_LED, 0, 0, 1); delay(500); ledVong(0, 0, 0); delay(500); }
  }
  if (!coMLX) Serial.println("CANH BAO: khong thay MLX90614 - khong do duoc nhiet, khong cho bat dau luot");
  veCho();
}

void loop() {
  lenhUsb();
  bool bd = nutBD.bam(), co = nutCo.bam(), khong = nutKhong.bam();
  uint32_t now = millis();
  if (msQuatTat && (int32_t)(now - msQuatTat) >= 0) { digitalWrite(QUAT, LOW); msQuatTat = 0; }
  if (buoc != CHO && buoc != PHIEU && nutKhong.giu(2000)) { Serial.println("HUY luot (giu KHONG 2 s)"); while (digitalRead(NUT_KHONG) == LOW) delay(10); veCho(); return; }

  switch (buoc) {
    case CHO:
      if (bd) { if (coMLX) batDauDoNhiet(); else { manHinh(ST77XX_RED, "Loi cam bien", "nhiet do"); delay(2000); veCho(); } }
      break;

    case DO_NHIET: {
      static uint32_t msMau = 0;
      if (now - msMau < 100) break;
      msMau = now;
      float tv = mlxDoc(0x07);
      int kc = coVL ? vlKhoangCach() : 30;
      if (!coVL && now - msBuoc < 3000) break;  // không có VL6180X: chờ 3 s cho người dùng đặt trán
      if (doNhiet.them(kc, tv)) {
        nhietTho = doNhiet.trung_vi(); tX10 = tp5::nhiet_x10(nhietTho + buNhiet);
        char b[24]; snprintf(b, sizeof b, "%d.%d C", tX10 / 10, tX10 % 10); dongDuoi(b, ST77XX_GREEN);
        delay(800);
        nghe();
        veCau();
      } else if (now - msBuoc > MS_DO_NHIET_TOI_DA) {
        Serial.println("HUY luot: qua 20 s chua do duoc nhiet");
        manHinh(ST77XX_BLACK, "Chua do duoc", "Thu lai nhe"); delay(2000); veCho();
      } else if (coVL) {
        static int kcCu = -2;
        if ((kc < doNhiet.kc_min) != (kcCu < doNhiet.kc_min) || (kc > doNhiet.kc_max) != (kcCu > doNhiet.kc_max)) {
          dongDuoi(kc < 0 || kc > doNhiet.kc_max ? "Lai gan hon" : kc < doNhiet.kc_min ? "Lui ra mot chut" : "Giu yen...");
          kcCu = kc;
        }
      }
      break;
    }

    case NGHE: break;                           // nghe() chạy trọn trong DO_NHIET

    case HOI:
      if (co || khong) {
        cauHoi.tra_loi(co);
        msBuoc = now;
        if (cauHoi.xong()) raPhieu(); else veCau();
      } else if (now - msBuoc > MS_HOI_TOI_DA) {
        Serial.println("HUY luot: qua 30 s khong tra loi"); veCho();
      }
      break;

    case PHIEU:
      if (bd || now - msBuoc > MS_PHIEU) veCho();
      break;
  }
  delay(5);
}
