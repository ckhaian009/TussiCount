/*
  TP5_Kiem_phan_cung — kiểm tra phần cứng TussiPod-5 trên bàn (việc fk29).
  Bo: ESP32-S3 ("ESP32S3 Dev Module"), Arduino-ESP32 core 3.x, USB CDC On Boot: Enabled. Không cần thư viện ngoài.

  Nối dây theo Hồ sơ mục 10.3:
    INMP441       SCK→GPIO4  WS→GPIO5  SD→GPIO6  L/R→GND  VDD→3V3
    VL6180X 0x29  SDA→GPIO8  SCL→GPIO9  VIN→3V3  GND        (bus I2C 0, 400 kHz)
    MLX90614 0x5A SDA→GPIO1  SCL→GPIO2  VIN→3V3  GND        (bus I2C 1, 100 kHz)
    WS2812B       DIN→GPIO10 qua 330 Ω, 5V, GND
    MOSFET quạt   SIG→GPIO11, VIN 5V, GND
    Nút           BẮT ĐẦU→GPIO7, CÓ→GPIO12, KHÔNG→GPIO13 (chân kia về GND)
    (ST7789 GPIO14–18, 21 kiểm tra riêng sau, cần thư viện màn hình.)

  Mỗi giây: quét 2 bus I2C, đọc mã chip VL6180X (phải là 0xB4), nhiệt độ MLX90614, mức âm micro.
  Chạy 15 phút rồi in kết luận: 0x29 thấy trên Wire và 0x5A thấy trên Wire1 ở mọi lần quét = ĐẠT.
  Nút BẮT ĐẦU: bật/tắt quạt. Nút CÓ: đổi màu LED đầu vòng. Nút KHÔNG: in tổng kết ngay.
*/
#include <Arduino.h>
#include <Wire.h>
#include "driver/i2s_std.h"

#define MIC_SCK 4
#define MIC_WS 5
#define MIC_SD 6
#define I2C0_SDA 8
#define I2C0_SCL 9
#define I2C1_SDA 1
#define I2C1_SCL 2
#define LED_DIN 10
#define QUAT 11
#define NUT_BD 7
#define NUT_CO 12
#define NUT_KHONG 13

static const uint32_t THOI_GIAN_THU_MS = 15UL * 60UL * 1000UL;
static i2s_chan_handle_t rx = NULL;
static int32_t vao[512];

static uint32_t soLan = 0, thay29 = 0, thay5A = 0, dungID = 0, lanDau = 0;
static bool quatBat = false, daKetLuan = false;
static uint8_t mau = 0;

static bool coThietBi(TwoWire &w, uint8_t a) {
  w.beginTransmission(a);
  return w.endTransmission() == 0;
}

static String quet(TwoWire &w) {
  String s;
  for (uint8_t a = 1; a < 127; a++)
    if (coThietBi(w, a)) { char b[8]; snprintf(b, sizeof(b), " 0x%02X", a); s += b; }
  return s.length() ? s : String(" (không thấy gì)");
}

static int docIdVL6180X() {        // thanh ghi 16 bit 0x0000 = IDENTIFICATION__MODEL_ID, phải là 0xB4
  Wire.beginTransmission(0x29);
  Wire.write(0x00); Wire.write(0x00);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom((uint8_t)0x29, (uint8_t)1) != 1) return -1;
  return Wire.read();
}

static float docNhietMLX(uint8_t reg) {   // 0x06 = môi trường, 0x07 = vật (trán)
  Wire1.beginTransmission(0x5A);
  Wire1.write(reg);
  if (Wire1.endTransmission(false) != 0) return NAN;
  if (Wire1.requestFrom((uint8_t)0x5A, (uint8_t)3) != 3) return NAN;
  uint16_t v = Wire1.read() | (Wire1.read() << 8);
  Wire1.read();                       // PEC, bỏ qua
  if (v & 0x8000) return NAN;
  return v * 0.02f - 273.15f;
}

static void khoiMic() {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  i2s_new_channel(&cc, NULL, &rx);
  i2s_std_config_t sc = {
    .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(16000),
    .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO),
    .gpio_cfg = {
      .mclk = I2S_GPIO_UNUSED, .bclk = (gpio_num_t)MIC_SCK, .ws = (gpio_num_t)MIC_WS,
      .dout = I2S_GPIO_UNUSED, .din = (gpio_num_t)MIC_SD,
      .invert_flags = { .mclk_inv = false, .bclk_inv = false, .ws_inv = false },
    },
  };
  sc.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;
  i2s_channel_init_std_mode(rx, &sc);
  i2s_channel_enable(rx);
}

