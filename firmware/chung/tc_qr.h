// Tạo mã QR (ISO/IEC 18004) cho phiếu TussiPod-5: chế độ byte, mức sửa lỗi L hoặc M, phiên bản 1–10.
// Không phụ thuộc thư viện ngoài, chạy được trên ESP32 và trên máy tính (kiem_thu_may_tinh/test_qr.cpp giải mã lại bằng OpenCV).
// Thuật toán theo bản mô tả của Nayuki (QR Code generator library, MIT), viết lại gọn cho một chuỗi ngắn.
#pragma once
#include <stdint.h>
#include <string.h>

namespace tcqr {

static const int PB_MAX = 10;                 // phiên bản lớn nhất: 57 × 57 ô, đủ cho đường dẫn phiếu ~100 ký tự
static const int CANH_MAX = PB_MAX * 4 + 17;
enum MucSua { SUA_L = 0, SUA_M = 1 };

struct Ma {
  int canh = 0, phien_ban = 0, mat_na = -1;
  uint8_t o[CANH_MAX][CANH_MAX];              // 1 = ô tối; chỉ số [hàng y][cột x]
  uint8_t ham[CANH_MAX][CANH_MAX];            // 1 = ô thuộc mẫu cố định
  bool den(int x, int y) const { return x >= 0 && y >= 0 && x < canh && y < canh && o[y][x]; }
};

namespace chi_tiet {
static const int8_t ECC_KHOI[2][PB_MAX + 1] = {{-1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18},
                                              {-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26}};
static const int8_t SO_KHOI[2][PB_MAX + 1] = {{-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4},
                                             {-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5}};
static const int BIT_DINH_DANG[2] = {1, 0};   // L = 01, M = 00

inline int so_o_du_lieu(int v) {
  int r = (16 * v + 128) * v + 64;
  if (v >= 2) { int a = v / 7 + 2; r -= (25 * a - 10) * a - 55; if (v >= 7) r -= 36; }
  return r;
}
inline int so_tu_du_lieu(int v, int m) { return so_o_du_lieu(v) / 8 - ECC_KHOI[m][v] * SO_KHOI[m][v]; }

inline uint8_t nhan(uint8_t x, uint8_t y) {   // nhân trong GF(2^8), đa thức 0x11D
  int z = 0;
  for (int i = 7; i >= 0; i--) { z = (z << 1) ^ ((z >> 7) * 0x11D); z ^= ((y >> i) & 1) * x; }
  return (uint8_t)z;
}
inline void so_chia(int bac, uint8_t* kq) {
  memset(kq, 0, bac); kq[bac - 1] = 1; uint8_t goc = 1;
  for (int i = 0; i < bac; i++) {
    for (int j = 0; j < bac; j++) { kq[j] = nhan(kq[j], goc); if (j + 1 < bac) kq[j] ^= kq[j + 1]; }
    goc = nhan(goc, 0x02);
  }
}
inline void phan_du(const uint8_t* dl, int n, const uint8_t* chia, int bac, uint8_t* kq) {
  memset(kq, 0, bac);
  for (int i = 0; i < n; i++) {
    uint8_t f = dl[i] ^ kq[0];
    memmove(kq, kq + 1, bac - 1); kq[bac - 1] = 0;
    for (int j = 0; j < bac; j++) kq[j] ^= nhan(chia[j], f);
  }
}

inline void dat_ham(Ma& q, int x, int y, bool d) { if (x >= 0 && y >= 0 && x < q.canh && y < q.canh) { q.o[y][x] = d; q.ham[y][x] = 1; } }

inline void ve_dinh_dang(Ma& q, int m, int mat_na) {
  int dl = BIT_DINH_DANG[m] << 3 | mat_na, r = dl;
  for (int i = 0; i < 10; i++) r = (r << 1) ^ ((r >> 9) * 0x537);
  int b = (dl << 10 | r) ^ 0x5412, n = q.canh;
  auto bit = [&](int i) { return ((b >> i) & 1) != 0; };
  for (int i = 0; i <= 5; i++) dat_ham(q, 8, i, bit(i));
  dat_ham(q, 8, 7, bit(6)); dat_ham(q, 8, 8, bit(7)); dat_ham(q, 7, 8, bit(8));
  for (int i = 9; i < 15; i++) dat_ham(q, 14 - i, 8, bit(i));
  for (int i = 0; i < 8; i++) dat_ham(q, n - 1 - i, 8, bit(i));
  for (int i = 8; i < 15; i++) dat_ham(q, 8, n - 15 + i, bit(i));
  dat_ham(q, 8, n - 8, true);
}

inline void ve_mau_co_dinh(Ma& q, int m) {
  int n = q.canh, v = q.phien_ban;
  for (int i = 0; i < n; i++) { dat_ham(q, 6, i, i % 2 == 0); dat_ham(q, i, 6, i % 2 == 0); }
  const int tam[3][2] = {{3, 3}, {n - 4, 3}, {3, n - 4}};
  for (auto& t : tam)
    for (int dy = -4; dy <= 4; dy++)
      for (int dx = -4; dx <= 4; dx++) {
        int d = dx < 0 ? -dx : dx, e = dy < 0 ? -dy : dy; if (e > d) d = e;
        dat_ham(q, t[0] + dx, t[1] + dy, d != 2 && d != 4);
      }
  if (v >= 2) {
    int na = v / 7 + 2, buoc = (v * 4 + na * 2 + 1) / (na * 2 - 2) * 2, vt[8];
    vt[0] = 6; for (int i = na - 1, p = n - 7; i >= 1; i--, p -= buoc) vt[i] = p;
    for (int i = 0; i < na; i++)
      for (int j = 0; j < na; j++) {
        if ((i == 0 && j == 0) || (i == 0 && j == na - 1) || (i == na - 1 && j == 0)) continue;
        for (int dy = -2; dy <= 2; dy++)
          for (int dx = -2; dx <= 2; dx++) {
            int d = dx < 0 ? -dx : dx, e = dy < 0 ? -dy : dy; if (e > d) d = e;
            dat_ham(q, vt[i] + dx, vt[j] + dy, d != 1);
          }
      }
  }
  ve_dinh_dang(q, m, 0);
  if (v >= 7) {
    int r = v; for (int i = 0; i < 12; i++) r = (r << 1) ^ ((r >> 11) * 0x1F25);
    long b = (long)v << 12 | r;
    for (int i = 0; i < 18; i++) { bool d = (b >> i) & 1; int a = n - 11 + i % 3, c = i / 3; dat_ham(q, a, c, d); dat_ham(q, c, a, d); }
  }
}

inline bool mat_na_dao(int k, int x, int y) {
  switch (k) {
    case 0: return (x + y) % 2 == 0;
    case 1: return y % 2 == 0;
    case 2: return x % 3 == 0;
    case 3: return (x + y) % 3 == 0;
    case 4: return (x / 3 + y / 2) % 2 == 0;
    case 5: return x * y % 2 + x * y % 3 == 0;
    case 6: return (x * y % 2 + x * y % 3) % 2 == 0;
    default: return ((x + y) % 2 + x * y % 3) % 2 == 0;
  }
}
inline void ap_mat_na(Ma& q, int k) {
  for (int y = 0; y < q.canh; y++)
    for (int x = 0; x < q.canh; x++)
      if (!q.ham[y][x] && mat_na_dao(k, x, y)) q.o[y][x] ^= 1;
}
inline long diem_phat(const Ma& q) {     // N1 (chuỗi cùng màu ≥ 5), N2 (khối 2×2), N4 (cân bằng tối/sáng)
  long p = 0; int n = q.canh, toi = 0;
  for (int y = 0; y < n; y++) {
    int dai = 1;
    for (int x = 1; x <= n; x++) {
      if (x < n && q.o[y][x] == q.o[y][x - 1]) { dai++; continue; }
      if (dai >= 5) p += 3 + (dai - 5);
      dai = 1;
    }
  }
  for (int x = 0; x < n; x++) {
    int dai = 1;
    for (int y = 1; y <= n; y++) {
      if (y < n && q.o[y][x] == q.o[y - 1][x]) { dai++; continue; }
      if (dai >= 5) p += 3 + (dai - 5);
      dai = 1;
    }
  }
  for (int y = 0; y + 1 < n; y++)
    for (int x = 0; x + 1 < n; x++) {
      int c = q.o[y][x];
      if (c == q.o[y][x + 1] && c == q.o[y + 1][x] && c == q.o[y + 1][x + 1]) p += 3;
    }
  for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) toi += q.o[y][x];
  long tong = (long)n * n, k = ((long)toi * 20 - tong * 10); if (k < 0) k = -k;
  p += ((k + tong - 1) / tong - 1 > 0 ? (k + tong - 1) / tong - 1 : 0) * 10;
  return p;
}
}  // namespace chi_tiet

