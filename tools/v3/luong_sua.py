"""Tạo luồng sinh hoạt mô phỏng 60 phút để đo FP/giờ_hc trên tập hiệu chỉnh (protocol 2.0, Mục VII.2b).

    python luong_sua.py --nhieu nhieu_hieu_chinh.wav --hoi_thoai hoi_thoai_A_sua/ \
        --cv common_voice_test/ --ir ir/ --ra luong_sua_60p.wav

Nền: tiếng ồn phần hiệu chỉnh lặp nối thành 60 phút. Chèn tiếng nói phủ 25% thời lượng, không chồng lấn:
hội thoại A-hiệu chỉnh giữ nguyên mức; đoạn Common Voice tích chập với đáp ứng xung hành lang 1–5 m
(tên tệp bắt đầu H-) và đặt RMS cao hơn nền 5–15 dB. Ghi kèm luong_sua_60p.csv liệt kê từng đoạn chèn.
Hạt giống 2026.
"""
import argparse
import csv
import glob
import os

import numpy as np

from chung import FS, SEED, ghi_wav, rms
from tang_cuong import chap, doc_16k, phan_co_tin_hieu

PHUT, TI_LE = 60, 0.25


def tao(nhieu, hoi_thoai, cv, irs, rng, phut=PHUT, ti_le=TI_LE):
    n = int(phut * 60 * FS)
    nen = np.tile(nhieu, n // len(nhieu) + 1)[:n].astype(np.float64)
    pn = rms(nen)
    doan = [("hoi_thoai", ten, x) for ten, x in hoi_thoai]
    can = ti_le * n - sum(len(x) for _, _, x in doan)
    thu_tu = rng.permutation(len(cv)) if cv else []
    i = 0
    while can > 0 and len(cv):
        ten, x = cv[thu_tu[i % len(cv)]]
        i += 1
        ten_ir, ir = irs[int(rng.integers(len(irs)))]
        y = chap(x, ir)
        y = y * (pn * 10 ** (rng.uniform(5, 15) / 20) / max(rms(phan_co_tin_hieu(y)), 1e-12))
        doan.append(("common_voice", f"{ten}|{ten_ir}", y))
        can -= len(y)
    rng.shuffle(doan)
    tong = sum(len(x) for _, _, x in doan)
    if tong > n:
        raise ValueError("Tiếng nói dài hơn luồng; giảm số đoạn.")
    khe = rng.dirichlet(np.ones(len(doan) + 1)) * (n - tong)
    vt, bang = 0.0, []
    for (loai, ten, x), k in zip(doan, khe):
        vt += k
        s = int(vt)
        nen[s:s + len(x)] += x
        bang.append([loai, ten, round(s / FS, 2), round((s + len(x)) / FS, 2)])
        vt += len(x)
    m = np.max(np.abs(nen))
    if m > 10 ** (-1 / 20):
        nen *= 10 ** (-1 / 20) / m
    return nen, bang, tong / n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--nhieu", required=True)
    p.add_argument("--hoi_thoai", required=True)
    p.add_argument("--cv", required=True)
    p.add_argument("--ir", default="ir")
    p.add_argument("--ra", default="luong_sua_60p.wav")
    a = p.parse_args()
    rng = np.random.default_rng(SEED)
    doc = lambda d: [(os.path.basename(f), doc_16k(f)) for f in sorted(glob.glob(os.path.join(d, "*.wav")))]
    irs = [(os.path.basename(f), doc_16k(f)) for f in sorted(glob.glob(os.path.join(a.ir, "H-*.wav")))]
    if not irs:
        raise SystemExit("Không thấy đáp ứng xung hành lang (H-*.wav) trong " + a.ir)
    y, bang, phu = tao(doc_16k(a.nhieu), doc(a.hoi_thoai), doc(a.cv), irs, rng)
    ghi_wav(a.ra, FS, y)
    with open(os.path.splitext(a.ra)[0] + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["loai", "nguon", "bat_dau_s", "ket_thuc_s"])
        w.writerows(bang)
    print(f"Đã ghi {a.ra}: {PHUT} phút, tiếng nói phủ {phu * 100:.1f}% thời lượng, {len(bang)} đoạn.")


if __name__ == "__main__":
    main()
