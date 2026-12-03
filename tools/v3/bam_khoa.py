"""Cắt bản ghi buổi ghi ho / hội thoại theo người và khoá dữ liệu nhóm B (protocol 2.0, Mục V.1d).

    python bam_khoa.py --wav TC-02_2026-11-26_19.wav --bat_dau "2026-11-26 19:00:05" \
        --so so_thuc_dia_26_11.csv --nhom chia_nhom.csv --ra du_lieu_v3/ghi_ho_26_11

--so: CSV có cột ma, bat_dau, ket_thuc (HH:MM:SS theo giờ đã đồng bộ), lấy từ sổ thực địa.
--bat_dau: thời điểm mẫu đầu tiên của tệp WAV (theo nhật ký của firmware ghi âm).
Kết quả: mo/<ma>.wav cho nhóm A; khoa/<ma>.wav cho nhóm B; tệp gốc chuyển vào khoa/ vì có tiếng nhóm B.
Ghi SHA-256 của mọi tệp vào khoa/SHA256.txt và mo/SHA256.txt. Không mở thư mục khoa/ trước khi đóng băng.
"""
import argparse
import csv
import datetime as dt
import os
import shutil

from chung import doc_wav, ghi_wav, sha256

LE = 2.0   # giây dư mỗi đầu đoạn


def doc_nhom(f):
    with open(f, encoding="utf-8") as fo:
        return {r["ma"]: r["nhom"] for r in csv.DictReader(fo)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--wav", required=True)
    p.add_argument("--bat_dau", required=True)
    p.add_argument("--so", required=True)
    p.add_argument("--nhom", required=True)
    p.add_argument("--ra", required=True)
    a = p.parse_args()
    t0 = dt.datetime.strptime(a.bat_dau, "%Y-%m-%d %H:%M:%S")
    fs, x = doc_wav(a.wav)
    nhom = doc_nhom(a.nhom)
    mo, khoa = os.path.join(a.ra, "mo"), os.path.join(a.ra, "khoa")
    os.makedirs(mo, exist_ok=True)
    os.makedirs(khoa, exist_ok=True)
    nk = {mo: [], khoa: []}
    with open(a.so, encoding="utf-8") as fo:
        for r in csv.DictReader(fo):
            ma = r["ma"].strip()
            if ma not in nhom:
                raise SystemExit(f"{ma} không có trong {a.nhom}")
            gio = lambda s: dt.datetime.combine(t0.date(), dt.datetime.strptime(s.strip(), "%H:%M:%S").time())
            s = max(0, int(((gio(r["bat_dau"]) - t0).total_seconds() - LE) * fs))
            e = min(len(x), int(((gio(r["ket_thuc"]) - t0).total_seconds() + LE) * fs))
            if e <= s:
                raise SystemExit(f"{ma}: đoạn rỗng, kiểm tra giờ trong sổ thực địa")
            d = khoa if nhom[ma] == "B" else mo
            f = os.path.join(d, f"{ma}.wav")
            ghi_wav(f, fs, x[s:e])
            nk[d].append((os.path.basename(f), sha256(f)))
            print(f"{ma} ({nhom[ma]}): {(e - s) / fs:.0f} s → {'khoa' if d == khoa else 'mo'}/")
    goc = os.path.join(khoa, os.path.basename(a.wav))
    shutil.move(a.wav, goc)
    nk[khoa].append((os.path.basename(goc), sha256(goc)))
    for d, ds in nk.items():
        with open(os.path.join(d, "SHA256.txt"), "a", encoding="utf-8") as fo:
            for ten, h in ds:
                fo.write(f"{h}  {ten}\n")
    print(f"Đã khoá {len(nk[khoa])} tệp. Ghi SHA256.txt vào nhật ký và commit (không commit tệp âm thanh).")


if __name__ == "__main__":
    main()
