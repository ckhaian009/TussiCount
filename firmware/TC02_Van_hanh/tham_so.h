// Tham số của firmware vận hành TussiCount. Mọi giá trị trong tệp này được ĐÓNG BĂNG cùng firmware
// (Protocol mục 8, 12, 16.8, 16.13): sau khi đóng băng không sửa cho đến khi chấm xong.
// Mạng Wi-Fi và địa chỉ NTP không thuộc phần đóng băng nên nằm trong tệp /cauhinh.txt trên thẻ nhớ.
#pragma once

// ---------- Thiết bị ----------
#define TEN_THIET_BI "TC-02"
#define PHIEN_BAN_FW "tc02-van-hanh-1.3"   // dựng từ TC-01 van-hanh-1.2-flash; 1.1: mô hình v3 (Impulse #7), 01/12/2026

// ---------- Mô hình ----------
// Thiết bị chấm MỌI cửa sổ bằng CẢ HAI mô hình (v1 = Impulse #2, v2 = Impulse #3 tăng cường) và ghi điểm của cả hai
// ra thẻ, nên đêm chạy trước khi chọn mô hình (Protocol 16.7) vẫn tính lại được bằng mô hình được chọn.
// MO_HINH_DEM chỉ quyết định mô hình nào gộp sự kiện trực tiếp trên thiết bị (tệp _su_kien.csv): 1 = v1, 2 = v2.
// TC-02 (01/12/2026): MO_HINH_DEM 3 = chỉ chạy v3 (Impulse #7, thư viện TussiCount_v3_inferencing); tệp _diem.csv một cột điểm.
#define MO_HINH_DEM 3

// ---------- Ngưỡng và bộ lọc sau phân loại (Protocol 2.0 Mục VII.4) ----------
// TC-02: theo bảng phân tích thành phần 01/12/2026 (ket_qua_hc_2026-12-01): v3 = Impulse #7 (v2 + mẫu âm khó), θ = 0,85,
// k = 1, g = 0 s, không loại sự kiện dài (S_hc 11,6 %, FP/giờ_hc 3,0; v2 cũ: 12,2 % và 4,0).
// Điền giá trị do tools/chay_mo_hinh/chon_nguong.py chọn trên phần để sửa, rồi đóng băng.
// Điểm của MỌI cửa sổ vẫn được ghi ra thẻ (tệp _diem.csv), nên số đếm có thể tính lại bằng gop_su_kien.py
// với ngưỡng đã đóng băng cho các đêm chạy trước thời điểm đóng băng.
const float NGUONG = 0.85f;       // θ: cửa sổ vượt ngưỡng khi p_cough ≥ θ
const int K_CUA_SO = 1;           // số cửa sổ vượt ngưỡng tối thiểu của một sự kiện (1 hoặc 2)
const float G_NGHI_S = 0.0f;      // khoảng nghỉ tối thiểu giữa hai sự kiện: 0; 0,5 hoặc 1 giây

// ---------- Quy đổi mẫu micro (Protocol 16.8) ----------
// Mẫu 32 bit của INMP441 → 16 bit: (raw × HE_SO_KHUECH_DAI) >> 16, chặn trong giới hạn 16 bit.
// Cân bằng khuếch đại (Mục IX.b, 01/12/2026 21:11–21:15, nhiễu hồng ~70 dB(A), hai máy cạnh nhau trong vỏ): ở hệ số 4,
// TC-01 (hệ số 8, micro bán kết) cao hơn TC-02 (micro mới) 9,4 dB LAeq. Đặt hệ số 12 (+9,54 dB) → chênh còn ~0,1 dB.
// Mô phỏng trên tập hiệu chỉnh (+6,1 dB so với dữ liệu ghi bằng micro mượn): cấu hình đã chọn giữ FP 3/giờ, S_hc 12,8 %.
// Đo xác nhận 02/12/2026 (hệ số 12, nhiễu hồng, hai máy cạnh nhau, đo hai lần có đổi chỗ): 17:06–17:08 TC-01 cao hơn 2,4 dB,
// 17:23–17:24 (đổi chỗ) cao hơn 0,9 dB → chênh do máy (trung bình hai vị trí) 1,65 dB > 1 dB. Đặt hệ số 14 (+1,34 dB)
// → chênh còn ~0,3 dB. Mô phỏng +7,44 dB trên tập hiệu chỉnh: θ 0,85 k 1 g 0 → S_hc 12,2 %, FP 3/giờ (không xấu đi).
const int HE_SO_KHUECH_DAI = 14;

// ---------- Hiệu chuẩn mức âm (Protocol 7.5) ----------
// dB(A) = HC_A × dBFS + HC_B, lập bằng hồi quy với máy đo UT353. Chưa hiệu chuẩn thì để DA_HIEU_CHUAN false:
// cột dB(A) trong nhật ký để trống, cột dBFS vẫn ghi để quy đổi lại sau.
// Hiệu chuẩn lần 2 (01/12/2026, micro mới trong vỏ, 7 mức 57–79 dB(A), R² 0,9932) ở hệ số 4: dB(A) = 106,55 + 1,050 × dBFS(A);
// quy về hệ số 14: 106,55 − 1,050 × 20·log10(14/4) = 106,55 − 1,050 × 10,88 = 95,12.
const bool DA_HIEU_CHUAN = true;
const float HC_A = 1.050f;
const float HC_B = 95.12f;

// ---------- Chân nối (ESP32-S3 N16R8) ----------
const int PIN_MIC_SCK = 4;
const int PIN_MIC_WS = 5;
const int PIN_MIC_SD = 6;
const int PIN_SD_CS = 15;     // thẻ nhớ dời từ 10–13 sang 15–18 ngày 12/11
const int PIN_SD_MOSI = 16;
const int PIN_SD_SCK = 17;
const int PIN_SD_MISO = 18;
// Đo điện áp nguồn: cầu chia 100 kΩ / 100 kΩ từ chân 5V xuống chân ADC này. Chưa lắp cầu chia thì để -1
// (cột điện áp trong nhật ký để trống).
const int PIN_DIEN_AP = -1;
const float HE_SO_CAU_CHIA = 2.0f;

// ---------- Thời gian ----------
const uint32_t NTP_CHU_KY_MS = 30UL * 60UL * 1000UL;   // đồng bộ NTP mỗi 30 phút (16.5)
#define MUI_GIO "ICT-7"                                 // giờ Việt Nam, UTC+7
