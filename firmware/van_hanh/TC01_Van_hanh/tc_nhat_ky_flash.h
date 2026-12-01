// Nhật ký vận hành trên bộ nhớ flash của chip (thay thẻ nhớ, quyết định 30/11/2026) — dùng chung cho TC-01 và TC-02.
//
// Bố cục: một phân vùng dữ liệu (phân vùng "ffat" 9,9 MB của sơ đồ "16M Flash (3MB APP/9.9MB FATFS)") được chia thành
// các sector 4096 byte, ghi nối tiếp và quay vòng (đầy thì xoá sector cũ nhất). Với ~100 KB/ngày, giữ được khoảng 3 tháng.
//
//   Đầu sector (16 byte): "TCNK" | so_thu_tu u32 | ~so_thu_tu u32 | 0xFFFFFFFF
//   Bản ghi (căn 4 byte):  0xA5 | loai u8 | dai u16 | stt u32 | ngay u32 | noi_dung[dai] | crc32 u32 | đệm 0xFF
//     loai: loại tệp CSV (0 su_kien, 1 diem, 2 moi_phut, 3 dong_bo, …); ngay: YYYYMMDD của tệp đích; stt: số thứ tự
//     toàn cục của bản ghi (tăng dần, không lặp); crc32 (IEEE) tính trên loai | dai | stt | ngay | noi_dung.
//
// Mất điện giữa chừng: bản ghi ghi dở có crc sai (hoặc đầu bản ghi không hợp lệ). Khi khởi động lại, mở() quét sector
// mới nhất: dừng ở bản ghi hỏng đầu tiên, KHÔNG ghi đè lên nó, chuyển sang sector kế tiếp. Mọi bản ghi đã ghi trọn
// trước khi mất điện được giữ; bản ghi hỏng không bao giờ được đọc ra (doc_tat_ca() bỏ qua phần sau chỗ hỏng của sector).
// Xoá sector bị ngắt giữa chừng: sector không có đầu hợp lệ thì bị bỏ qua và sẽ được xoá lại khi đến lượt dùng.
//
// Phần lõi không phụ thuộc ESP32 (giao diện TcFlashIO), nên chạy được trên máy tính để thử mất điện
// (firmware/kiem_thu_may_tinh/test_nhat_ky_flash.cpp). Trên ESP32: tc_flash_io_esp32() ở cuối tệp.
#pragma once
#include <stdint.h>
#include <string.h>
#include <stddef.h>

static const uint32_t TCNK_SECTOR = 4096;
static const uint32_t TCNK_DAU = 16;
static const uint16_t TCNK_DAI_MAX = 480;

struct TcFlashIO {
  bool (*doc)(uint32_t off, void *buf, size_t n);
  bool (*ghi)(uint32_t off, const void *buf, size_t n);
  bool (*xoa)(uint32_t off);                 // xoá một sector bắt đầu tại off (về 0xFF)
  uint32_t kich_thuoc;                       // byte, bội số của TCNK_SECTOR
};

struct TcBanGhi { uint8_t loai; uint16_t dai; uint32_t stt; uint32_t ngay; const char *noi_dung; };

static inline uint32_t tcnk_crc32(uint32_t crc, const uint8_t *p, size_t n) {
  crc = ~crc;
  while (n--) { crc ^= *p++; for (int k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u))); }
  return ~crc;
}

class TcNhatKyFlash {
 public:
  // Thống kê của lần mở gần nhất
  uint32_t so_sector = 0, sector_hien = 0, ghi_tai = 0, seq_hien = 0, stt_ke = 1;
  uint32_t ban_ghi_hong_khi_mo = 0, sector_khong_dau = 0, loi_ghi = 0;
  bool san_sang = false;

  bool mo(const TcFlashIO &io) {
    io_ = io; san_sang = false; ban_ghi_hong_khi_mo = 0; sector_khong_dau = 0;
    so_sector = io.kich_thuoc / TCNK_SECTOR;
    if (so_sector < 2) return false;
    bool co = false; uint32_t seqMax = 0, sMax = 0;
    for (uint32_t s = 0; s < so_sector; s++) {
      uint32_t q;
      if (!dau_hop_le(s, &q)) { sector_khong_dau++; continue; }
      if (!co || q > seqMax) { co = true; seqMax = q; sMax = s; }
    }
    if (!co) {                               // phân vùng trống hoặc chưa định dạng: bắt đầu ở sector 0
      if (!mo_sector(0, 1)) return false;
      stt_ke = 1; san_sang = true; return true;
    }
    sector_hien = sMax; seq_hien = seqMax;
    uint32_t cuoi = TCNK_DAU, sttCuoi = 0; bool hong = false;
    quet<KhongGoi>(sMax, &cuoi, &sttCuoi, &hong, nullptr, nullptr);
    if (sttCuoi == 0) sttCuoi = stt_cuoi_cua_sector_truoc(sMax, seqMax);
    stt_ke = sttCuoi + 1;
    if (hong) {                              // bản ghi dở do mất điện: bỏ phần còn lại của sector này
      ban_ghi_hong_khi_mo++;
      if (!sang_sector_moi()) return false;
    } else {
      ghi_tai = cuoi;
    }
    san_sang = true; return true;
  }

