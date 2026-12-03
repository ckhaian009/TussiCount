"""Thứ tự đo TussiBridge (Protocol 2.0, Mục XII.b): 3 trạng thái × 3 lần, xáo trộn bằng hạt giống 2026.

    python3 thu_tu_bridge.py            # trường hợp 1: trạng thái 0, A, B
    python3 thu_tu_bridge.py --rut_gon  # trường hợp 3: chỉ 0 và A

Danh sách gốc xếp theo trạng thái (0,0,0,A,A,A,B,B,B) rồi hoán vị bằng numpy default_rng(2026).
"""
import sys

import numpy as np

tt = ["0", "A"] if "--rut_gon" in sys.argv else ["0", "A", "B"]
goc = [t for t in tt for _ in range(3)]
p = np.random.default_rng(2026).permutation(len(goc))
for k, i in enumerate(p, 1):
    print(f"Lần {k}: trạng thái {goc[i]}")
