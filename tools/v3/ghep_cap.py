"""Ghép cặp và phân cảnh cho buổi ghi hội thoại theo kịch bản (Protocol 2.0, Mục VI.4).

    python3 ghep_cap.py [--nhom ../../du_lieu/2026-11-26/chia_nhom.csv] [--ra ghep_cap.csv]

Mỗi nhóm (A-huấn luyện, A-hiệu chỉnh, B) được sắp mã tăng dần, hoán vị bằng hạt giống 2026 rồi ghép
hai người liền nhau thành một cặp. Sau đó 06 cảnh của Kịch bản 1 được phân ngẫu nhiên cho 06 cặp
(cùng bộ sinh số, hạt giống 2026). Cùng bảng chia nhóm luôn cho cùng kết quả.
"""
import argparse
import csv

import numpy as np

SEED = 2026
THU_TU_NHOM = ["A-huấn luyện", "A-hiệu chỉnh", "B"]
CANH = ["Cảnh 1 – Rủ đi ăn tối", "Cảnh 2 – Làm bài tập chung", "Cảnh 3 – Bóng đá cuối tuần",
        "Cảnh 4 – Phân công dọn phòng", "Cảnh 5 – Kế hoạch cuối tuần", "Cảnh 6 – Ôn thi tiếng Anh"]


def ghep(nhom):
    rng = np.random.default_rng(SEED)
    cap = []
    for ten in THU_TU_NHOM:
        ma = sorted(nhom.get(ten, []))
        hv = [ma[i] for i in rng.permutation(len(ma))]
        for i in range(0, len(hv) - 1, 2):
            cap.append((ten, hv[i], hv[i + 1]))
        if len(hv) % 2:
            print(f"CẢNH BÁO: nhóm {ten} lẻ người, {hv[-1]} chưa có cặp.")
    canh = [CANH[i] for i in rng.permutation(len(CANH))]
    return [(f"C{k + 1}", t, a, b, canh[k % len(canh)]) for k, (t, a, b) in enumerate(cap)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--nhom", default="../../du_lieu/2026-11-26/chia_nhom.csv")
    p.add_argument("--ra", default="ghep_cap.csv")
    a = p.parse_args()
    nhom = {}
    with open(a.nhom, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            nhom.setdefault(r["nhom"], []).append(r["ma"])
    ds = ghep(nhom)
    with open(a.ra, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cap", "nhom", "nguoi_A", "nguoi_B", "canh"])
        w.writerows(ds)
    for c in ds:
        print(f"{c[0]}  {c[1]:13s}  {c[2]} – {c[3]}  ·  {c[4]}")
    print(f"Đã ghi {a.ra}.")


if __name__ == "__main__":
    main()