  // Ghi một dòng; trả về stt của bản ghi, 0 nếu lỗi.
  uint32_t ghi(uint8_t loai, uint32_t ngay, const char *s, uint16_t dai) {
    if (!san_sang) return 0;
    if (dai > TCNK_DAI_MAX) dai = TCNK_DAI_MAX;
    uint32_t tong = can4(12 + (uint32_t)dai + 4);
    if (ghi_tai + tong > TCNK_SECTOR) { if (!sang_sector_moi()) { loi_ghi++; return 0; } }
    uint8_t b[12 + TCNK_DAI_MAX + 4 + 3];
    memset(b, 0xFF, sizeof b);
    uint32_t stt = stt_ke;
    b[0] = 0xA5; b[1] = loai; b[2] = (uint8_t)dai; b[3] = (uint8_t)(dai >> 8);
    w32(b + 4, stt); w32(b + 8, ngay);
    memcpy(b + 12, s, dai);
    uint32_t crc = tcnk_crc32(0, b + 1, 11 + (size_t)dai);
    w32(b + 12 + dai, crc);
    uint32_t off = sector_hien * TCNK_SECTOR + ghi_tai;
    if (!io_.ghi(off, b, tong)) {            // lỗi ghi: bỏ sector này, sang sector mới (không ghi lại vào vùng hỏng)
      loi_ghi++; ghi_tai = TCNK_SECTOR; return 0;
    }
    ghi_tai += tong; stt_ke++;
    return stt;
  }

  // Duyệt mọi bản ghi hợp lệ theo thứ tự thời gian (sector cũ → mới). cb(const TcBanGhi&) trả false để dừng.
  template <typename F> uint32_t doc_tat_ca(F cb) {
    uint32_t dem = 0, qTruoc = 0; bool dau = true;
    for (;;) {                               // mỗi vòng lấy sector có số thứ tự nhỏ nhất còn lớn hơn qTruoc
      bool co = false; uint32_t qMin = 0, sMin = 0;
      for (uint32_t s = 0; s < so_sector; s++) {
        uint32_t q; if (!dau_hop_le(s, &q)) continue;
        if (!dau && q <= qTruoc) continue;
        if (!co || q < qMin) { co = true; qMin = q; sMin = s; }
      }
      if (!co) break;
      dau = false; qTruoc = qMin;
      uint32_t c, st; bool h, dung = false;
      quet(sMin, &c, &st, &h, &cb, &dung, &dem);
      if (dung) break;
    }
    return dem;
  }

  bool xoa_het() {
    for (uint32_t s = 0; s < so_sector; s++) if (!io_.xoa(s * TCNK_SECTOR)) return false;
    return mo(io_);
  }

 private:
  TcFlashIO io_{};

  static uint32_t can4(uint32_t x) { return (x + 3u) & ~3u; }
  static void w32(uint8_t *p, uint32_t v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; }
  static uint32_t r32(const uint8_t *p) { return p[0] | (p[1] << 8) | (p[2] << 16) | ((uint32_t)p[3] << 24); }

  bool dau_hop_le(uint32_t s, uint32_t *q) {
    uint8_t d[16];
    if (!io_.doc(s * TCNK_SECTOR, d, 16)) return false;
    if (memcmp(d, "TCNK", 4) != 0) return false;
    uint32_t a = r32(d + 4), b = r32(d + 8);
    if (a != ~b || a == 0xFFFFFFFFu) return false;
    *q = a; return true;
  }

  bool mo_sector(uint32_t s, uint32_t seq) {
    if (!io_.xoa(s * TCNK_SECTOR)) return false;
    uint8_t d[16]; memcpy(d, "TCNK", 4); w32(d + 4, seq); w32(d + 8, ~seq); w32(d + 12, 0xFFFFFFFFu);
    if (!io_.ghi(s * TCNK_SECTOR, d, 16)) return false;
    sector_hien = s; seq_hien = seq; ghi_tai = TCNK_DAU; return true;
  }

