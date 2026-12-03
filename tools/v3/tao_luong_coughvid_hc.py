"""Luồng kiểm tra thành phần (ii) của S_hc (Mục VII.2a): phần kiểm tra COUGHVID × 6 đáp ứng xung hành lang 1–3 m
× tiếng ồn phần hiệu chỉnh, SNR đều 0–20 dB. Hạt giống 2026.

    python tao_luong_coughvid_hc.py --vao <ei_upload/testing/cough> --ir <ir_thuc> --nhieu nhieu_hieu_chinh.wav --ra luong_cvd_hc.wav

Mỗi ô 8 s nền (ô nào có đỉnh > −1 dBFS thì hạ riêng ô đó, ghi ở cột giam_o_db); đoạn ho 1 s đặt tại giây thứ 3 của ô. Ghi kèm <ra>.csv: tệp, đáp ứng xung, SNR, bắt đầu, kết thúc (s).
"""
import argparse, csv, glob, os
import numpy as np
from chung import FS, SEED, ghi_wav, rms
from tang_cuong import chap, doc_16k, phan_co_tin_hieu

def main():
    p = argparse.ArgumentParser(); p.add_argument("--vao"); p.add_argument("--ir"); p.add_argument("--nhieu"); p.add_argument("--ra")
    a = p.parse_args(); rng = np.random.default_rng(SEED)
    irs = [(os.path.basename(f), doc_16k(f)) for f in sorted(glob.glob(os.path.join(a.ir, "H-*.wav"))) if os.path.basename(f)[3] in "123"]
    assert len(irs) == 6, irs
    tep = sorted(f for f in glob.glob(os.path.join(a.vao, "*.wav")) if os.path.basename(f).startswith("cough.cvd_"))
    nhieu = doc_16k(a.nhieu); O = 8 * FS
    y = np.lib.format.open_memmap(os.path.expanduser('~/luong_tam.npy'), mode='w+', dtype=np.float32, shape=(len(tep) * O,)); bang = []
    for i, f in enumerate(tep):
        o = int(rng.integers(0, len(nhieu) - O)); nd = nhieu[o:o + O].astype(float)
        ten_ir, ir = irs[int(rng.integers(len(irs)))]
        s = chap(doc_16k(f), ir); snr = float(rng.uniform(0, 20))
        g = rms(nd) * 10 ** (snr / 20) / max(rms(phan_co_tin_hieu(s)), 1e-12)
        c = nd.copy(); c[3 * FS:3 * FS + len(s)] += g * s
        mc = np.abs(c).max(); kc = min(1.0, 10 ** (-1 / 20) / mc); y[i * O:(i + 1) * O] = c * kc
        bang.append([os.path.basename(f), ten_ir, round(snr, 2), round(20*np.log10(kc), 2), i * 8 + 3.0, i * 8 + 3.0 + len(s) / FS])
    m = max(float(np.abs(y[k:k + 10**7]).max()) for k in range(0, len(y), 10**7))
    k = min(1.0, 10 ** (-1 / 20) / m)
    import wave
    with wave.open(a.ra, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS)
        for j in range(0, len(y), 10**7): w.writeframes(np.round(y[j:j + 10**7] * k * 32767).astype("<i2").tobytes())
    print("he so chuan hoa", k)
    with open(os.path.splitext(a.ra)[0] + ".csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo); w.writerow(["tep", "ir", "snr_db", "giam_o_db", "bat_dau_s", "ket_thuc_s"]); w.writerows(bang)
    print(f"{len(tep)} tiếng ho, {len(y) / FS / 3600:.2f} giờ")

if __name__ == "__main__":
    main()
