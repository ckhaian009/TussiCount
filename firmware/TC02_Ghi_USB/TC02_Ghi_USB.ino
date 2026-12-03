/*
  TC02_Ghi_USB — TC-02 truyền âm thanh qua cáp USB về máy tính (Protocol 2.0, Mục V.2 và VI.1).
  Dùng khi không có thẻ nhớ dùng được (28/11/2026). Máy tính ghi WAV bằng tools/v3/ghi_usb.py.
  Bo: ESP32-S3 N16R8 ("ESP32S3 Dev Module"), Arduino-ESP32 core 3.x, USB CDC On Boot: Enabled.
  Cắm cáp vào cổng USB của bo (cổng Serial Monitor vẫn dùng). Không cần thẻ nhớ, không cần sạc dự phòng.

  Phần thu âm và quy đổi mẫu GIỐNG HỆT TC02_Hieu_chuan 1.3: 16 kHz, kênh trái, đọc 32 bit,
  mẫu 16 bit = (raw × HE_SO_KHUECH_DAI) >> 16, chặn trong giới hạn 16 bit, HE_SO_KHUECH_DAI = 4.
  Chỉ khác: mẫu được gửi qua USB thay vì ghi thẻ.

  Gói tin (little-endian), mỗi gói 512 mẫu = 32 ms:
    "TC2A" | seq u32 | tran_bo_dem u32 | cat_dinh u32 | n u16 | n × int16 | adler32 u32 (tính trên mọi byte từ seq đến hết mẫu)
  Máy tính phát hiện gói mất (seq nhảy) hoặc hỏng (adler32 sai) và ghi lại trong nhật ký.
*/
#include <Arduino.h>
#include "driver/i2s_std.h"

#define MIC_SCK 4
#define MIC_WS 5
#define MIC_SD 6

static const uint32_t TAN_SO_MAU = 16000;
static const int32_t HE_SO_KHUECH_DAI = 4;
static const char *PHIEN_BAN = "ghi-usb-1.1";
static const uint16_t N = 512;

static i2s_chan_handle_t rx = NULL;
static volatile uint32_t tranBoDem = 0;
static int32_t vao[N];

static uint8_t goi[4 + 4 + 4 + 4 + 2 + N * 2 + 4];
static uint32_t seq = 0, catDinh = 0;

static bool IRAM_ATTR khiTran(i2s_chan_handle_t h, i2s_event_data_t *e, void *u) {
  tranBoDem++;
  return false;
}

static uint32_t adler32(const uint8_t *p, size_t n) {
  uint32_t a = 1, b = 0;
  while (n) {
    size_t k = n > 3800 ? 3800 : n;
    n -= k;
    while (k--) { a += *p++; b += a; }
    a %= 65521; b %= 65521;
  }
  return (b << 16) | a;
}

static void khoiI2S() {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  cc.dma_desc_num = 32;
  cc.dma_frame_num = 1000;
  i2s_new_channel(&cc, NULL, &rx);
  i2s_std_config_t sc = {
    .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(TAN_SO_MAU),
    .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO),
    .gpio_cfg = {
      .mclk = I2S_GPIO_UNUSED,
      .bclk = (gpio_num_t)MIC_SCK,
      .ws = (gpio_num_t)MIC_WS,
      .dout = I2S_GPIO_UNUSED,
      .din = (gpio_num_t)MIC_SD,
      .invert_flags = { .mclk_inv = false, .bclk_inv = false, .ws_inv = false },
    },
  };
  sc.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;
  i2s_channel_init_std_mode(rx, &sc);
  i2s_event_callbacks_t cb = {};
  cb.on_recv_q_ovf = khiTran;
  i2s_channel_register_event_callback(rx, &cb, NULL);
  i2s_channel_enable(rx);
}

void setup() {
#if ARDUINO_USB_MODE
  Serial.setTxBufferSize(65536);   // 1.1: 2 s bộ đệm gửi (1.0: 16 KB ≈ 0,5 s, mất 2 lần × 3 gói trong 19 phút khi Mac đọc chậm)
#endif
  Serial.begin(115200);
  khoiI2S();
  uint32_t t0 = millis();
  size_t n;
  while (millis() - t0 < 500) i2s_channel_read(rx, vao, sizeof(vao), &n, portMAX_DELAY);   // bỏ 0,5 s đầu
  memcpy(goi, "TC2A", 4);
}

void loop() {
  size_t n = 0;
  i2s_channel_read(rx, vao, sizeof(vao), &n, portMAX_DELAY);
  uint16_t m = n / 4;
  int16_t *ra = (int16_t *)(goi + 18);
  for (uint16_t i = 0; i < m; i++) {
    int32_t v = (int32_t)(((int64_t)vao[i] * HE_SO_KHUECH_DAI) >> 16);
    if (v > 32767) { v = 32767; catDinh++; }
    else if (v < -32768) { v = -32768; catDinh++; }
    ra[i] = (int16_t)v;
  }
  uint32_t t = tranBoDem;
  memcpy(goi + 4, &seq, 4);
  memcpy(goi + 8, &t, 4);
  memcpy(goi + 12, &catDinh, 4);
  memcpy(goi + 16, &m, 2);
  size_t dai = 18 + (size_t)m * 2;
  uint32_t ck = adler32(goi + 4, dai - 4);
  memcpy(goi + dai, &ck, 4);
  seq++;
  if (Serial) Serial.write(goi, dai + 4);   // máy tính đọc chậm thì lệnh ghi chờ tối đa ~100 ms; bộ đệm DMA 2 s vẫn giữ mẫu

  // máy tính gửi '?' thì trả lời phiên bản (trong một gói chữ riêng, bắt đầu bằng "TC2I")
  while (Serial.available()) {
    if (Serial.read() == '?') {
      char s[80];
      int k = snprintf(s, sizeof(s), "TC2I%s|%lu|%d\n", PHIEN_BAN, (unsigned long)TAN_SO_MAU, (int)HE_SO_KHUECH_DAI);
      Serial.write((uint8_t *)s, k);
    }
  }
}
