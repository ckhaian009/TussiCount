// Quy tắc sàng lọc, HMAC-SHA256 và đường dẫn phiếu của TussiPod-5 (TussiCount 2.0).
// Không phụ thuộc thư viện ngoài, nên chạy được cả trên ESP32 và trên máy tính để kiểm thử.
// Khớp với TussiWeb: chuỗi chuẩn "v=2&i=..&n=..&g=..&t=..&c=..&q=..&s=..", k = 4 byte đầu HMAC (8 ký tự hex thường).
// g: giờ đo (giây Unix, lấy từ gói TC-01/TC-02 hoặc lệnh GIO); 0 nếu trạm chưa có giờ. Phiếu v=1 (không có g) vẫn đọc được trên web.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>

namespace tc {

// ---------- quy tắc mức ----------
// t_x10: nhiệt độ × 10 (37,9 °C → 379). ho_ngay: 0 không ho, 1 là 1–2 ngày, 2 là 3–6 ngày, 3 là từ 7 ngày.
// hong, met: 0/1. c: số tiếng ho trạm nghe được.
// Đỏ: ≥ 38,0 °C và có ho (tự báo hoặc c ≥ 1). Vàng: ≥ 37,5 °C mà chưa đủ Đỏ, hoặc có ho kèm ≥ 1 triệu chứng. Xanh: còn lại.
inline char muc(int t_x10, int c, int ho_ngay, int hong, int met) {
  const bool ho = ho_ngay > 0 || c >= 1;
  if (t_x10 >= 380 && ho) return 'D';
  if (t_x10 >= 375 || (ho && (hong + met) >= 1)) return 'V';
  return 'X';
}

// ---------- SHA-256 (FIPS 180-4) ----------
struct Sha256 {
  uint32_t h[8]; uint64_t len; uint8_t buf[64]; size_t n;
  static uint32_t ror(uint32_t x, int r) { return (x >> r) | (x << (32 - r)); }
  void init() {
    static const uint32_t h0[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    memcpy(h, h0, sizeof h); len = 0; n = 0;
  }
  void block(const uint8_t* p) {
    static const uint32_t K[64] = {
      0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,
      0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
      0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,
      0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
      0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,
      0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    uint32_t w[64];
    for (int i = 0; i < 16; i++) w[i] = (uint32_t)p[4*i] << 24 | (uint32_t)p[4*i+1] << 16 | (uint32_t)p[4*i+2] << 8 | p[4*i+3];
    for (int i = 16; i < 64; i++) {
      uint32_t s0 = ror(w[i-15], 7) ^ ror(w[i-15], 18) ^ (w[i-15] >> 3), s1 = ror(w[i-2], 17) ^ ror(w[i-2], 19) ^ (w[i-2] >> 10);
      w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    uint32_t a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
    for (int i = 0; i < 64; i++) {
      uint32_t S1 = ror(e,6)^ror(e,11)^ror(e,25), ch = (e&f)^(~e&g), t1 = hh+S1+ch+K[i]+w[i];
      uint32_t S0 = ror(a,2)^ror(a,13)^ror(a,22), mj = (a&b)^(a&c)^(b&c), t2 = S0+mj;
      hh=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    h[0]+=a; h[1]+=b; h[2]+=c; h[3]+=d; h[4]+=e; h[5]+=f; h[6]+=g; h[7]+=hh;
  }
  void update(const uint8_t* p, size_t k) {
    len += k;
    while (k) { size_t m = 64 - n < k ? 64 - n : k; memcpy(buf + n, p, m); n += m; p += m; k -= m; if (n == 64) { block(buf); n = 0; } }
  }
  void final(uint8_t out[32]) {
    uint64_t bits = len * 8; uint8_t pad = 0x80; update(&pad, 1); pad = 0;
    while (n != 56) update(&pad, 1);
    uint8_t L[8]; for (int i = 0; i < 8; i++) L[i] = (uint8_t)(bits >> (56 - 8*i));
    update(L, 8);
    for (int i = 0; i < 8; i++) { out[4*i] = h[i] >> 24; out[4*i+1] = h[i] >> 16; out[4*i+2] = h[i] >> 8; out[4*i+3] = h[i]; }
  }
};

inline void hmac_sha256(const uint8_t* key, size_t klen, const uint8_t* msg, size_t mlen, uint8_t out[32]) {
  uint8_t k0[64] = {0};
  if (klen > 64) { Sha256 s; s.init(); s.update(key, klen); s.final(k0); } else memcpy(k0, key, klen);
  uint8_t ip[64], op[64];
  for (int i = 0; i < 64; i++) { ip[i] = k0[i] ^ 0x36; op[i] = k0[i] ^ 0x5c; }
  uint8_t in[32]; Sha256 s; s.init(); s.update(ip, 64); s.update(msg, mlen); s.final(in);
  s.init(); s.update(op, 64); s.update(in, 32); s.final(out);
}

// ---------- phiếu ----------
// Ghi chuỗi chuẩn vào `out` và trả độ dài. Ví dụ: v=2&i=P5-01&n=0137&g=1796360400&t=37.9&c=3&q=110&s=V
inline int chuoi_chuan(char* out, size_t cap, const char* tram, int luot, uint32_t gio, int t_x10, int c, int ho_ngay, int hong,
                       int met, char s) {
  return snprintf(out, cap, "v=2&i=%s&n=%04d&g=%lu&t=%d.%d&c=%d&q=%d%d%d&s=%c", tram, luot, (unsigned long)gio, t_x10 / 10,
                  t_x10 % 10, c, ho_ngay, hong, met, s);
}

// Đường dẫn đầy đủ: <goc>#<chuỗi chuẩn>&k=<8 hex>. Trả độ dài, hoặc -1 nếu thiếu chỗ.
inline int duong_dan_phieu(char* out, size_t cap, const char* goc, const char* khoa, const char* tram, int luot, uint32_t gio,
                           int t_x10, int c, int ho_ngay, int hong, int met) {
  char s = muc(t_x10, c, ho_ngay, hong, met);
  char cc[112];
  int m = chuoi_chuan(cc, sizeof cc, tram, luot, gio, t_x10, c, ho_ngay, hong, met, s);
  if (m <= 0 || m >= (int)sizeof cc) return -1;
  uint8_t mac[32];
  hmac_sha256((const uint8_t*)khoa, strlen(khoa), (const uint8_t*)cc, (size_t)m, mac);
  int r = snprintf(out, cap, "%s#%s&k=%02x%02x%02x%02x", goc, cc, mac[0], mac[1], mac[2], mac[3]);
  return (r > 0 && r < (int)cap) ? r : -1;
}

}  // namespace tc
