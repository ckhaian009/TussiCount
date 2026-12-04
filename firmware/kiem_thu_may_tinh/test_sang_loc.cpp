// Kiểm thử trên máy tính: g++ -std=c++17 -O2 -I../TP5_Van_hanh test_sang_loc.cpp -o test && ./test
#include <cstdio>
#include <cstring>
#include "tc_sang_loc.h"
#ifndef K_V2_PY
#define K_V2_PY "1681461c"   // hmac.new(b"tram-thu-P5-01", b"v=2&i=P5-01&n=0137&g=1796360400&t=37.9&c=3&q=110&s=V", sha256)[:8]
#endif

static int dat = 0, tong = 0;
static void ket(const char* ten, bool ok) { tong++; dat += ok; printf("[%s] %s\n", ok ? "ĐẠT" : "KHÔNG ĐẠT", ten); }
static void hex(const uint8_t* b, int n, char* o) { for (int i = 0; i < n; i++) sprintf(o + 2*i, "%02x", b[i]); }

int main() {
  // RFC 4231, ca thử 1, 2 và 6 (khoá dài hơn khối)
  uint8_t mac[32]; char h[65];
  uint8_t k1[20]; memset(k1, 0x0b, 20);
  tc::hmac_sha256(k1, 20, (const uint8_t*)"Hi There", 8, mac); hex(mac, 32, h);
  ket("RFC 4231 ca 1", !strcmp(h, "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"));
  tc::hmac_sha256((const uint8_t*)"Jefe", 4, (const uint8_t*)"what do ya want for nothing?", 28, mac); hex(mac, 32, h);
  ket("RFC 4231 ca 2", !strcmp(h, "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"));
  uint8_t k6[131]; memset(k6, 0xaa, 131);
  const char* m6 = "Test Using Larger Than Block-Size Key - Hash Key First";
  tc::hmac_sha256(k6, 131, (const uint8_t*)m6, strlen(m6), mac); hex(mac, 32, h);
  ket("RFC 4231 ca 6", !strcmp(h, "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54"));

  // 20 tổ hợp đầu vào → mức (bảng kỳ vọng viết tay theo quy tắc)
  struct Ca { int t, c, d, hg, mt; char ky_vong; } ca[20] = {
    {366,0,0,0,0,'X'}, {370,0,0,1,0,'X'}, {372,0,0,0,1,'X'}, {374,0,0,1,1,'X'}, {365,1,0,0,0,'X'},
    {368,0,1,0,0,'X'}, {369,2,2,0,0,'X'}, {375,0,0,0,0,'V'}, {379,0,0,0,0,'V'}, {371,0,1,1,0,'V'},
    {366,3,0,0,1,'V'}, {360,1,3,1,1,'V'}, {380,0,0,0,0,'V'}, {392,0,0,1,1,'V'}, {380,1,0,0,0,'D'},
    {380,0,1,0,0,'D'}, {385,4,2,1,1,'D'}, {401,0,3,0,0,'D'}, {379,5,3,1,1,'V'}, {374,2,0,0,0,'X'},
  };
  bool ok = true;
  for (auto& x : ca) { char m = tc::muc(x.t, x.c, x.d, x.hg, x.mt); if (m != x.ky_vong) { ok = false; printf("  lệch: t=%d c=%d q=%d%d%d → %c (kỳ vọng %c)\n", x.t, x.c, x.d, x.hg, x.mt, m, x.ky_vong); } }
  ket("Quy tắc sàng lọc: 20/20 tổ hợp", ok);

  char url[256];
  int n = tc::duong_dan_phieu(url, sizeof url, "https://ckhaian009.github.io/TussiCount/", "tram-thu-P5-01", "P5-01", 137,
                              1796360400UL, 379, 3, 1, 1, 0);
  printf("%s\n", url);
  ket("Đường dẫn phiếu v=2 tạo được", n > 0 && strstr(url, "#v=2&i=P5-01&n=0137&g=1796360400&t=37.9&c=3&q=110&s=V&k=") != nullptr);
  // k tính bằng Python: hmac.new(b"tram-thu-P5-01", chuỗi chuẩn, sha256).hexdigest()[:8]
  ket("HMAC phiếu v=2 khớp Python", strstr(url, "&k=" K_V2_PY) != nullptr);
  n = tc::duong_dan_phieu(url, sizeof url, "https://ckhaian009.github.io/TussiCount/", "tram-thu-P5-01", "P5-01", 9999,
                          4294967295UL, 419, 9, 3, 1, 1);
  ket("Đường dẫn dài nhất vừa bộ đệm 200 byte của trạm", n > 0 && n < 200);
  return dat == tong ? 0 : 1;
}
