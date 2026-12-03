"""Chia nhóm tình nguyện viên theo người (protocol 2.0, Mục V.1). Chạy lúc 17:00 ngày 26/11/2026.

    python chia_nhom.py TNV01 TNV02 ... TNV12 [--doi TNV13,TNV14] [--ra chia_nhom.csv]

Mã truyền vào là người tham gia KHÔNG phải thành viên đội. Thành viên đội (nếu tham gia) đưa vào --doi:
họ luôn ở A-huấn luyện và không tham gia phép hoán vị. Hạt giống 2026, sắp xếp mã trước khi hoán vị,
nên cùng danh sách luôn cho cùng kết quả. Kết quả chỉ có mã, commit ngay sau khi chạy.
"""
import argparse
import csv
import math

import numpy as np

from chung import SEED


def chia(ma, doi=(), seed=SEED):
    ma = sorted(set(ma))
    n = len(ma)
    hv = [ma[i] for i in np.random.default_rng(seed).permutation(n)]
    if n >= 12:
        a, b = hv[:6], hv[6:12]
        du = hv[12:]                       # quá 12 người: phần dư vào A-huấn luyện
        a_hl, a_sua = a[:4] + du, a[4:6]
    else:
        nb = max(min(4, n), math.ceil(n / 2))
        b, con = hv[:nb], hv[nb:]
        a_sua, a_hl = con[:2], con[2:]
    a_hl = a_hl + sorted(set(doi))
    return {"A-huấn luyện": a_hl, "A-hiệu chỉnh": a_sua, "B": b}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ma", nargs="+")
    p.add_argument("--doi", default="")
    p.add_argument("--ra", default="chia_nhom.csv")
    a = p.parse_args()
    nhom = chia(a.ma, [m for m in a.doi.split(",") if m])
    with open(a.ra, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ma", "nhom"])
        for ten, ds in nhom.items():
            for m in ds:
                w.writerow([m, ten])
    for ten, ds in nhom.items():
        print(f"{ten:14s} ({len(ds)}): {', '.join(ds)}")
    if len(nhom["B"]) < 4:
        print("CẢNH BÁO: nhóm B dưới 4 người → K1 báo cáo ở mức thăm dò (Mục V.1c).")
    print(f"Đã ghi {a.ra}. Commit tệp này ngay.")


if __name__ == "__main__":
    main()
