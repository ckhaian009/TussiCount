"""Mô phỏng ma trận truyền 1 chiều cho TussiBridge (hồ sơ sản phẩm Mục 7.2; việc fk25).

    python mo_phong_bridge.py                 # in bảng độ lợi chèn dự đoán cho biến thể A và B
    python mo_phong_bridge.py --kiem_thu      # chạy hai phép thử có đáp án biết trước

Mô hình: sóng phẳng trong ống; phễu hàm mũ chia thành 60 đoạn trụ; mỗi khe nhánh một đầu kín là trở kháng
song song Yb = j·(Sb/ρc)·tan(kc·Leff), Leff = L + δ (δ ≈ 4 mm, hiệu chỉnh đầu khe ước lượng), kc = k·(1 − j·η)
với η là hệ số tổn hao do lớp nỉ lót (η = 0,03 ước lượng; η = 0 là không lót). Miệng phễu và khe
cửa bức xạ như piston không mặt bích. Nguồn là vận tốc thể tích không đổi tại khe. Độ lợi chèn = 10·log10 của
công suất bức xạ có phễu chia không phễu. Đây là ước lượng trước khi in; số chính thức là số đo ở Mục XII.
"""
import argparse
import math

import numpy as np

RHO, C = 1.204, 343.0
DELTA = 0.004
TON_HAO = 0.03



def ong(k, l, S):
    Z = RHO * C / S
    return np.array([[np.cos(k * l), 1j * Z * np.sin(k * l)], [1j * np.sin(k * l) / Z, np.cos(k * l)]])


def song_song(Y):
    return np.array([[1, 0], [Y, 1]], dtype=complex)


def z_buc_xa(k, S):
    a = math.sqrt(S / math.pi)
    return RHO * C / S * (0.25 * (k * a) ** 2 + 1j * 0.61 * k * a)


def cong_suat(T, Zr):
    """Công suất bức xạ khi vận tốc thể tích U = 1 tại đầu vào: giải p_ra = Zr·U_ra."""
    A, B, Cc, D = T[0, 0], T[0, 1], T[1, 0], T[1, 1]
    U_ra = 1.0 / (Cc * Zr + D)
    return 0.5 * abs(U_ra) ** 2 * Zr.real


def phieu(f, hong=(0.137, 0.012), mieng=(0.160, 0.045), L=0.140, nhanh=(), n=60, ton_hao=TON_HAO):
    """nhanh: danh sách (vị trí trên trục phễu m, chiều dài in L m, tiết diện khe Sb m²)."""
    k = 2 * math.pi * f / C
    S0, S1 = hong[0] * hong[1], mieng[0] * mieng[1]
    m = math.log(S1 / S0) / L
    T = np.eye(2, dtype=complex)
    dl = L / n
    for i in range(n):
        x = (i + 0.5) * dl
        T = T @ ong(k, dl, S0 * math.exp(m * x))
        for (vi_tri, Lb, Sb) in nhanh:
            if abs(x - vi_tri) < dl / 2:
                kc = k * (1 - 1j * ton_hao)
                T = T @ song_song(1j * Sb / (RHO * C) * np.tan(kc * (Lb + DELTA)))
    return cong_suat(T, z_buc_xa(k, S1)), m


def khong_phieu(f, hong=(0.137, 0.012)):
    k = 2 * math.pi * f / C
    S0 = hong[0] * hong[1]
    return cong_suat(np.eye(2, dtype=complex), z_buc_xa(k, S0))


# Biến thể B (bản 23/11): ba khe đứng rộng hết bề ngang phễu, sát họng, khe 7 mm lót nỉ 1 mm → 6 mm.
# (vị trí trên trục phễu, chiều dài danh định từ miệng khe tới mặt nắp, tiết diện = bề rộng phễu tại đó × 6 mm)
# Bản trước (3 ống Ø10 ở 70/95/120 mm) chặn gần như 0 dB: tiết diện ống quá nhỏ so với phễu ở giữa.
NHANH_B = [(0.051, 0.026, 0.14497 * 0.006), (0.036, 0.030, 0.14258 * 0.006), (0.020, 0.036, 0.14007 * 0.006)]
F_CHAN = [2860, 2520, 2140]
DAI = [125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300]


def do_loi_dai(nhanh=()):
    out = []
    for fc in DAI:
        fs = fc * 2 ** (np.linspace(-1 / 6, 1 / 6, 9))
        wa = np.mean([phieu(f, nhanh=nhanh)[0] for f in fs])
        w0 = np.mean([khong_phieu(f) for f in fs])
        out.append(10 * math.log10(wa / w0))
    return np.array(out)


