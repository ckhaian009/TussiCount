# Phép thử 10.000 gói Gateway – 01/12/2026

| Lần | Tệp | Kết quả | Ghi chú |
|---|---|---|---|
| 1 | dem_goi_173254.csv | không dùng | bộ gửi đang chạy từ lúc nạp rồi bị cắm lại: lẫn hai chuỗi seq |
| 2 | (cùng phiên 17:35–17:54) | dừng ở 5.527 gói, 99,51 % | script khác (ghi_usb.py) mở nhầm cổng Gateway → lỗi "multiple access on port" |
| 3 | dem_goi_175843.csv | 9.727/10.000 = 97,27 % – CHƯA ĐẠT | 33,6 phút; 206/260+ lần mất là mất lẻ 1 gói; tỉ lệ mất tăng 3–5 lần đúng các khoảng phát nhiễu hồng qua loa Bluetooth (18:05–18:12, 18:17–18:22) → nghi nhiễu 2,4 GHz (ESP-NOW broadcast, 2 dBm, không gửi lại) |

Việc tiếp: chạy lại tối 01/12 khi không phát Bluetooth. Nếu vẫn < 99 %: gửi mỗi gói 2 lần (Gateway bỏ trùng theo seq) hoặc tăng công suất phát; khai Mục XVII.
| 4 | dem_goi_212957.csv | **9.996/10.000 = 99,96 % – ĐẠT** | 21:29:57–22:03:29 (33,5 phút), Bluetooth tắt, cùng bố trí; 0 gói lặp, 0 dòng lỗi. Xác nhận lần 3 thất bại do nhiễu Bluetooth. |
