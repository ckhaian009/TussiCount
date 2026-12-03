"""Mức theo dải 1/3 quãng tám và chênh lệch giữa hai bản ghi nhiễu hồng (protocol 2.0, Mục VI.1đ, XII).

    python pho_13.py --a cua_mo.wav --b cua_dong.wav                # suy hao qua cửa = A − B
    python pho_13.py --a gan_A_lan1.wav --b khong_gan_lan1.wav      # độ lợi chèn TussiBridge = A − B
    python pho_13.py --ir ir_B.wav --ir2 ir_A.wav --hep 2140 2520 2860   # mức tại tần số chặn, ±50 Hz

Dải 125 Hz–6,3 kHz (giới hạn trên do lấy mẫu 16 kHz). Lấy 30 s ở giữa mỗi bản ghi nếu dài hơn.
"""
import argparse

import numpy as np
from scipy.signal import butter, sosfilt

from chung import db, doc_wav

DAI = [125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300]


def muc_dai(x, fs, dai=DAI):
    out = []
    for f in dai:
        lo, hi = f / 2 ** (1 / 6), f * 2 ** (1 / 6)
        sos = butter(4, [lo, min(hi, fs / 2 * 0.99)], btype="band", fs=fs, output="sos")
        y = sosfilt(sos, x)[int(0.2 * fs):]          # bỏ 0,2 s quá độ của bộ lọc
        out.append(db(np.sqrt(np.mean(y ** 2))))
    return np.array(out)


def giua(x, fs, giay=30.0):
    n = int(giay * fs)
    if len(x) <= n:
        return x
    s = (len(x) - n) // 2
    return x[s:s + n]


def muc_hep(ir, fs, f, bw=50.0):
    """Năng lượng phổ của đáp ứng xung trong băng f ± bw (dB tương đối)."""
    X = np.abs(np.fft.rfft(ir, n=1 << int(np.ceil(np.log2(len(ir) * 4))))) ** 2
    fr = np.fft.rfftfreq(1 << int(np.ceil(np.log2(len(ir) * 4))), 1 / fs)
    m = (fr >= f - bw) & (fr <= f + bw)
    return 10 * np.log10(np.mean(X[m]) + 1e-30)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--a")
    p.add_argument("--b")
    p.add_argument("--ir")
    p.add_argument("--ir2")
    p.add_argument("--hep", nargs="*", type=float, default=[2140, 2520, 2860])
    a = p.parse_args()
    if a.a and a.b:
        fa, xa = doc_wav(a.a)
        fb, xb = doc_wav(a.b)
        La, Lb = muc_dai(giua(xa, fa), fa), muc_dai(giua(xb, fb), fb)
        print(f"{'dải (Hz)':>9} {'A (dB)':>8} {'B (dB)':>8} {'A−B':>7}")
        for f, x, y in zip(DAI, La, Lb):
            print(f"{f:>9} {x:8.1f} {y:8.1f} {x - y:7.1f}")
        m = [i for i, f in enumerate(DAI) if 250 <= f <= 1000]
        print(f"Trung bình 7 dải 250–1.000 Hz: {np.mean(La[m] - Lb[m]):.2f} dB")
    if a.ir and a.ir2:
        f1, h1 = doc_wav(a.ir)
        f2, h2 = doc_wav(a.ir2)
        for f in a.hep:
            d = muc_hep(h1, f1, f) - muc_hep(h2, f2, f)
            print(f"{f:7.0f} Hz: IR1 − IR2 = {d:6.1f} dB {'(chặn ≥ 5 dB: ĐẠT)' if d <= -5 else ''}")


if __name__ == "__main__":
    main()
