# Chạy thử 24 giờ TC-02 (VIII.1.b) – KẾT QUẢ: ĐẠT

Cửa sổ: 02/12/2026 18:21 → 03/12/2026 18:20 (1.440 phút). TC-02 tc02-van-hanh-1.3 chạy sạc dự phòng; Gateway TC_Gateway_Pin chạy sạc dự phòng.

| Tiêu chí | Yêu cầu | Kết quả |
| --- | --- | --- |
| Phút có nhật ký | ≥ 95 % | 1.440/1.440 (100 %), không chỗ hở, không khởi động lại |
| Lỗi ghi (flash thay thẻ) | 0 | 0 (loi_the = 0 mọi phút) |
| Gói đến Gateway | ≥ 99 % | 1.448/1.449 gói “min” (99,93 %), thiếu seq 222 ≈ 22:02 02/12 |

Phụ: nhiệt độ chip 46,7–51,7 °C; heap tối thiểu 134.168 B (không đổi); suy luận lớn nhất 115–119 ms; 0 khung mất; 0 cửa sổ bỏ qua; 0 sự kiện ho trong 24 giờ.

Gateway (đọc 03/12 18:29): {"KET_QUA":"min TC-02 1448/1449 (99.93 %)","so_doan":1,"ev":0,"vuot":0,"gw_bat":5}; GW THIEU: [222].
Nhật ký TC-02: 179.053 dòng, SHA-256 thiết bị 1ee10d27f49d5b1599d99c5d5d46e61679fc9445908363c977ff9d51686f8914; đọc lần 3 khớp trực tiếp (lần 1 thiếu 11 dòng, lần 2 thiếu 2 dòng; XVII dòng 30).

## Ghi chép lúc bắt đầu (02/12)

- TC-02 firmware tc02-van-hanh-1.3 (hệ số 14; nhãn fw8 trong gói ESP-NOW vẫn là "tc02v1.2" – nhãn viết tay chưa đổi, không nạp lại để giữ đúng bản đã qua bit-exact 17:33).
- Vị trí: hành lang tầng 1 cạnh TC-01, cách cửa B2.103 ~1 m; nguồn sạc dự phòng.
- Gateway: TC_Gateway_Pin (sổ gói lưu NVS), sạc dự phòng, phòng gần nhất; đã GW XOA trước khi lắp.
- Phút ghi đầu tiên: 18:20 (gói "min" seq 1, t = 18:21:00). Kết thúc dự kiến: 18:20 ngày 03/12/2026.
- Kiểm tra 18:36: GW? → min TC-02 16/16 (100,00 %), so_doan 1.
- Trễ so với kế hoạch 12:00 vì dời đo cân bằng và chạy sau khi chỉnh hệ số (doc Việc ngày 02/12).
