"""Kiểm tra từng giây của một tệp WAV TC-02: giây nào là âm thanh thật, giây nào là dữ liệu rác của thẻ hỏng.

    python3 kiem_wav.py tep.wav [--bat_dau 06:22:10] [--tu 08:30 --den 10:30]

Giây "rác": giá trị gần như ngẫu nhiên (tương quan giữa hai mẫu liền nhau < 0,1 và mức > −8 dBFS),
âm thanh thật luôn có tương quan cao. In bảng theo phút và tỉ lệ giây tốt trong khung --tu/--den.
"""
import sys
import wave

import numpy as np


def hms(s):
    p = [int(v) for v in s.split(":")]
    return p[0] * 3600 + p[1] * 60 + (p[2] if len(p) > 2 else 0)


def main():
    a = sys.argv
    w = wave.open(a[1])
    fs = w.getframerate()
    n = w.getnframes()
    bd = hms(a[a.index("--bat_dau") + 1]) if "--bat_dau" in a else None
    tot = []
    for i in range(n // fs):
        x = np.frombuffer(w.readframes(fs), dtype=np.int16).astype(float)
        if len(x) < fs:
            break
        x -= x.mean()
        r = 20 * np.log10(np.sqrt(np.mean(x ** 2)) / 32768 + 1e-12)
        c = np.corrcoef(x[:-1], x[1:])[0, 1] if x.std() > 0 else 1.0
        tot.append(not (c < 0.1 and r > -8))
    tot = np.array(tot)
    print(f"Tệp dài {n / fs / 3600:.2f} giờ ({n // fs} giây); giây tốt {tot.mean() * 100:.1f} %")
    print("Phút: % giây tốt (mỗi dòng 10 phút)")
    for m0 in range(0, len(tot) // 60 + 1, 10):
        dong = []
        for m in range(m0, min(m0 + 10, len(tot) // 60 + 1)):
            seg = tot[m * 60:(m + 1) * 60]
            if len(seg):
                dong.append(f"{int(seg.mean() * 100):3d}")
        nhan = f"{m0:4d}'"
        if bd is not None:
            t = bd + m0 * 60
            nhan = f"{t // 3600:02d}:{t % 3600 // 60:02d}"
        print(nhan, " ".join(dong))
    if bd is not None and "--tu" in a:
        t0, t1 = hms(a[a.index("--tu") + 1]) - bd, hms(a[a.index("--den") + 1]) - bd
        seg = tot[max(t0, 0):max(t1, 0)]
        thieu = max(0, t1 - len(tot)) + max(0, -t0)
        print(f"\nKhung {a[a.index('--tu') + 1]}–{a[a.index('--den') + 1]}: {len(seg)} giây có trong tệp, "
              f"thiếu {thieu} giây; giây tốt {seg.mean() * 100 if len(seg) else 0:.1f} % ({int(seg.sum())} giây)")


if __name__ == "__main__":
    main()
