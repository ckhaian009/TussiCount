"""Hàm dùng chung cho bộ công cụ TussiCount 2.0 (protocol 2.0, số 02/ĐC-LVS).

Chỉ phụ thuộc numpy và scipy. Âm thanh đọc/ghi bằng WAV PCM 16 bit hoặc float32, một kênh.
"""
import hashlib
import math
import os

import numpy as np
from scipy.io import wavfile

SEED = 2026
FS = 16000


def doc_wav(duong_dan):
    """Đọc WAV, trả (tần số lấy mẫu, mảng float64 trong khoảng [-1, 1], một kênh)."""
    fs, x = wavfile.read(duong_dan)
    if x.dtype == np.int16:
        x = x.astype(np.float64) / 32768.0
    elif x.dtype == np.int32:
        x = x.astype(np.float64) / 2147483648.0
    elif x.dtype == np.uint8:
        x = (x.astype(np.float64) - 128.0) / 128.0
    else:
        x = x.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return fs, x


def ghi_wav(duong_dan, fs, x, bit16=True):
    """Ghi WAV một kênh. Không tự chuẩn hoá: báo lỗi nếu có mẫu vượt 0 dBFS."""
    x = np.asarray(x, dtype=np.float64)
    if np.max(np.abs(x)) > 1.0 + 1e-9:
        raise ValueError(f"{duong_dan}: tín hiệu vượt 0 dBFS (đỉnh {np.max(np.abs(x)):.3f})")
    os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
    if bit16:
        wavfile.write(duong_dan, fs, np.clip(np.round(x * 32767.0), -32768, 32767).astype(np.int16))
    else:
        wavfile.write(duong_dan, fs, x.astype(np.float32))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def db(x, ref=1.0):
    return 20.0 * math.log10(max(x, 1e-20) / ref)


def sha256(duong_dan):
    h = hashlib.sha256()
    with open(duong_dan, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def so_tnv(ma):
    """'TNV07' → 7."""
    return int("".join(ch for ch in ma if ch.isdigit()))
