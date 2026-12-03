"""In bảng thứ tự vị trí cho buổi ghi ho (Mục VI.3) hoặc kiểm định K1 (Mục X.1).

    python thu_tu_vi_tri.py TNV01 ... TNV12            # buổi 26/11: P1, P3, P5, PĐ × 5 lần
    python thu_tu_vi_tri.py --k1 TNV03 TNV07 ...       # buổi K1 02/12: P1, P3, PĐ × 10 lần

Hạt giống: 2026 + số thứ tự TNV (buổi ghi), 2027 + số thứ tự TNV (K1).
"""
import argparse
import csv

import numpy as np

from chung import so_tnv

VT_GHI = ["P1 (1 m)", "P3 (3 m)", "P5 (5 m)", "PĐ (trong phòng, cửa đóng)"]
VT_K1 = ["P1 (1 m)", "P3 (3 m)", "PĐ (trong phòng, cửa đóng)"]


def thu_tu(ma, k1=False):
    vt = VT_K1 if k1 else VT_GHI
    rng = np.random.default_rng((2027 if k1 else 2026) + so_tnv(ma))
    return [vt[i] for i in rng.permutation(len(vt))]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ma", nargs="+")
    p.add_argument("--k1", action="store_true")
    p.add_argument("--ra", default=None)
    a = p.parse_args()
    lan = 10 if a.k1 else 5
    ra = a.ra or ("thu_tu_K1.csv" if a.k1 else "thu_tu_ghi_ho.csv")
    with open(ra, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ma", "thu_tu", "vi_tri", "so_lan"])
        for m in sorted(a.ma, key=so_tnv):
            tt = thu_tu(m, a.k1)
            for i, v in enumerate(tt, 1):
                w.writerow([m, i, v, lan])
            print(f"{m}: " + " → ".join(f"{v.split(' ')[0]}×{lan}" for v in tt))
    print(f"Đã ghi {ra}.")


if __name__ == "__main__":
    main()
