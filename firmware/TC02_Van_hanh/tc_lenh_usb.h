// Lệnh qua cổng USB (Serial 115200) để lấy nhật ký flash về máy tính — dùng chung cho TC-01 và TC-02.
// Máy tính dùng tools/v3/lay_nhat_ky.py (gửi lệnh, nhận, kiểm SHA-256, tách thành các tệp CSV như trên thẻ nhớ cũ).
//
//   NK?          → "NK INFO sector=<n> hien=<s> seq=<q> stt_ke=<k> hong_khi_mo=<h> loi_ghi=<e>"
//   NK DUMP      → "NK BEGIN" | mỗi bản ghi một dòng "D|<stt>|<loai>|<ngay>|<noi_dung>" | "NK END <so_dong> <sha256>"
//                  sha256 (hex) tính trên đúng các byte của mọi dòng "D|…\n" đã in, theo thứ tự.
//   NK XOA       → "NK MA <6 chữ số>" (mã ngẫu nhiên, hiệu lực 60 giây)
//   NK XOA <mã>  → xoá toàn bộ nhật ký; trả "NK DA XOA" hoặc "NK SAI MA". Hai bước để không xoá nhầm.
// Mỗi dòng lệnh kết thúc bằng '\n'. Các dòng khác Serial in ra (theo dõi) không bắt đầu bằng "NK " hoặc "D|".
#pragma once
#include <Arduino.h>
#include "mbedtls/sha256.h"
#include "tc_nhat_ky_flash.h"

static String tcl_dong;
static uint32_t tcl_ma = 0, tcl_ma_luc = 0;
static SemaphoreHandle_t tcl_khoa_nk = nullptr;     // dùng chung với tác vụ ghi nhật ký (truyền vào khi khởi tạo)

inline void tc_lenh_usb_bat_dau(SemaphoreHandle_t khoa) { tcl_khoa_nk = khoa; }

static void tcl_dump(TcNhatKyFlash &nk) {
  mbedtls_sha256_context c; mbedtls_sha256_init(&c); mbedtls_sha256_starts(&c, 0);
  Serial.println("NK BEGIN");
  uint32_t n = 0;
  xSemaphoreTake(tcl_khoa_nk, portMAX_DELAY);
  nk.doc_tat_ca([&](const TcBanGhi &r) {
    char dau[48];
    int k = snprintf(dau, sizeof dau, "D|%lu|%u|%lu|", (unsigned long)r.stt, (unsigned)r.loai, (unsigned long)r.ngay);
    Serial.write((const uint8_t *)dau, k); Serial.write((const uint8_t *)r.noi_dung, r.dai); Serial.write('\n');
    mbedtls_sha256_update(&c, (const uint8_t *)dau, k); mbedtls_sha256_update(&c, (const uint8_t *)r.noi_dung, r.dai);
    mbedtls_sha256_update(&c, (const uint8_t *)"\n", 1);
    if (++n % 200 == 0) delay(1);           // nhường CPU, giữ watchdog
    return true;
  });
  xSemaphoreGive(tcl_khoa_nk);
  uint8_t h[32]; mbedtls_sha256_finish(&c, h); mbedtls_sha256_free(&c);
  char hex[65]; for (int i = 0; i < 32; i++) sprintf(hex + 2 * i, "%02x", h[i]);
  Serial.printf("NK END %lu %s\n", (unsigned long)n, hex);
}

// Gọi thường xuyên trong loop(). Trả true nếu vừa xử lý một lệnh NK. Dòng không phải lệnh NK được trả về qua
// *khac (nếu khác nullptr) để sketch tự xử lý, ví dụ lệnh bật truyền âm thanh của TC-02.
inline bool tc_lenh_usb_xu_ly(TcNhatKyFlash &nk, String *khac = nullptr) {
  while (Serial.available()) {
    char ch = (char)Serial.read();
    if (ch == '\r') continue;
    if (ch != '\n') { if (tcl_dong.length() < 64) tcl_dong += ch; continue; }
    String d = tcl_dong; tcl_dong = ""; d.trim();
    if (d == "NK?") {
      Serial.printf("NK INFO sector=%lu hien=%lu seq=%lu stt_ke=%lu hong_khi_mo=%lu loi_ghi=%lu\n",
                    (unsigned long)nk.so_sector, (unsigned long)nk.sector_hien, (unsigned long)nk.seq_hien,
                    (unsigned long)nk.stt_ke, (unsigned long)nk.ban_ghi_hong_khi_mo, (unsigned long)nk.loi_ghi);
      return true;
    }
    if (d == "NK DUMP") { tcl_dump(nk); return true; }
    if (d == "NK XOA") {
      tcl_ma = 100000 + (esp_random() % 900000); tcl_ma_luc = millis();
      Serial.printf("NK MA %06lu\n", (unsigned long)tcl_ma); return true;
    }
    if (d.startsWith("NK XOA ")) {
      uint32_t ma = (uint32_t)d.substring(7).toInt();
      if (tcl_ma && ma == tcl_ma && millis() - tcl_ma_luc < 60000) {
        xSemaphoreTake(tcl_khoa_nk, portMAX_DELAY); bool ok = nk.xoa_het(); xSemaphoreGive(tcl_khoa_nk);
        tcl_ma = 0; Serial.println(ok ? "NK DA XOA" : "NK LOI XOA");
      } else Serial.println("NK SAI MA");
      return true;
    }
    if (khac) *khac = d;                     // dòng khác: để sketch tự xử lý
    return false;
  }
  return false;
}