  bool sang_sector_moi() {
    for (uint32_t thu = 1; thu <= so_sector; thu++) {
      uint32_t s = (sector_hien + thu) % so_sector;
      if (mo_sector(s, seq_hien + 1)) return true;
      loi_ghi++;
    }
    return false;
  }

  // stt của bản ghi hợp lệ cuối cùng trong các sector cũ hơn qHien (lùi dần qua các sector rỗng hoặc hỏng từ đầu)
  uint32_t stt_cuoi_cua_sector_truoc(uint32_t sHien, uint32_t qHien) {
    uint32_t qTren = qHien;
    for (uint32_t lan = 0; lan < so_sector; lan++) {
      bool co = false; uint32_t qBest = 0, sBest = 0;
      for (uint32_t s = 0; s < so_sector; s++) {
        if (s == sHien) continue;
        uint32_t q; if (!dau_hop_le(s, &q) || q >= qTren) continue;
        if (!co || q > qBest) { co = true; qBest = q; sBest = s; }
      }
      if (!co) return 0;
      uint32_t c, st = 0; bool h;
      quet<KhongGoi>(sBest, &c, &st, &h, nullptr, nullptr);
      if (st) return st;
      qTren = qBest;
    }
    return 0;
  }

  // Quét bản ghi trong sector s. cuoi: vị trí ngay sau bản ghi hợp lệ cuối; sttCuoi: stt của nó (0 nếu không có);
  // hong = true khi gặp vùng không phải 0xFF nhưng không phải bản ghi hợp lệ.
  typedef bool (*KhongGoi)(const TcBanGhi &);
  template <typename F>
  void quet(uint32_t s, uint32_t *cuoi, uint32_t *sttCuoi, bool *hong, F *cb, bool *dung, uint32_t *dem = nullptr) {
    *cuoi = TCNK_DAU; *sttCuoi = 0; *hong = false;
    uint32_t vt = TCNK_DAU;
    uint8_t b[12 + TCNK_DAI_MAX + 4 + 3];
    while (vt + 16 <= TCNK_SECTOR) {
      if (!io_.doc(s * TCNK_SECTOR + vt, b, 12)) { *hong = true; return; }
      if (b[0] == 0xFF) {                    // có thể là vùng trống: kiểm thêm 12 byte đều 0xFF
        bool trong = true; for (int k = 0; k < 12; k++) if (b[k] != 0xFF) trong = false;
        if (!trong) *hong = true;
        return;
      }
      uint16_t dai = b[2] | (b[3] << 8);
      if (b[0] != 0xA5 || dai > TCNK_DAI_MAX) { *hong = true; return; }
      uint32_t tong = can4(12 + (uint32_t)dai + 4);
      if (vt + tong > TCNK_SECTOR) { *hong = true; return; }
      if (!io_.doc(s * TCNK_SECTOR + vt + 12, b + 12, dai + 4)) { *hong = true; return; }
      uint32_t crc = tcnk_crc32(0, b + 1, 11 + (size_t)dai);
      if (crc != r32(b + 12 + dai)) { *hong = true; return; }
      uint32_t stt = r32(b + 4);
      if (cb && dung) {
        char tam[TCNK_DAI_MAX + 1]; memcpy(tam, b + 12, dai); tam[dai] = 0;
        TcBanGhi r{b[1], dai, stt, r32(b + 8), tam};
        if (dem) (*dem)++;
        if (!(*cb)(r)) { *dung = true; return; }
      }
      *sttCuoi = stt; vt += tong; *cuoi = vt;
    }
  }
};

#if defined(ARDUINO_ARCH_ESP32)
#include "esp_partition.h"
static const esp_partition_t *tcnk_pv = nullptr;
static bool tcnk_doc(uint32_t o, void *b, size_t n) { return esp_partition_read(tcnk_pv, o, b, n) == ESP_OK; }
static bool tcnk_ghi(uint32_t o, const void *b, size_t n) { return esp_partition_write(tcnk_pv, o, b, n) == ESP_OK; }
static bool tcnk_xoa(uint32_t o) { return esp_partition_erase_range(tcnk_pv, o, TCNK_SECTOR) == ESP_OK; }
// Phân vùng dữ liệu FAT ("ffat"); KHÔNG gắn FATFS lên phân vùng này.
static inline bool tc_flash_io_esp32(TcFlashIO *io) {
  tcnk_pv = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_FAT, nullptr);
  if (!tcnk_pv) return false;
  io->doc = tcnk_doc; io->ghi = tcnk_ghi; io->xoa = tcnk_xoa;
  io->kich_thuoc = (tcnk_pv->size / TCNK_SECTOR) * TCNK_SECTOR;
  return true;
}
#endif
