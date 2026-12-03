// Phần logic thuần của TussiPod-5 (không phụ thuộc phần cứng): đếm tiếng ho từ điểm mô hình, lọc số đo nhiệt,
// chuỗi câu hỏi CÓ/KHÔNG. Kiểm thử trên máy tính: kiem_thu_may_tinh/test_tp5_luong.cpp.
#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>

namespace tp5 {

// ---------- Tiếng ho ----------
// Mỗi đoạn liên tiếp các cửa sổ (1 s, bước 0,5 s) có p ≥ θ là một tiếng ho (cùng quy tắc k = 1, g = 0 của TC-02).
inline int dem_tieng_ho(const float* p, int n, float theta) {
  int c = 0; bool trong = false;
  for (int i = 0; i < n; i++) {
    bool vuot = p[i] >= theta;
    if (vuot && !trong) c++;
    trong = vuot;
  }
  return c;
}

// ---------- Nhiệt độ trán ----------
// Chỉ lấy mẫu khi trán cách cảm biến KC_MIN–KC_MAX mm (VL6180X). Đủ 8 mẫu liền nhau lệch nhau ≤ 0,3 °C thì chốt
// trung vị 8 mẫu đó. Trán ra khỏi khoảng thì bắt đầu lại. Kết quả = nhiệt bề mặt + bù (hiệu chỉnh với nhiệt kế y tế).
struct DoNhiet {
  static const int N = 8;
  int kc_min = 15, kc_max = 60;
  float m[N]; int n = 0;
  void dat_lai() { n = 0; }
  // Trả true khi đã ổn định.
  bool them(int kc_mm, float t_vat) {
    if (kc_mm < kc_min || kc_mm > kc_max || !(t_vat > 20.0f && t_vat < 45.0f)) { n = 0; return false; }
    if (n == N) { memmove(m, m + 1, sizeof(float) * (N - 1)); n--; }
    m[n++] = t_vat;
    if (n < N) return false;
    float lo = m[0], hi = m[0];
    for (int i = 1; i < N; i++) { if (m[i] < lo) lo = m[i]; if (m[i] > hi) hi = m[i]; }
    return hi - lo <= 0.3f;
  }
  float trung_vi() const {
    float s[N]; memcpy(s, m, sizeof s);
    for (int i = 1; i < n; i++) for (int j = i; j > 0 && s[j] < s[j - 1]; j--) { float t = s[j]; s[j] = s[j - 1]; s[j - 1] = t; }
    return n ? (s[(n - 1) / 2] + s[n / 2]) / 2 : NAN;
  }
};

// Nhiệt độ (°C) → t × 10 làm tròn, chặn 30,0–45,0 °C.
inline int nhiet_x10(float t) {
  int v = (int)lroundf(t * 10.0f);
  return v < 300 ? 300 : v > 450 ? 450 : v;
}

// ---------- Câu hỏi ----------
// q = <số ngày ho><đau họng/sổ mũi><mệt/đau người>. Số ngày ho hỏi bằng tối đa 3 câu CÓ/KHÔNG.
struct CauHoi {
  int buoc = 0, ho_ngay = 0, hong = 0, met = 0;
  void dat_lai() { buoc = 0; ho_ngay = hong = met = 0; }
  bool xong() const { return buoc >= 5; }
  // Câu đang hỏi, hai dòng, không dấu (phông màn hình chỉ có ASCII).
  const char* dong1() const {
    static const char* d[5] = {"Ban co ho trong", "Ho tu 3 ngay", "Ho tu 7 ngay", "Dau hong hoac", "Met hoac"};
    return buoc < 5 ? d[buoc] : "";
  }
  const char* dong2() const {
    static const char* d[5] = {"may ngay qua?", "tro len?", "tro len?", "so mui?", "dau nguoi?"};
    return buoc < 5 ? d[buoc] : "";
  }
  void tra_loi(bool co) {
    switch (buoc) {
      case 0: if (co) buoc = 1; else { ho_ngay = 0; buoc = 3; } break;
      case 1: if (co) buoc = 2; else { ho_ngay = 1; buoc = 3; } break;
      case 2: ho_ngay = co ? 3 : 2; buoc = 3; break;
      case 3: hong = co; buoc = 4; break;
      case 4: met = co; buoc = 5; break;
    }
  }
};

}  // namespace tp5
