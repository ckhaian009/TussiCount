"""Dựng bộ đáp ứng xung thật (Mục VI.1) từ bản ghi xung quét 30/11, đặt tên theo quy ước README.

    python lam_ir.py du_lieu/2026-11-30 du_lieu/2026-11-30/ir_thuc

Mỗi vị trí: giải chập Farina cả bản ghi, lấy 4 đáp ứng của 4 lần quét, bỏ lần quét có mẫu chạm 0 dBFS hoặc
có PNR thấp hơn lần tốt nhất quá 6 dB, rồi lấy trung bình. Cắt từ 5 ms trước đỉnh, dài 0,8 s, mờ ra 50 ms.
Hai vị trí phát bằng bản −18 dB (ir_lai) không ảnh hưởng hình dạng đáp ứng; tang_cuong.py chuẩn hoá theo RMS.
"""
import csv, os, sys, wave
import numpy as np
from xung_quet import xung_16k, loc_nguoc
from scipy.signal import fftconvolve

FS = 16000
BANG = [  # tên, thư mục, tệp
    ("D1_B2103_dong", "ir", "GHI_0004"), ("D2_B2103_dong", "ir", "GHI_0006"),
    ("D1_B2101_dong", "ir", "GHI_0010"), ("D2_B2101_dong", "ir", "GHI_0012"),
    ("D1_B2102_dong", "ir", "GHI_0036"), ("D2_B2102_dong", "ir_lai", "GHI_0002"),
    ("D1_B2103_mo", "ir_lai", "GHI_0004"), ("D1_B2102_mo", "ir_lai", "GHI_0006"), ("D1_B2101_mo", "ir_lai", "GHI_0009"),
] + [(f"H-T{i}", "ir_lai", f"GHI_{12 + 2 * i:04d}") for i in range(1, 6)] \
  + [(f"H-P{i}", "ir_lai", f"GHI_{22 + 2 * i:04d}") for i in range(1, 6)]

def doc(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768

def main(goc, ra):
    os.makedirs(ra, exist_ok=True)
    x = xung_16k(); inv = loc_nguoc(x, FS); n = len(x)
    bc = []
    for ten, tm, tep in BANG:
        y = doc(os.path.join(goc, tm, tep + ".wav"))
        h = fftconvolve(y, inv); a = np.abs(h); aa = a.copy(); pk = []
        for _ in range(8):
            i = int(np.argmax(aa)); pk.append(i); aa[max(0, i - 3 * FS):i + 3 * FS] = 0
        top = a[pk].max(); pk = sorted(i for i in pk if a[i] > top * 0.5)
        L = int(0.8 * FS); tr = int(0.005 * FS)
        cand = []
        for i in pk:
            if i - tr < 0 or i + int(1.6 * FS) > len(h): continue
            s = h[i - tr:i + int(1.6 * FS)]
            pnr = 20 * np.log10(np.abs(s).max() / np.sqrt(np.mean(s[tr + FS:tr + int(1.5 * FS)] ** 2)))
            cat = int((np.abs(y[max(0, i - n):i]) >= 0.999).sum())
            cand.append((s[:L + tr], pnr, cat))
        best = max(c[1] for c in cand)
        giu = [c for c in cand if c[2] == 0 and c[1] >= best - 6] or [max(cand, key=lambda c: c[1])]
        ir = np.mean([c[0] for c in giu], 0)
        f = int(0.05 * FS); ir[-f:] *= np.linspace(1, 0, f)
        ir /= np.abs(ir).max()
        out = np.round(ir * 32767 * 0.9).astype("<i2")
        with wave.open(os.path.join(ra, ten + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(out.tobytes())
        # PNR của trung bình
        hh = np.mean([c[0] for c in giu], 0)
        bc.append(dict(ten=ten, nguon=f"{tm}/{tep}.wav", so_lan_quet=len(cand), so_lan_giu=len(giu),
                       pnr_tot_nhat_db=round(best, 1), lan_bo_vi_cat_dinh=sum(c[2] > 0 for c in cand)))
        print(bc[-1])
    with open(os.path.join(ra, "bao_cao_ir.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(bc[0])); w.writeheader(); w.writerows(bc)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
