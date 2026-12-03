# Bộ công cụ v3: dữ liệu và chấm điểm vòng Chung kết

Các công cụ dưới đây thực hiện đúng các mục của Đề cương nghiên cứu số 02/ĐC-LVS (Protocol 2.0). Bộ công cụ chỉ cần Python 3.9 trở lên, numpy và scipy (`pip install numpy scipy`). Mọi phép ngẫu nhiên dùng hạt giống 2026, trừ thứ tự vị trí K1 dùng 2027.

**Trước khi dùng với dữ liệu thật, chạy `python kiem_thu.py`.** Lần chạy ngày 23/11/2026 cho kết quả 12/12 phép thử đạt.

## Thứ tự sử dụng

| Ngày | Công cụ | Mục protocol | Việc |
|---|---|---|---|
| 25/11 | `xung_quet.py` | VI.1 | Tạo tệp phát `xung_quet_48k.wav`. Phát từ laptop, âm lượng cố định cả buổi. |
| 25/11 | `giai_chap.py` | VI.1 | Giải chập bản ghi của TC-02 thành đáp ứng xung (IR). Vị trí nào báo “ĐO LẠI” (PNR < 35 dB) thì đo lại. |
| 25/11 | `pho_13.py` | VI.1đ | Tính suy hao qua cửa: lấy bản ghi nhiễu hồng khi cửa mở trừ khi cửa đóng. |
| 26/11 17:00 | `chia_nhom.py` | V.1 | Chia nhóm. Commit `chia_nhom.csv` ngay sau khi chạy. |
| 26/11 | `thu_tu_vi_tri.py` | VI.3 | In bảng thứ tự vị trí cho buổi ghi ho. |
| 26–27/11 | `bam_khoa.py` | V.1d | Cắt bản ghi theo người và khoá dữ liệu nhóm B vào `khoa/`. |
| 27–30/11 | `tang_cuong.py` | VI.6 | Tăng cường dữ liệu. Đọc `bao_cao.csv` để chắc không tệp nào lệch SNR. |
| 29/11 | `luong_sua.py` | VII.2b | Tạo luồng sinh hoạt mô phỏng 60 phút để tính FP/giờ_hc. |
| 28/11 | `pho_13.py` | XII | Tính độ lợi chèn của TussiBridge, và mức tại các tần số chặn. |
| 25/11 | `mo_phong_bridge.py` | việc fk25 | Ước lượng độ lợi chèn bằng ma trận truyền, trước khi in phễu. |
| 02/12 | `thu_tu_vi_tri.py --k1` | X.1 | In bảng thứ tự vị trí cho buổi K1. |
| 04/12 | `cham_k.py` | XI | Chấm K1 và K3 một lần. |

## Quy ước tên tệp đáp ứng xung

- **Hành lang:** `H-T1.wav` đến `H-T5.wav`, và `H-P1.wav` đến `H-P5.wav`.
- **Trong phòng, cửa đóng:** `D1_B2103_dong.wav`, `D2_B2103_dong.wav`, và tương tự cho 2 phòng còn lại.
- **Cửa mở:** `D1_B2103_mo.wav` và tương tự cho 2 phòng còn lại.

`tang_cuong.py` nhận ra đáp ứng cửa đóng nhờ chữ `_dong` trong tên tệp. `luong_sua.py` chỉ dùng các tệp bắt đầu bằng `H-`.

## Kết quả mô phỏng TussiBridge (23/11/2026)

**Phễu hàm mũ:** tần số cắt 288 Hz. Độ lợi chèn dự đoán trung bình 250–1.000 Hz là khoảng 9 dB. Mô hình bỏ qua tổn hao và hình dạng thật của khe cửa, nên con số thật sẽ thấp hơn; số chính thức lấy từ phép đo ở Mục XII.

**Phần chặn λ/4 của phễu B:**

- **Bản ống tròn Ø10 (đã bỏ).** Ống đặt ở 70–120 mm, nơi phễu đã rộng 3.000–5.000 mm², còn ống chỉ có 78 mm². Kể cả sau khi sửa chiều dài cho đúng tần số, mô hình vẫn cho mức chặn gần 0 dB.
- **Bản khe (từ 23/11).** Thay bằng 3 khe đứng rộng hết bề ngang phễu, đặt sát họng tại 20, 36 và 51 mm trên trục. Khe dày 7 mm, lót nỉ còn 6 mm; chiều dài danh định 36, 30 và 26 mm. Mô phỏng có tổn hao nỉ (η = 0,03) cho mức chặn −13,7 / −17,7 / −7,6 dB tại 2,14 / 2,52 / 2,86 kHz, trong khi ngưỡng là ≤ −5 dB.
- **Chỉnh bằng miếng chêm.** Hiệu chỉnh đầu khe (δ ≈ 4 mm) chỉ là ước lượng. Vì vậy mỗi khe chỉnh được ±2 mm bằng miếng chêm 1 mm, theo bước chỉnh tần số ở Mục XII.b.
- **Tác dụng phụ.** Mô hình dự đoán phễu B kém phễu A khoảng 10 dB ở dải 800 Hz. Trung bình 250–1.000 Hz vẫn đạt +9,0 dB. Kết quả đo thế nào cũng báo cáo đúng như đo được.
