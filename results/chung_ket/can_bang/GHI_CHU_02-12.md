# Đo xác nhận cân bằng khuếch đại – 02/12/2026 (Mục IX.b)

TC-01 van-hanh-1.2-flash (hệ số 8) và TC-02 tc02-van-hanh-1.2 (hệ số 12), hai máy trong vỏ, cạnh nhau, nhiễu hồng nhieu_hong_48k.wav × 6.

| Lần | Phút phát kín | TC-01 LAeq (dBFS) | TC-02 LAeq (dBFS) | TC-01 − TC-02 |
|---|---|---|---|---|
| 1 | 17:06–17:08 | −25,4 / −25,8 / −26,3 | −28,2 / −28,3 / −28,3 | 2,4 dB |
| 2 (đổi chỗ hai máy) | 17:23–17:24 | −27,1 / −27,1 | −28,0 / −28,0 | 0,9 dB |

- Ảnh hưởng vị trí ≈ (2,4 − 0,9)/2 = 0,75 dB; chênh do máy (trung bình hai vị trí) ≈ 1,65 dB > 1 dB → chưa đạt.
- Quyết định: TC-02 hệ số 14 (+1,34 dB), chênh dự kiến ~0,3 dB; HC_B 95,12. Firmware tc02-van-hanh-1.3 (chỉ đổi tham_so.h).
- Mô phỏng tập hiệu chỉnh +7,44 dB (ket_qua_hc_2026-12-01/hc_v3g14.json): θ 0,85, k 1, g 0 → S_hc 12,2 % (i 1/20, ii 308/1595), FP/giờ_hc 3,0.
  So với hệ số 12 (+6,1 dB): 12,8 %, FP 3,0. Không xấu đi theo VII.4.
- Sự cố công cụ: lay_nhat_ky.py bản cũ làm hai máy khởi động lại lúc 17:09–17:10 (mất giờ, ngừng ghi đến khi đồng bộ lại 17:20–17:21). Đã sửa (mở cổng không đổi DTR/RTS).
- Nhiệt độ chip trong lúc đo: TC-01 35,6–48,6 °C, TC-02 46,7 °C.
