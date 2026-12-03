"""Chép bản ghi GHI_xxxx.wav của TC-02 sang tên theo vị trí, giữ nguyên bản gốc và ghi mã băm (Mục VI.1).

    python doi_ten_ghi.py /Volumes/THE_TC02 so_do_tep.csv --goc du_lieu/2026-11-25/goc --ra du_lieu/2026-11-25/ghi

so_do_tep.csv có hai cột: tep,ten — ví dụ “GHI_0003.wav,H-T1”. Tệp nào không có trong bảng thì chỉ chép vào goc/.
Mọi tệp gốc được chép nguyên vẹn vào goc/ kèm SHA256.txt; tệp đổi tên nằm trong ghi/ để chạy giai_chap.py.
"""
import argparse
import csv
import glob
import os
import shutil

from chung import sha256


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("the")
    p.add_argument("bang")
    p.add_argument("--goc", required=True)
    p.add_argument("--ra", required=True)
    a = p.parse_args()
    os.makedirs(a.goc, exist_ok=True)
    os.makedirs(a.ra, exist_ok=True)
    with open(a.bang, encoding="utf-8-sig") as f:
        bang = {r["tep"].strip(): r["ten"].strip() for r in csv.DictReader(f) if r.get("ten", "").strip()}
    tep = sorted(glob.glob(os.path.join(a.the, "GHI_*.wav"))) + glob.glob(os.path.join(a.the, "GHI_NHAT_KY.csv"))
    with open(os.path.join(a.goc, "SHA256.txt"), "a", encoding="utf-8") as h:
        for t in tep:
            d = os.path.join(a.goc, os.path.basename(t))
            shutil.copy2(t, d)
            h.write(f"{sha256(d)}  {os.path.basename(t)}\n")
            ten = bang.get(os.path.basename(t))
            if ten:
                shutil.copy2(d, os.path.join(a.ra, ten + ".wav"))
                print(f"{os.path.basename(t)} → {ten}.wav")
    thieu = [k for k in bang if not os.path.exists(os.path.join(a.goc, k))]
    if thieu:
        print("Không thấy trên thẻ:", ", ".join(thieu))


if __name__ == "__main__":
    main()
