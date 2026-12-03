"""Tạo tệp phát xung quét tần số hàm mũ cho đo đáp ứng xung (protocol 2.0, Mục VI.1).

    python xung_quet.py --ra xung_quet_48k.wav

Tệp phát (48 kHz): 1 s im lặng, rồi 4 lần [xung quét 5 s + 3 s im lặng]. Phát bằng laptop qua loa,
âm lượng cố định cả buổi. TC-02 ghi ở 16 kHz; giai_chap.py tự dựng lại xung quét ở 16 kHz.
"""
import argparse

import numpy as np
from scipy.signal import resample_poly

from chung import ghi_wav

F1, F2, T, LAN, NGHI, DAU = 100.0, 8000.0, 5.0, 4, 3.0, 1.0


def xung(fs, f1=F1, f2=F2, t=T, mo=0.01):
    """Xung quét hàm mũ (Farina 2000), mờ vào/ra 10 ms, biên độ đỉnh 0,5 (−6 dBFS)."""
    n = int(round(fs * t))
    tt = np.arange(n) / fs
    L = t / np.log(f2 / f1)
    x = np.sin(2 * np.pi * f1 * L * (np.exp(tt / L) - 1.0))
    m = int(fs * mo)
    w = np.ones(n)
    w[:m] = 0.5 - 0.5 * np.cos(np.pi * np.arange(m) / m)
    w[-m:] = w[:m][::-1]
    return 0.5 * x * w


def xung_16k():
    """Xung quét ở 16 kHz, dựng từ bản 48 kHz qua bộ lọc giảm mẫu (cắt ở 8 kHz) để khớp với bản ghi."""
    return resample_poly(xung(48000), 1, 3)


def loc_nguoc(x, fs, f1=F1, f2=F2, t=T):
    """Bộ lọc ngược Farina: đảo thời gian, nhân bao biên độ giảm 6 dB/quãng tám; chuẩn hoá để x*loc có đỉnh 1."""
    n = len(x)
    tt = np.arange(n) / fs
    L = t / np.log(f2 / f1)
    inv = x[::-1] * np.exp(-tt / L)
    from scipy.signal import fftconvolve
    p = np.max(np.abs(fftconvolve(x, inv)))
    return inv / p


def tep_phat(fs=48000):
    x = xung(fs)
    im = np.zeros(int(fs * NGHI))
    return np.concatenate([np.zeros(int(fs * DAU))] + [np.concatenate([x, im]) for _ in range(LAN)])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ra", default="xung_quet_48k.wav")
    a = p.parse_args()
    y = tep_phat()
    ghi_wav(a.ra, 48000, y)
    print(f"Đã ghi {a.ra}: {len(y)/48000:.1f} s, {LAN} lần xung quét {F1:.0f} Hz–{F2/1000:.0f} kHz × {T:.0f} s.")


if __name__ == "__main__":
    main()
