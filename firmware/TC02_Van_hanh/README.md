# TC02_Van_hanh — firmware vận hành TC-02 (tc02-van-hanh-1.0, 01/12/2026)

Dựng từ `TC01_Van_hanh` bản 1.2 (nhật ký flash). Cùng thư viện mô hình `TussiCount_v1v2_inferencing` như TC-01.

## Khác TC-01
| Mục | TC-02 |
|---|---|
| Mô hình đếm | v2 (Impulse #3) — Mục VII.4 giữ v2 (ket_qua_hc_2026-12-01) |
| Ngưỡng; k; g | 0,90; 1; 0 s (không loại sự kiện dài) |
| Hệ số quy đổi mẫu | 4 (giống ghi-usb-1.1, hiệu chuẩn 1.3) |
| Nhật ký | flash trên chip (`tc_nhat_ky_flash.h`), lấy về bằng `tools/v3/lay_nhat_ky.py` |
| ESP-NOW | gói sự kiện ngay khi gộp xong, gói mỗi phút; kênh 1, 2 dBm (Wi-Fi không tắt hẳn radio) |
| Truyền âm thanh | lệnh `GHI BAT` / `GHI TAT` qua USB, gói TC2A như ghi-usb-1.1 → `tools/v3/ghi_usb.py` |

## Nạp
Arduino IDE: ESP32S3 Dev Module · USB CDC On Boot: Enabled · Flash 16MB · PSRAM: OPI PSRAM ·
**Partition: 16M Flash (3MB APP/9.9MB FATFS)** (nhật ký nằm ở phân vùng "ffat", không gắn FATFS). Serial 115200.
Lần đầu khởi động sau khi nạp: nhật ký trống, dòng "Nhat ky flash: OK".

## Lấy nhật ký
Thoát Arduino IDE, rồi:
```
python3 tools/v3/lay_nhat_ky.py --thiet_bi TC-02 --ra du_lieu/nhat_ky/TC-02_$(date +%F_%H%M)
```
Kiểm SHA-256 do thiết bị tính; khớp mới ghi CSV. Xoá nhật ký (chỉ sau khi đã lấy và sao lưu): `--xoa`.

## Đã thử trên máy tính
`firmware/kiem_thu_may_tinh/test_nhat_ky_flash.cpp`: 3.000 vòng, 1.418 lần mất điện ngẫu nhiên (giữa lúc ghi byte và
giữa lúc xoá sector): 0 bản ghi sai, 0 lỗ hổng, stt luôn tăng — ĐẠT.
Chưa biên dịch cho ESP32 (máy ảo không tải được bộ công cụ ESP32): biên dịch trên Mac trước khi nạp.
