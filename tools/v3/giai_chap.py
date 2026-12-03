"""Giải chập đáp ứng xung từ bản ghi xung quét, kiểm tra chất lượng, tính T20 (protocol 2.0, Mục VI.1).

    python giai_chap.py ghi_H-T3.wav --ra ir/H-T3.wav
    python giai_chap.py thu_muc_ghi/*.wav --ra_thu_muc ir/        # cả buổi; báo cáo ir/bao_cao.csv

Các bước: giải chập bằng bộ lọc ngược Farina → tìm 4 đỉnh cách nhau 8 s → căn theo tương quan chéo
và lấy trung bình → cắt 5 ms trước đỉnh trực tiếp đến 1,0 s sau → làm mờ 50 ms cuối → chuẩn hoá đỉnh về 1.
Đạt khi tỉ số đỉnh trên nhiễu (PNR) ≥ 35 dB; không đạt thì đo lại vị trí đó.
"""
import argparse
import csv
import glob
import os

import numpy as np
from scipy.signal import butter, fftconvolve, sosfiltfilt

from chung import FS, db, doc_wav, ghi_wav
from xung_quet import LAN, NGHI, T, loc_nguoc, xung_16k

TRUOC, SAU, MO = 0.005, 1.0, 0.05
NGUONG_PNR = 35.0
OCTAVE = [500, 1000, 2000, 4000]


def giai_chap(y, fs=FS, lan=LAN, giu_muc=False):
    if fs != FS:
        raise ValueError(f"Bản ghi phải ở {FS} Hz (đang là {fs} Hz).")
    x = xung_16k()
    h = fftconvolve(y, loc_nguoc(x, fs))
    chu_ky = int(round((T + NGHI) * fs))
    a = np.abs(h)
    # đỉnh lớn nhất, rồi dò các đỉnh cách nhau đúng một chu kỳ
    k0 = int(np.argmax(a))
    dinh = sorted({k0 + j * chu_ky for j in range(-lan + 1, lan)
                   if 0 <= k0 + j * chu_ky < len(a) and a[max(0, k0 + j * chu_ky - 200):k0 + j * chu_ky + 200].max() > 0.3 * a[k0]})
    if len(dinh) < lan:
        raise ValueError(f"Chỉ tìm thấy {len(dinh)}/{lan} lần xung quét; kiểm tra bản ghi.")
    dinh = dinh[:lan]
    nt, ns = int(TRUOC * fs), int(SAU * fs)
    doan = []
    for d in dinh:
        o = d - 200 + int(np.argmax(a[d - 200:d + 200]))        # tinh chỉnh vị trí đỉnh
        if o - nt - 64 < 0 or o + ns + 64 > len(h):
            raise ValueError("Bản ghi bị cắt sát lần xung quét đầu hoặc cuối.")
        doan.append((o, h[o - nt - 64:o + ns + 64]))
    goc = doan[0][1]
    can = []
    for _, s in doan:                                         # căn theo tương quan chéo ±64 mẫu
        c = np.correlate(s, goc[64:-64], mode="valid")
        lech = int(np.argmax(c))
        can.append(s[lech:lech + nt + ns])
    ir = np.mean(can, axis=0)
    # nhiễu nền: 0,8 s ngay trước đỉnh của lần thứ hai (vùng sau đuôi vang của lần đầu)
    n0 = doan[1][0] - int(0.9 * fs)
    nen = h[n0:n0 + int(0.8 * fs)]
    pnr = db(np.max(np.abs(ir)) / (np.sqrt(np.mean(nen ** 2)) + 1e-20) / np.sqrt(lan))
    w = np.ones(len(ir))
    m = int(MO * fs)
    w[-m:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(m) / m)
    ir = ir * w
    ir = ir / 4.0 if giu_muc else ir / np.max(np.abs(ir))
    return ir, pnr


def schroeder_t(ir, fs, f=None, tu=-5.0, den=-25.0):
    """Thời gian vang suy từ đường cong tích phân ngược Schroeder (T20 nhân 3 = RT60)."""
    x = ir
    if f:
        sos = butter(4, [f / np.sqrt(2), min(f * np.sqrt(2), fs / 2 * 0.98)], btype="band", fs=fs, output="sos")
        x = sosfiltfilt(sos, ir)
    e = x[int(np.argmax(np.abs(x))):] ** 2
    # cắt phần nhiễu cuối: điểm mà năng lượng trượt 20 ms chạm nền (10% cuối)
    nen = np.mean(e[-len(e) // 10:])
    ke = np.convolve(e, np.ones(int(0.02 * fs)) / int(0.02 * fs), mode="same")
    cat = len(e)
    duoi = np.where(ke < nen * 2.0)[0]
    if len(duoi):
        cat = max(int(0.1 * fs), int(duoi[0]))
    e = np.maximum(e[:cat] - nen, 0)
    s = np.cumsum(e[::-1])[::-1]
    L = 10 * np.log10(s / s[0] + 1e-30)
    t = np.arange(len(L)) / fs
    i = np.where((L <= tu) & (L >= den))[0]
    if len(i) < 10:
        return float("nan")
    k = np.polyfit(t[i], L[i], 1)[0]
    return float(-60.0 / k)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ghi", nargs="+")
    p.add_argument("--ra", help="tệp IR ra (khi chỉ có một bản ghi)")
    p.add_argument("--ra_thu_muc", default="ir")
    p.add_argument("--giu_muc", action="store_true", help="giữ mức tuyệt đối (chia 4) thay vì chuẩn hoá đỉnh; dùng cho so sánh TussiBridge A/B")
    a = p.parse_args()
    tep = [f for g in a.ghi for f in (glob.glob(g) or [g])]
    dong = []
    for f in tep:
        ten = os.path.splitext(os.path.basename(f))[0].replace("ghi_", "")
        ra = a.ra if (a.ra and len(tep) == 1) else os.path.join(a.ra_thu_muc, ten + ".wav")
        try:
            fs, y = doc_wav(f)
            ir, pnr = giai_chap(y, fs, giu_muc=a.giu_muc)
            ghi_wav(ra, fs, ir if a.giu_muc else ir * 0.999, bit16=False)
            t = {o: schroeder_t(ir, fs, o) for o in OCTAVE}
            dat = pnr >= NGUONG_PNR
            dong.append([ten, f"{pnr:.1f}", "ĐẠT" if dat else "ĐO LẠI"] + [f"{t[o]:.2f}" for o in OCTAVE])
            print(f"{ten:16s} PNR {pnr:5.1f} dB  {'ĐẠT' if dat else 'ĐO LẠI'}  T20→RT60 " +
                  " ".join(f"{o}:{t[o]:.2f}s" for o in OCTAVE))
        except Exception as e:  # báo từng tệp, không dừng cả buổi
            dong.append([ten, "", f"LỖI: {e}"] + [""] * len(OCTAVE))
            print(f"{ten:16s} LỖI: {e}")
    os.makedirs(a.ra_thu_muc, exist_ok=True)
    with open(os.path.join(a.ra_thu_muc, "bao_cao.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["vi_tri", "pnr_db", "ket_qua"] + [f"rt60_{o}hz_s" for o in OCTAVE])
        w.writerows(dong)


if __name__ == "__main__":
    main()
