// Gói ESP-NOW dùng chung cho TC-01, TC-02, TussiPod-5 và Gateway (TussiCount 2.0).
// Gateway chuyển mỗi gói thành một dòng JSON theo giao thức ghi ở trang Nguồn dữ liệu của TussiWeb.
#pragma once
#include <stdint.h>

#define TC_MAGIC 0x5443u      // "TC"
#define TC_VER   1

enum TcLoai : uint8_t { TC_MIN = 1, TC_EV = 2, TC_LVL = 3, TC_POD = 4 };

#pragma pack(push, 1)
struct TcDau {                // 16 byte đầu mọi gói
  uint16_t magic;             // TC_MAGIC
  uint8_t  ver;               // TC_VER
  uint8_t  loai;              // TcLoai
  char     src[8];            // "TC-02", "P5-01", kết thúc bằng 0
  uint32_t seq;               // tăng 1 sau mỗi gói cùng loại
};
struct TcMin {                // mỗi phút: đã ghi thẻ trước, gửi sau
  TcDau    d;
  uint32_t t;                 // giây Unix, cuối phút
  uint16_t ev;                // số sự kiện trong phút
  int16_t  laeq_x10;          // dB(A) × 10 (hoặc dBFS × 10 nếu chưa hiệu chuẩn)
  int16_t  la90_x10;
  uint32_t up;                // thời gian chạy, giây
  char     fw[9];             // 8 ký tự đầu SHA-256 firmware + 0
};
struct TcEv {                 // một sự kiện ho, gửi ngay khi gộp xong
  TcDau    d;
  uint32_t t;                 // giây Unix
  uint16_t t_ms;              // phần mili giây
  uint8_t  score_x200;        // điểm tin cậy × 200
  uint8_t  dur_x10;           // độ dài × 10 giây
};
struct TcLvl {                // mức âm mỗi giây (chỉ bật ở chế độ trình diễn)
  TcDau    d;
  uint32_t t;
  int16_t  db_x10;
};
struct TcPod {                // một lượt TussiPod-5: chỉ có mức, không có dữ liệu người dùng
  TcDau    d;
  uint32_t t;
  char     s;                 // 'X', 'V' hoặc 'D'
};
#pragma pack(pop)

static_assert(sizeof(TcMin) <= 250, "gói ESP-NOW tối đa 250 byte");
