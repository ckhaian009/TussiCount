"""So điểm phép thử đồng nhất bit (Protocol 7.6) giữa TC-02 và bộ chạy trên máy tính.

    python3 so_sanh_bit_exact.py /Volumes/<THẺ>/thu_dong_nhat_diem.csv

Tham chiếu: du_lieu/2026-12-01/bit_exact/v3_2b_tdn.csv (mô hình #7 chạy bằng tools/chay_mo_hinh trên 119 cửa sổ
của thu_dong_nhat.wav). Tiêu chí hồ sơ: mọi cửa sổ lệch 0 bậc int8 (điểm giống hệt), suy luận lớn nhất < 500 ms.
Tiêu chí tối thiểu của firmware: ≥ 95 % cửa sổ lệch ≤ 1 bậc (1/256).
"""
import csv, os, sys
THAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../du_lieu/2026-12-01/bit_exact/v3_2b_tdn.csv")
chip = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
may = list(csv.DictReader(open(THAM, encoding="utf-8")))
n = min(len(chip), len(may))
lech = [abs(float(chip[i]["p_cough_v1"]) - float(may[i]["p_cough"])) for i in range(n)]
bac = [round(d * 256) for d in lech]
ms = max(int(r["ms_xu_ly"]) for r in chip)
print(f"Cửa sổ: chip {len(chip)}, máy tính {len(may)}, so {n}")
print(f"Lệch 0 bậc: {bac.count(0)}/{n}; ≤ 1 bậc: {sum(b <= 1 for b in bac)}/{n}; lệch lớn nhất {max(lech):.6f} ({max(bac)} bậc)")
print(f"Suy luận lớn nhất trên chip: {ms} ms")
dat = n == 119 and max(bac) == 0 and ms < 500
print("ĐẠT (0 bậc, < 500 ms)" if dat else "CHƯA ĐẠT tiêu chí 0 bậc / < 500 ms — gửi Claude kết quả này")
for i in range(n):
    if bac[i]:
        print(f"  cửa sổ {i}: chip {chip[i]['p_cough_v1']} · máy tính {may[i]['p_cough']}")
