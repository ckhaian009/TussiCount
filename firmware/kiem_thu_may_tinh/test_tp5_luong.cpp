// Kiểm thử trên máy tính: g++ -std=c++17 -O2 -I../TP5_Van_hanh test_tp5_luong.cpp -o t && ./t
#include <cstdio>
#include "tp5_luong.h"
static int dat = 0, tong = 0;
static void ket(const char* ten, bool ok) { tong++; dat += ok; printf("[%s] %s\n", ok ? "ĐẠT" : "KHÔNG ĐẠT", ten); }
int main() {
  float a[11] = {0.1, 0.9, 0.95, 0.2, 0.86, 0.1, 0.1, 0.9, 0.1, 0.1, 0.84};
  ket("Đếm tiếng ho: 3 đoạn vượt 0,85", tp5::dem_tieng_ho(a, 11, 0.85f) == 3);
  float b[11] = {0};
  ket("Không có tiếng ho", tp5::dem_tieng_ho(b, 11, 0.85f) == 0);
  float c[3] = {0.9, 0.9, 0.9};
  ket("Một đoạn dài là 1 tiếng", tp5::dem_tieng_ho(c, 3, 0.85f) == 1);

  tp5::DoNhiet d; bool on = false;
  for (int i = 0; i < 7; i++) on = d.them(30, 34.5f + 0.02f * i);
  ket("Chưa đủ 8 mẫu thì chưa chốt", !on);
  on = d.them(30, 34.6f);
  ket("8 mẫu ổn định thì chốt", on && fabsf(d.trung_vi() - 34.57f) < 0.02f);
  d.dat_lai(); for (int i = 0; i < 6; i++) d.them(30, 34.5f); d.them(100, 34.5f);
  on = false; for (int i = 0; i < 7; i++) on = d.them(30, 34.5f);
  ket("Trán ra khỏi khoảng thì đếm lại", !on && d.them(30, 34.5f));
  d.dat_lai(); on = false; for (int i = 0; i < 8; i++) on = d.them(30, i % 2 ? 34.0f : 34.5f);
  ket("Dao động 0,5 °C thì chưa chốt", !on);
  ket("Làm tròn 37,95 → 380", tp5::nhiet_x10(37.95f) == 380 && tp5::nhiet_x10(25.0f) == 300);

  struct { bool tl[5]; int n, ngay, hong, met; } ca[] = {
    {{0, 0, 0}, 3, 0, 0, 0}, {{0, 1, 1}, 3, 0, 1, 1}, {{1, 0, 1, 0}, 4, 1, 1, 0},
    {{1, 1, 0, 0, 1}, 5, 2, 0, 1}, {{1, 1, 1, 1, 1}, 5, 3, 1, 1}};
  bool ok = true;
  for (auto& x : ca) {
    tp5::CauHoi h; int k = 0;
    while (!h.xong()) h.tra_loi(x.tl[k++]);
    if (k != x.n || h.ho_ngay != x.ngay || h.hong != x.hong || h.met != x.met) { ok = false; printf("  lệch: %d câu, q=%d%d%d\n", k, h.ho_ngay, h.hong, h.met); }
  }
  ket("Câu hỏi: 5 chuỗi trả lời ra đúng q", ok);
  return dat == tong ? 0 : 1;
}