def kiem_thu():
    """(1) ống hở hai đầu dài L: |Zin| = 0 tại c/2L. (2) ống có nhánh kín dài Lb: truyền âm cực tiểu tại c/(4·Leff)."""
    L, S = 0.20, 1e-3
    fs = np.linspace(500, 1200, 70001)
    zin = [abs((ong(2 * math.pi * f / C, L, S) @ np.array([0, 1]))[0]) for f in fs]
    f1 = fs[int(np.argmin(zin))]
    ok1 = abs(f1 - C / (2 * L)) / (C / (2 * L)) < 0.005
    print(f"Phép thử 1 · ống hở hai đầu L = 200 mm: cộng hưởng {f1:.1f} Hz, lý thuyết c/2L = {C / 2 / L:.1f} Hz → {'ĐẠT' if ok1 else 'KHÔNG ĐẠT'}")
    Lb, r = 0.034, 0.005
    Leff = Lb + 0.85 * r
    fs = np.linspace(1500, 3500, 20001)
    tr = []
    for f in fs:
        k = 2 * math.pi * f / C
        T = ong(k, 0.05, S) @ song_song(1j * math.pi * r * r / (RHO * C) * math.tan(k * Leff)) @ ong(k, 0.05, S)
        tr.append(cong_suat(T, RHO * C / S + 0j))
    f2 = fs[int(np.argmin(tr))]
    ok2 = abs(f2 - C / (4 * Leff)) / (C / (4 * Leff)) < 0.005
    print(f"Phép thử 2 · nhánh kín Lb = 34 mm (Leff {Leff * 1000:.2f} mm): cực tiểu {f2:.1f} Hz, lý thuyết c/4Leff = {C / 4 / Leff:.1f} Hz → {'ĐẠT' if ok2 else 'KHÔNG ĐẠT'}")
    return ok1 and ok2


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kiem_thu", action="store_true")
    a = p.parse_args()
    if a.kiem_thu:
        raise SystemExit(0 if kiem_thu() else 1)
    _, m = phieu(1000)
    print(f"Phễu hàm mũ: hằng số loe m = {m:.2f} 1/m, tần số cắt m·c/(4π) = {m * C / 4 / math.pi:.0f} Hz")
    A, B = do_loi_dai(), do_loi_dai(NHANH_B)
    print(f"{'dải (Hz)':>9} {'A (dB)':>8} {'B (dB)':>8} {'B − A':>7}")
    for f, x, y in zip(DAI, A, B):
        print(f"{f:>9} {x:8.1f} {y:8.1f} {y - x:7.1f}")
    i = [k for k, f in enumerate(DAI) if 250 <= f <= 1000]
    print(f"Trung bình 250–1.000 Hz: A {np.mean(A[i]):.1f} dB, B {np.mean(B[i]):.1f} dB (ngưỡng nghiệm thu ≥ 3 dB)")
    print(f"Khe nhánh (δ = {DELTA * 1000:.0f} mm, tổn hao nỉ η = {TON_HAO}):")
    for (x, Lb, Sb), f0 in zip(NHANH_B, F_CHAN):
        fs = np.linspace(f0 - 50, f0 + 50, 201)
        d = 10 * math.log10(np.mean([phieu(f, nhanh=NHANH_B)[0] for f in fs]) / np.mean([phieu(f)[0] for f in fs]))
        fs3 = f0 * 2 ** np.linspace(-1 / 6, 1 / 6, 25)
        d3 = 10 * math.log10(np.mean([phieu(f, nhanh=NHANH_B)[0] for f in fs3]) / np.mean([phieu(f)[0] for f in fs3]))
        print(f"  s = {x * 1000:.0f} mm, L in {Lb * 1000:.1f} mm → chặn tại {C / 4 / (Lb + DELTA):.0f} Hz; "
              f"B − A trong {f0} ± 50 Hz: {d:.1f} dB (ngưỡng ≤ −5 dB); dải 1/3 quãng tám: {d3:.1f} dB")
    print("Lưu ý: δ và η là ước lượng; mô hình 1 chiều chỉ dùng để so sánh phương án. Số chính thức là số đo ngày 28/11,")
    print("sau khi dò tần số chặn và kê miếng chêm (mỗi miếng 1 mm ≈ 70–110 Hz).")

if __name__ == "__main__":
    main()
