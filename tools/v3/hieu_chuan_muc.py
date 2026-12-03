"""Hiệu chuẩn mức âm TC-02: lập phương trình quy đổi dBFS → dB(A) (Protocol 2.0, Mục V.2b).

    python hieu_chuan_muc.py muc.csv --ra hieu_chuan_muc.json

muc.csv có hai cột: tep,dba — tệp WAV TC-02 ghi lúc phát nhiễu hồng, và số đọc trên UT353 đặt sát micro.
Với mỗi tệp: lấy 20 s ở giữa, lọc trọng số A, tính mức RMS (dBFS). Hồi quy tuyến tính dba = a + b·dBFS(A).
Báo cáo a, b, R² và sai số dư lớn nhất. Cần đủ 5 mức trong khoảng 45–85 dB(A).
"""
import argparse
import csv
import json

import numpy as np
from scipy.signal import bilinear_zpk, zpk2sos, sosfilt

from chung import db, doc_wav, rms


def loc_a(fs):
    """Bộ lọc trọng số A (IEC 61672) chuyển sang số bằng biến đổi song tuyến; chuẩn hoá 0 dB ở 1 kHz."""
    f1, f2, f3, f4 = 20.598997, 107.65265, 737.86223, 12194.217
    z = [0, 0, 0, 0]
    p = [-2 * np.pi * f1] * 2 + [-2 * np.pi * f2, -2 * np.pi * f3] + [-2 * np.pi * f4] * 2
    zd, pd, kd = bilinear_zpk(z, p, 1.0, fs)
    sos = zpk2sos(zd, pd, kd)
    w = np.exp(2j * np.pi * 1000 / fs)
    h = np.prod([(s[0] + s[1] / w + s[2] / w ** 2) / (s[3] + s[4] / w + s[5] / w ** 2) for s in sos])
    sos[0, :3] /= abs(h)
    return sos


def muc_a(duong_dan):
    fs, x = doc_wav(duong_dan)
    x = x - np.mean(x)
    if len(x) > 22 * fs:
        g = len(x) // 2
        x = x[g - 10 * fs:g + 10 * fs]
    return db(rms(sosfilt(loc_a(fs), x)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv")
    p.add_argument("--ra", default="hieu_chuan_muc.json")
    a = p.parse_args()
    with open(a.csv, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f)]
    L = np.array([muc_a(r["tep"]) for r in dong])
    A = np.array([float(r["dba"].replace(",", ".")) for r in dong])
    b, c = np.polyfit(L, A, 1)
    du = A - (c + b * L)
    r2 = 1 - np.sum(du ** 2) / np.sum((A - A.mean()) ** 2)
    for r, l, d in zip(dong, L, du):
        print(f"{r['tep']:28s} {l:7.1f} dBFS(A)   UT353 {float(r['dba'].replace(',', '.')):5.1f} dB(A)   dư {d:+.2f}")
    print(f"\ndB(A) = {c:.2f} + {b:.3f} × dBFS(A)    R² = {r2:.4f}    dư lớn nhất {np.max(np.abs(du)):.2f} dB")
    if abs(b - 1) > 0.1:
        print("Lưu ý: hệ số góc lệch xa 1 — kiểm tra có mức nào bị cắt đỉnh hoặc lẫn tiếng ồn nền.")
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(dict(a=round(c, 3), b=round(b, 4), r2=round(r2, 5), du_lon_nhat_db=round(float(np.max(np.abs(du))), 2),
                       so_muc=len(dong), dong=[dict(tep=r["tep"], dbfs_a=round(float(l), 2), dba=float(r["dba"].replace(",", ".")))
                                                for r, l in zip(dong, L)]), f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
