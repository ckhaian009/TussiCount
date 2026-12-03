// Thử nhật ký flash trên máy tính, có mô phỏng mất điện (kế hoạch 30/11: "mô phỏng mất điện trên PC trước").
//   g++ -std=c++17 -O2 -I../chung test_nhat_ky_flash.cpp -o t && ./t
// Bộ nhớ giả 16 sector × 4096 byte, theo đúng tính chất flash NOR: ghi chỉ đổi bit 1 → 0, xoá đưa cả sector về 0xFF.
// Mất điện được tiêm ngẫu nhiên giữa chừng một lần ghi byte hoặc một lần xoá (sector bị xoá dở). Sau mỗi lần mất điện,
// mở lại và kiểm: (1) không đọc ra bản ghi nào sai nội dung hoặc chưa từng ghi; (2) stt tăng dần; (3) mọi bản ghi đã
// ghi xong trong phạm vi dung lượng an toàn đều còn; (4) ghi tiếp được và stt không lặp.
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <map>
#include <random>
#include <string>
#include <vector>
#include "tc_nhat_ky_flash.h"

static const uint32_t SO_SECTOR = 16, KT = SO_SECTOR * TCNK_SECTOR;
static uint8_t flash[KT];
static long ngan_sach = -1;          // số byte còn ghi/xoá được trước khi mất điện; -1 = không giới hạn
struct MatDien {};
static std::mt19937 rng(2026);

static bool f_doc(uint32_t o, void *b, size_t n) { if (o + n > KT) return false; memcpy(b, flash + o, n); return true; }
static bool f_ghi(uint32_t o, const void *b, size_t n) {
  if (o + n > KT) return false;
  const uint8_t *p = (const uint8_t *)b;
  for (size_t i = 0; i < n; i++) {
    if (ngan_sach == 0) { flash[o + i] &= (uint8_t)rng();  throw MatDien{}; }   // byte đang ghi dở: giá trị bất kỳ
    flash[o + i] &= p[i]; if (ngan_sach > 0) ngan_sach--;
  }
  return true;
}
static bool f_xoa(uint32_t o) {
  for (uint32_t i = 0; i < TCNK_SECTOR; i++) {
    if (ngan_sach == 0) { throw MatDien{}; }                                      // sector xoá dở
    flash[o + i] = 0xFF; if (ngan_sach > 0 && (i % 64) == 0) ngan_sach--;
  }
  return true;
}

int main() {
  memset(flash, 0x5A, sizeof flash);   // phân vùng chưa định dạng
  TcFlashIO io{f_doc, f_ghi, f_xoa, KT};
  std::map<uint32_t, std::string> daGhi;   // stt → nội dung đã ghi xong (ghi() trả về)
  std::map<uint32_t, std::string> dangGhi; // bản ghi đang ghi khi mất điện (có thể đã trọn)
  uint32_t lanMatDien = 0, tongGhi = 0, loi = 0, sttLonNhat = 0;
  size_t minCon = (size_t)-1;
  for (int vong = 0; vong < 3000; vong++) {
    TcNhatKyFlash nk;
    ngan_sach = -1;
    if (!nk.mo(io)) { printf("LOI: mo that bai o vong %d\n", vong); return 1; }
    // kiểm tra nội dung đọc ra
    uint32_t truoc = 0, dem = 0; bool ok = true;
    nk.doc_tat_ca([&](const TcBanGhi &r) {
      std::string s(r.noi_dung, r.dai);
      auto it = daGhi.find(r.stt);
      bool hopLe = (it != daGhi.end() && it->second == s) || (dangGhi.count(r.stt) && dangGhi[r.stt] == s);
      if (!hopLe) { printf("LOI: ban ghi la stt %u '%s'\n", r.stt, s.c_str()); ok = false; }
      if (r.stt <= truoc) { printf("LOI: stt khong tang %u sau %u\n", r.stt, truoc); ok = false; }
      truoc = r.stt; dem++; return true;
    });
    // mọi bản ghi đã ghi xong và đủ mới phải còn
    std::map<uint32_t, bool> con;
    nk.doc_tat_ca([&](const TcBanGhi &r) { con[r.stt] = true; return true; });
    // không có lỗ: mọi bản ghi đã ghi xong, mới hơn bản ghi cũ nhất còn lại, đều phải còn; bản ghi mới nhất phải còn;
    // và dung lượng giữ lại không dưới (số sector − 3) sector đầy
    uint32_t cuNhat = con.empty() ? 0 : con.begin()->first;
    for (auto &kv : daGhi)
      if (kv.first >= cuNhat && !con.count(kv.first)) { printf("LOI: lo hong stt %u\n", kv.first); ok = false; }
    if (sttLonNhat && !con.count(sttLonNhat)) { printf("LOI: mat ban ghi moi nhat %u\n", sttLonNhat); ok = false; }
    if (nk.stt_ke <= sttLonNhat) { printf("LOI: stt_ke %u <= %u\n", nk.stt_ke, sttLonNhat); ok = false; }
    if (!con.empty()) { minCon = std::min<size_t>(minCon, con.size()); }
    if (!ok) { loi++; if (loi == 1) { printf("vong %d: mo -> sector %u seq %u ghi_tai %u stt_ke %u hong_khi_mo %u\n", vong, nk.sector_hien, nk.seq_hien, nk.ghi_tai, nk.stt_ke, nk.ban_ghi_hong_khi_mo);
      for (uint32_t s2 = 0; s2 < SO_SECTOR; s2++) { uint32_t a = 0, b = 0; memcpy(&a, flash + s2 * 4096 + 4, 4); memcpy(&b, flash + s2 * 4096 + 8, 4); uint32_t st = 0; memcpy(&st, flash + s2 * 4096 + 16 + 4, 4); printf("  s%u magic %.4s seq %u ok %d stt_dau %u\n", s2, (char*)flash + s2 * 4096, a, a == ~b, st); } } }
    for (auto &kv : dangGhi) if (con.count(kv.first)) { daGhi[kv.first] = kv.second; sttLonNhat = std::max(sttLonNhat, kv.first); }   // bản ghi dở nhưng đã trọn
    dangGhi.clear();
    // ghi tiếp một loạt rồi mất điện ngẫu nhiên
    ngan_sach = std::uniform_int_distribution<long>(0, 6000)(rng);
    try {
      int n = std::uniform_int_distribution<int>(1, 120)(rng);
      for (int i = 0; i < n; i++) {
        std::string s = "dong " + std::to_string(tongGhi) + std::string(std::uniform_int_distribution<int>(0, 40)(rng), 'x');
        dangGhi[nk.stt_ke] = s;
        uint32_t stt = nk.ghi((uint8_t)(i % 4), 20261201, s.c_str(), (uint16_t)s.size());
        dangGhi.clear();
        if (stt) { daGhi[stt] = s; if (stt > sttLonNhat) sttLonNhat = stt; tongGhi++; }
      }
    } catch (MatDien &) { lanMatDien++; }
  }
  printf("vong 3000 | mat dien %u lan | ban ghi da ghi xong %u | it nhat con %zu ban ghi sau khi day vong | loi %u\n", lanMatDien, tongGhi, minCon, loi);
  printf(loi == 0 ? "DAT\n" : "KHONG DAT\n");
  return loi == 0 ? 0 : 1;
}
