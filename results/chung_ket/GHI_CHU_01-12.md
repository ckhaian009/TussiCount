# Chọn mô hình v3 và cổng Kurtosis – 01/12/2026

## Nhánh #7 (v3-2b: v2 + mẫu âm khó)
- Lý do: v3-2, v3-3 đã chồng nhầm lên v3-1 (bị loại); chạy lại bước "mẫu âm khó" đúng thứ tự trên nền v2 (Mục XVII nháp dòng 12).
- Edge Impulse dự án 1156522, Impulse #7 "v3-2b v2 + am kho", learn block 24. Tập huấn luyện: dữ liệu v2 (gồm tăng cường tang_cuong=1, 348 mẫu bật lại 08:00) + 7.997 mẫu âm khó b2; b1 (IR tổng hợp thực đo) và b3 (ho nhóm A) tắt.
- Cấu hình huấn luyện chép nguyên của v2 (training/keras/15): 100 epoch, lr 0,005, batch 32, tách kiểm tra theo `nhom`.
- Sinh đặc trưng xong 08:07; huấn luyện 08:09–08:28; xuất thư viện 08:30.
- Kiểm tra int8 trên Edge Impulse: 92,3 % (ho 2.203/2.592; không ho 4.262/4.415).
- Thư viện C++ (deployment 6): tussicount-cpp-mcu-v6-v3-2b-v2-+-am-kho.zip, SHA-256 464e08db…a9380d.
- Thư viện Arduino (deployment 7): ei-tussicount-arduino-1.0.7-v3-2b-v2-+-am-kho.zip, SHA-256 f59b4eae…fb6480; đổi tên thành TussiCount_v3_inferencing (TussiCount_v3_inferencing.zip, SHA-256 5cfa3bb0…fc7c1) để không trùng thư viện v1v2 của TC-01.

## Kết quả trên tập hiệu chỉnh (danh_gia_hc.py, hc_v3_2b.json)
| Mô hình | Ngưỡng; k; g | (i) ho thật P1/P3 | (ii) COUGHVID | S_hc | FP/giờ_hc |
|---|---|---|---|---|---|
| v2 (mốc) | 0,90; 1; 0 | 0/20 | 389/1595 | 12,2 % | 4 |
| #7 | 0,85; 1; 0 | 0/20 | 370/1595 | 11,6 % | 3 |

Quyết định theo VII.4a: GIỮ #7 (FP giảm 4 → 3, S_hc giảm 0,6 điểm % ≤ 2). Lưu ý: chênh 1 FP trên luồng 60 phút nằm trong dao động ngẫu nhiên; cả hai mô hình bắt 0/20 tiếng ho thật P1/P3 ở ngưỡng vận hành (θ 0,5: #7 bắt 6/20 với 25 FP/giờ).

## Cổng Kurtosis (cong_kurtosis.py, kurt_v3_2b.json)
- Định nghĩa: mỗi cửa sổ 1 s bước 0,5 s, lọc 300–4.000 Hz (Butterworth bậc 4), κ = m4/m2²; cửa sổ chỉ vượt ngưỡng khi p ≥ θ và κ ≥ κ0. Lưới κ0 {3,5; 4; 5; 6; 8; 10; 12} × lưới θ, k, g, loại > 2 s.
- Tốt nhất κ0 3,5: θ 0,85, S_hc 11,6 %, FP 3 — y như không cổng → BỎ (VII.4a không thỏa; bằng nhau ưu tiên ít thành phần).
- Khám phá (không dùng để chọn): trung vị κ ở tiếng ho thật 12,0, ở luồng sinh hoạt 3,1; κ0 12 cho θ 0,65, 3/20 ho thật, S_hc 11,3 %, FP 3.
- v3b (PCEN) không làm: không kịp huấn luyện thêm trước đóng băng.

## Firmware TC-02 tc02-van-hanh-1.1
- MO_HINH_DEM 3: chỉ chạy #7 (impulse_handle_1156522_7); θ 0,85, k 1, g 0; tệp _diem.csv một cột p_cough_v3; FW8 "tc02v1.1".
- Biên dịch trên Mac 10:33: 1.260.999 byte (40 %), RAM 53.848 byte; phân vùng 16M Flash (3MB APP/9.9MB FATFS).
- Tham chiếu phép thử đồng nhất: THAM_CHIEU_V3 (119 cửa sổ, 60 s đầu data/luong_kiem_tra/sach.wav); bộ chạy máy tính tái tạo đúng THAM_CHIEU_V2 cũ (lệch 0). Tệp thử: du_lieu/2026-12-01/bit_exact/thu_dong_nhat.wav.
- SHA-256: TC02_Van_hanh.ino 03ef5526…0de2; tham_so.h a4a39ba1…0147 (trước đóng băng, có thể đổi sau hiệu chuẩn lần 2).
