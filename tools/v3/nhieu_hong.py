"""Tạo tệp phát nhiễu hồng cho hiệu chuẩn mức (Mục V.2b) và đo suy hao qua cửa (Mục VI.1đ, XII).

    python nhieu_hong.py --ra nhieu_hong_48k.wav

Tệp phát (48 kHz, 16 bit): 1 s im lặng, 30 s nhiễu hồng (RMS −15 dBFS, mờ vào/ra 50 ms), 1 s im lặng.
Hạt giống 2026, nên mọi lần tạo đều ra đúng một tệp.
"""
import argparse

import numpy as np

from chung import SEED, ghi_wav


def nhieu_hong(fs=48000, t=30.0, rms_dbfs=-15.0, seed=SEED):
    n = int(fs * t)
    rng = np.random.default_rng(seed)
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / fs)
    g = np.zeros_like(f)
    g[1:] = 1 / np.sqrt(f[1:])            # mật độ công suất ∝ 1/f
    g[f < 20] = 0
    x = np.fft.irfft(X * g, n)
    x *= 10 ** (rms_dbfs / 20) / np.sqrt(np.mean(x ** 2))
    m = int(0.05 * fs)
    w = np.ones(n)
    w[:m] = 0.5 - 0.5 * np.cos(np.pi * np.arange(m) / m)
    w[-m:] = w[:m][::-1]
    return x * w


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ra", default="nhieu_hong_48k.wav")
    a = p.parse_args()
    fs = 48000
    y = np.concatenate([np.zeros(fs), nhieu_hong(fs), np.zeros(fs)])
    ghi_wav(a.ra, fs, y)
    print(f"Đã tạo {a.ra}: 32 s, đỉnh {20 * np.log10(np.max(np.abs(y))):.1f} dBFS")


if __name__ == "__main__":
    main()
