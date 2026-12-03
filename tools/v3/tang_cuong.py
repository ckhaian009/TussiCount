"""Tăng cường dữ liệu bằng đáp ứng xung thực đo và tiếng ồn thực (protocol 2.0, Mục VI.6).

    python tang_cuong.py --vao coughvid_train/ --ir ir/ --nhieu nhieu_huan_luyen.wav \
        --ra tang_cuong/cough/ --ban 1 --snr 0 20 --ti_le_cua 0.3
    python tang_cuong.py --vao hoi_thoai_A/ --nhieu nhieu_huan_luyen.wav --ra tang_cuong/noise/ --ban 2 --khong_ir

Quy ước tên đáp ứng xung: tệp có "_dong" trong tên là đáp ứng cửa đóng (6 tệp); các tệp còn lại là hành lang
và cửa mở. Mỗi tệp đầu vào cho --ban bản tăng cường. SNR tính bằng RMS phần có tín hiệu (khung 20 ms có năng
lượng trong vòng 30 dB so với khung mạnh nhất) chia RMS tiếng ồn. Tệp có đỉnh > −1 dBFS được chuẩn hoá về
−1 dBFS (nhân chung, SNR giữ nguyên). Ghi bao_cao.csv: SNR yêu cầu, SNR đo lại, đỉnh, đáp ứng xung đã dùng.
Hạt giống 2026.
"""
import argparse
import csv
import glob
import os

import numpy as np
from scipy.signal import fftconvolve, resample_poly

from chung import FS, SEED, db, doc_wav, ghi_wav, rms

DINH_MAX = 10 ** (-1 / 20)


def phan_co_tin_hieu(x, fs=FS, khung=0.02, nguong=30.0):
    n = max(1, int(khung * fs))
    k = len(x) // n
    if k == 0:
        return x
    e = np.mean(x[:k * n].reshape(k, n) ** 2, axis=1)
    giu = e >= e.max() * 10 ** (-nguong / 10)
    return x[:k * n].reshape(k, n)[giu].ravel()


def tron(s, nhieu_doan, snr_db):
    """Trộn s với đoạn nhiễu cùng độ dài ở SNR yêu cầu; trả về (y, hệ số)."""
    ps = rms(phan_co_tin_hieu(s))
    pn = rms(nhieu_doan)
    g = ps / (pn * 10 ** (snr_db / 20)) if pn > 0 else 0.0
    return s + g * nhieu_doan, g


def snr_do_lai(s, n):
    return db(rms(phan_co_tin_hieu(s)) / max(rms(n), 1e-20))


def chap(s, ir):
    y = fftconvolve(s, ir)[:len(s)]
    # giữ năng lượng tương đương: chuẩn hoá theo RMS phần có tín hiệu trước và sau
    a, b = rms(phan_co_tin_hieu(s)), rms(phan_co_tin_hieu(y))
    return y * (a / b) if b > 0 else y


def doc_16k(f):
    fs, x = doc_wav(f)
    if fs != FS:
        from math import gcd
        g = gcd(fs, FS)
        x = resample_poly(x, FS // g, fs // g)
    return x


def tang_cuong_mot(s, ir_cua, ir_khac, nhieu, rng, snr=(0, 20), ti_le_cua=0.3, dung_ir=True):
    ten_ir = ""
    if dung_ir:
        bo = ir_cua if (ir_cua and rng.random() < ti_le_cua) else ir_khac or ir_cua
        ten_ir, ir = bo[int(rng.integers(len(bo)))]
        s = chap(s, ir)
    if len(nhieu) <= len(s):
        nhieu = np.tile(nhieu, len(s) // len(nhieu) + 2)
    o = int(rng.integers(0, len(nhieu) - len(s)))
    nd = nhieu[o:o + len(s)]
    muc = float(rng.uniform(*snr))
    y, g = tron(s, nd, muc)
    do = snr_do_lai(s, g * nd)
    k = 1.0
    if np.max(np.abs(y)) > DINH_MAX:
        k = DINH_MAX / np.max(np.abs(y))
        y = y * k
    return y, {"ir": ten_ir, "snr_yeu_cau": round(muc, 2), "snr_do": round(do, 2), "dinh_dbfs": round(db(np.max(np.abs(y))), 2)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vao", required=True)
    p.add_argument("--ir", default="ir")
    p.add_argument("--nhieu", required=True)
    p.add_argument("--ra", required=True)
    p.add_argument("--ban", type=int, default=1)
    p.add_argument("--snr", nargs=2, type=float, default=[0, 20])
    p.add_argument("--ti_le_cua", type=float, default=0.3)
    p.add_argument("--khong_ir", action="store_true")
    p.add_argument("--giu_goc", action="store_true", help="chép thêm bản gốc sang thư mục ra")
    a = p.parse_args()
    rng = np.random.default_rng(SEED)
    irs = sorted(glob.glob(os.path.join(a.ir, "*.wav"))) if not a.khong_ir else []
    ir_cua = [(os.path.basename(f), doc_16k(f)) for f in irs if "_dong" in os.path.basename(f)]
    ir_khac = [(os.path.basename(f), doc_16k(f)) for f in irs if "_dong" not in os.path.basename(f)]
    if not a.khong_ir and not (ir_cua or ir_khac):
        raise SystemExit("Không thấy đáp ứng xung trong " + a.ir)
    nhieu = doc_16k(a.nhieu)
    tep = sorted(glob.glob(os.path.join(a.vao, "**", "*.wav"), recursive=True))
    os.makedirs(a.ra, exist_ok=True)
    loi = 0
    with open(os.path.join(a.ra, "bao_cao.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["tep_ra", "tep_goc", "ir", "snr_yeu_cau", "snr_do", "dinh_dbfs"])
        for f in tep:
            s = doc_16k(f)
            goc = os.path.splitext(os.path.basename(f))[0]
            if a.giu_goc:
                ghi_wav(os.path.join(a.ra, goc + ".wav"), FS, np.clip(s, -1, 1))
            for b in range(a.ban):
                y, info = tang_cuong_mot(s, ir_cua, ir_khac, nhieu, rng, tuple(a.snr), a.ti_le_cua, not a.khong_ir)
                ra = f"{goc}__tc{b + 1}.wav"
                ghi_wav(os.path.join(a.ra, ra), FS, y)
                loi += abs(info["snr_do"] - info["snr_yeu_cau"]) > 0.5
                w.writerow([ra, os.path.basename(f), info["ir"], info["snr_yeu_cau"], info["snr_do"], info["dinh_dbfs"]])
    print(f"Đã tạo {len(tep) * a.ban} tệp trong {a.ra}; {loi} tệp lệch SNR quá ±0,5 dB.")


if __name__ == "__main__":
    main()