// Mã hoá `chuoi` (dài `n` byte). Trả false nếu quá dài cho phiên bản 10.
inline bool tao(Ma& q, const char* chuoi, int n, MucSua m = SUA_L, int ep_mat_na = -1) {
  using namespace chi_tiet;
  int v = 1;
  for (; v <= PB_MAX; v++) {
    int bit_dem = v <= 9 ? 8 : 16;
    if (4 + bit_dem + 8 * n <= so_tu_du_lieu(v, m) * 8) break;
  }
  if (v > PB_MAX) return false;
  q.phien_ban = v; q.canh = v * 4 + 17;
  memset(q.o, 0, sizeof q.o); memset(q.ham, 0, sizeof q.ham);

  // 1. Chuỗi bit dữ liệu
  static uint8_t dl[400]; int cap = so_tu_du_lieu(v, m); memset(dl, 0, sizeof dl);
  int nb = 0;
  auto them = [&](uint32_t gt, int so_bit) { for (int i = so_bit - 1; i >= 0; i--, nb++) if ((gt >> i) & 1) dl[nb >> 3] |= 0x80 >> (nb & 7); };
  them(0x4, 4); them((uint32_t)n, v <= 9 ? 8 : 16);
  for (int i = 0; i < n; i++) them((uint8_t)chuoi[i], 8);
  int ket = cap * 8 - nb; them(0, ket < 4 ? ket : 4);
  if (nb % 8) them(0, 8 - nb % 8);
  for (uint8_t dem = 0xEC; nb < cap * 8; dem ^= 0xEC ^ 0x11) them(dem, 8);

  // 2. Sửa lỗi Reed–Solomon và xen kẽ các khối
  int so_khoi = SO_KHOI[m][v], ecc = ECC_KHOI[m][v], tho = so_o_du_lieu(v) / 8;
  int khoi_ngan = so_khoi - tho % so_khoi, dai_ngan = tho / so_khoi;
  static uint8_t khoi[8][160], chia[32], du[32], tu[400];
  so_chia(ecc, chia);
  for (int i = 0, k = 0; i < so_khoi; i++) {
    int ld = dai_ngan - ecc + (i < khoi_ngan ? 0 : 1);
    phan_du(dl + k, ld, chia, ecc, du);
    int p = 0;
    for (int j = 0; j < ld; j++) khoi[i][p++] = dl[k + j];
    if (i < khoi_ngan) khoi[i][p++] = 0;              // ô đệm, bỏ khi xen kẽ
    for (int j = 0; j < ecc; j++) khoi[i][p++] = du[j];
    k += ld;
  }
  int nt = 0;
  for (int i = 0; i <= dai_ngan; i++)
    for (int j = 0; j < so_khoi; j++)
      if (i != dai_ngan - ecc || j >= khoi_ngan) tu[nt++] = khoi[j][i];

  // 3. Mẫu cố định rồi đặt dữ liệu theo đường zíc-zắc
  ve_mau_co_dinh(q, m);
  int i = 0, N = q.canh;
  for (int phai = N - 1; phai >= 1; phai -= 2) {
    if (phai == 6) phai = 5;
    for (int doc = 0; doc < N; doc++)
      for (int j = 0; j < 2; j++) {
        int x = phai - j; bool len = ((phai + 1) & 2) == 0; int y = len ? N - 1 - doc : doc;
        if (!q.ham[y][x] && i < nt * 8) { q.o[y][x] = (tu[i >> 3] >> (7 - (i & 7))) & 1; i++; }
      }
  }

  // 4. Chọn mặt nạ có điểm phạt thấp nhất
  long tot = -1; int chon = 0;
  for (int k = 0; k < 8; k++) {
    ap_mat_na(q, k); ve_dinh_dang(q, m, k);
    long p = diem_phat(q);
    if ((ep_mat_na < 0 && (tot < 0 || p < tot)) || k == ep_mat_na) { tot = p; chon = k; }
    ap_mat_na(q, k);
  }
  ap_mat_na(q, chon); ve_dinh_dang(q, m, chon); q.mat_na = chon;
  return true;
}

}  // namespace tcqr
