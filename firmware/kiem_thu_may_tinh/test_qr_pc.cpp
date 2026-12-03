// Kiểm thử tc_qr.h trên máy tính: g++ -std=c++17 -O2 -I../TP5_Van_hanh test_qr_pc.cpp -o tq && ./tq
// So ma trận của đường dẫn phiếu mẫu với thư viện python-qrcode 8.2 (phiên bản 5, mức L, mặt nạ 2): băm FNV-1a 0xc35deb5b.
// Ngày 02/12 đã đối chiếu thêm 704 tổ hợp (độ dài 1–127 ký tự, mức L/M, 8 mặt nạ) với python-qrcode: khớp 704/704,
// và giải mã lại bằng OpenCV.
#include <cstdio>
#include <cstring>
#include "tc_qr.h"
int main() {
  const char* s = "https://ckhaian009.github.io/TussiCount/#v=1&i=P5-01&n=0137&t=37.9&c=3&q=110&s=V&k=7f2a91c3";
  static tcqr::Ma q;
  bool ok = tcqr::tao(q, s, strlen(s), tcqr::SUA_L, 2);
  uint32_t h = 2166136261u;
  for (int y = 0; y < q.canh; y++) for (int x = 0; x < q.canh; x++) h = (h ^ q.o[y][x]) * 16777619u;
  bool dat = ok && q.phien_ban == 5 && h == 0xc35deb5bu;
  printf("[%s] QR phiếu mẫu: phiên bản %d, băm %08x\n", dat ? "ĐẠT" : "KHÔNG ĐẠT", q.phien_ban, h);
  tcqr::tao(q, s, strlen(s));
  printf("Mặt nạ tự chọn: %d, cạnh %d ô\n", q.mat_na, q.canh);
  return dat ? 0 : 1;
}