static float mucMic() {            // mức RMS dBFS sau quy đổi như TC-02 (hệ số 4)
  size_t n = 0;
  double tong = 0, tb = 0; int dem = 0;
  for (int k = 0; k < 4; k++) {
    i2s_channel_read(rx, vao, sizeof(vao), &n, 100);
    for (size_t i = 0; i < n / 4; i++) {
      int32_t v = (int32_t)(((int64_t)vao[i] * 4) >> 16);
      v = constrain(v, -32768, 32767);
      tb += v; tong += (double)v * v; dem++;
    }
  }
  if (!dem) return NAN;
  tb /= dem;
  double rms = sqrt(tong / dem - tb * tb);
  return 20 * log10(rms / 32768.0 + 1e-9);
}

static void ketLuan() {
  Serial.println("\n===== KẾT LUẬN =====");
  Serial.printf("Số lần quét: %lu (%.1f phút)\n", (unsigned long)soLan, (millis() - lanDau) / 60000.0);
  Serial.printf("VL6180X 0x29 trên Wire  (GPIO8/9):  thấy %lu/%lu, mã chip đúng 0xB4 %lu lần\n",
                (unsigned long)thay29, (unsigned long)soLan, (unsigned long)dungID);
  Serial.printf("MLX90614 0x5A trên Wire1 (GPIO1/2): thấy %lu/%lu\n", (unsigned long)thay5A, (unsigned long)soLan);
  bool dat = soLan > 0 && thay29 == soLan && thay5A == soLan && dungID == soLan;
  Serial.println(dat ? "ĐẠT: 0 lần rớt trên cả hai bus." : "KHÔNG ĐẠT: có lần rớt hoặc sai mã chip. Kiểm tra dây SDA/SCL, 3V3, GND.");
}

void setup() {
  Serial.begin(115200);
  uint32_t t = millis();
  while (!Serial && millis() - t < 3000) delay(10);
  pinMode(QUAT, OUTPUT); digitalWrite(QUAT, LOW);
  pinMode(NUT_BD, INPUT_PULLUP); pinMode(NUT_CO, INPUT_PULLUP); pinMode(NUT_KHONG, INPUT_PULLUP);
  Wire.begin(I2C0_SDA, I2C0_SCL, 400000);
  Wire1.begin(I2C1_SDA, I2C1_SCL, 100000);
  khoiMic();
  rgbLedWrite(LED_DIN, 0, 0, 40);   // LED đầu vòng: xanh dương = đã chạy
  Serial.println("TP5_Kiem_phan_cung. Quét 15 phút. BẮT ĐẦU = quạt, CÓ = đổi màu LED, KHÔNG = kết luận ngay.");
  Serial.print("Wire  (GPIO8/9):"); Serial.println(quet(Wire));
  Serial.print("Wire1 (GPIO1/2):"); Serial.println(quet(Wire1));
  lanDau = millis();
}

void loop() {
  static uint32_t msQuet = 0;
  static bool truocBD = HIGH, truocCO = HIGH, truocK = HIGH;
  uint32_t now = millis();

  bool bd = digitalRead(NUT_BD), co = digitalRead(NUT_CO), k = digitalRead(NUT_KHONG);
  if (truocBD == HIGH && bd == LOW) { quatBat = !quatBat; digitalWrite(QUAT, quatBat); Serial.printf("Nút BẮT ĐẦU: quạt %s\n", quatBat ? "BẬT" : "TẮT"); }
  if (truocCO == HIGH && co == LOW) {
    mau = (mau + 1) % 3;
    rgbLedWrite(LED_DIN, mau == 0 ? 40 : 0, mau == 1 ? 40 : 0, mau == 2 ? 40 : 0);
    Serial.printf("Nút CÓ: LED đầu vòng %s\n", mau == 0 ? "ĐỎ" : mau == 1 ? "XANH LÁ" : "XANH DƯƠNG");
  }
  if (truocK == HIGH && k == LOW) { Serial.println("Nút KHÔNG"); ketLuan(); }
  truocBD = bd; truocCO = co; truocK = k;

  if (!daKetLuan && now - msQuet >= 1000) {
    msQuet = now;
    soLan++;
    bool a = coThietBi(Wire, 0x29), b = coThietBi(Wire1, 0x5A);
    int id = a ? docIdVL6180X() : -1;
    if (a) thay29++;
    if (b) thay5A++;
    if (id == 0xB4) dungID++;
    float tMT = b ? docNhietMLX(0x06) : NAN, tVat = b ? docNhietMLX(0x07) : NAN;
    float db = mucMic();
    if (soLan <= 10 || soLan % 10 == 0 || !a || !b)
      Serial.printf("[%4lu s] 0x29:%s id=0x%02X  0x5A:%s  nhiệt MT %.2f °C, vật %.2f °C  micro %.1f dBFS\n",
                    (unsigned long)((now - lanDau) / 1000), a ? "có" : "RỚT", id < 0 ? 0 : id, b ? "có" : "RỚT",
                    tMT, tVat, db);
    if (now - lanDau >= THOI_GIAN_THU_MS) { daKetLuan = true; ketLuan(); }
  }
  delay(5);
}
