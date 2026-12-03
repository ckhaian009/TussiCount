# Phép thử đồng nhất bit TC-02 qua USB – 02/12/2026 12:25

- Firmware tc02-van-hanh-1.2 (mô hình v3, impulse 1156522 #7), thư viện TussiCount_v3_inferencing 1.0.8 (EIDSP_QUANTIZE_FILTERBANK 0, EIDSP_USE_ESP_DSP 1, ESP_NN 0).
- Tệp thử: du_lieu/2026-12-01/bit_exact/thu_dong_nhat.wav (60 s, 16 kHz), tham chiếu máy tính v3_2b_tdn.csv.
- Kết quả: 119/119 cửa sổ lệch 0 bậc int8; suy luận lớn nhất 117 ms (< 500 ms). ĐẠT (Protocol 7.6, fk22).
- Kết quả chip: chip_tdn_122516.csv.
- Ghi chú công cụ: thu_bit_exact_usb.py sửa 3 lần trong buổi (mở cổng không gây khởi động lại; chờ 0,8 s sau dòng lệnh; gửi từng gói 128 byte cách 1,5 ms vì bộ đệm nhận USB của ESP32-S3 làm rơi dữ liệu khi gửi nhanh). Ba lần chạy trước báo lỗi truyền, mạch không chấm điểm nên không có kết quả bị bỏ.

## Lần 2 – 17:33, firmware tc02-van-hanh-1.3 (hệ số 14)
- 119/119 cửa sổ lệch 0 bậc; suy luận lớn nhất 117 ms. ĐẠT. Kết quả chip: chip_tdn_173339.csv.
