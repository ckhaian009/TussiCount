"""Cắt tiếng ồn nền 26/11 lấy đúng khung giờ thật 08:30–10:30 và đánh dấu các đoạn thẻ ghi hỏng.

    python3 cat_nen.py GHI_0001.WAV GHI_NHAT_KY.csv THU_MUC_RA [--dung 11:27:00] [--bat_dau HH:MM:SS]

Mốc giờ (Mục V.2a, sai số không đạt dưới 2 giây vì không có ảnh đồng hồ):
  - Lúc dừng (--dung) là giờ đồng hồ khi tệp GHI_0001 đóng lại.
  - Thời lượng thật trên đồng hồ = ms_ket_thuc − ms_bat_dau trong nhật ký.
  - Firmware 1.2 tràn bộ đệm 7154 lần, mỗi lần mất 512 mẫu, nên tệp ngắn hơn thời gian thật.
    Giờ thật của từng mẫu được nội suy tuyến tính giữa lúc bắt đầu và lúc dừng.
  - --bat_dau dùng khi không có nhật ký (bỏ qua phần bù tràn bộ đệm).

Đoạn hỏng: thẻ trả về dữ liệu ngẫu nhiên theo từng cluster 8192 byte (0,256 s).
Sector 512 byte nào có mức trên −8 dBFS và tương quan hai mẫu liền nhau dưới 0,2 là rác;
cả cluster chứa sector đó bị loại. Tệp cắt giữ nguyên từng byte gốc; loai_tru.csv là danh sách loại.
"""
import csv
import glob
import hashlib
import json
import os
import struct
import sys

import numpy as np

FS = 16000
DAU = 44
CLUSTER = 8192
SECTOR = 512


def hms(s):
    p = [int(v) for v in s.split(":")]
    return p[0] * 3600 + p[1] * 60 + (p[2] if len(p) > 2 else 0)


def gio(t):
    t = int(round(t))
    return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def dau_wav(n):
    return (b"RIFF" + struct.pack("<I", 36 + 2 * n) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 1, 1, FS, FS * 2, 2, 16) + b"data" + struct.pack("<I", 2 * n))


def main():
    a = [x for x in sys.argv[1:]]
    tuy = {}
    for k in ("--dung", "--bat_dau"):
        if k in a:
            i = a.index(k)
            tuy[k] = a[i + 1]
            del a[i:i + 2]
    wav, nk, ra = [os.path.expanduser(x) for x in a[:3]]
    os.makedirs(ra, exist_ok=True)

    byte_dl = os.path.getsize(wav) - DAU
    n = byte_dl // 2
    x = np.memmap(wav, dtype="<i2", mode="r", offset=DAU, shape=(n,))
    d_tep = n / FS

    # ---- mốc giờ
    dong = None
    if os.path.exists(nk):
        with open(nk, newline="", encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                t = str(r.get("tep", "")).strip().upper()
                if t in ("1", "0001") or t.startswith("GHI_0001"):
                    dong = r
    if dong is not None and "--bat_dau" not in tuy:
        d_that = (int(dong["ms_ket_thuc"]) - int(dong["ms_bat_dau"])) / 1000
        ket = hms(tuy.get("--dung", "11:27:00"))
        bat = ket - d_that
        he_so = d_tep / d_that  # giây tệp trên mỗi giây thật
        cach = (f"lúc dừng {gio(ket)} (ước lượng ±2 phút), thời lượng thật {d_that:.1f} s theo nhật ký, "
                f"tệp {d_tep:.1f} s, thiếu {d_that - d_tep:.1f} s do tràn bộ đệm {dong.get('tran_bo_dem')} lần")
        if abs(int(dong.get("so_mau", n)) - n) > FS:
            print(f"CẢNH BÁO: nhật ký ghi {dong['so_mau']} mẫu, tệp có {n} mẫu.")
    else:
        bat = hms(tuy.get("--bat_dau", "06:22:00"))
        he_so = 1.0
        d_that = d_tep
        cach = f"bắt đầu {gio(bat)} theo tham số --bat_dau, không bù tràn bộ đệm"
    print("Mốc giờ:", cach)
    print(f"Tệp bắt đầu khoảng {gio(bat)}, kết thúc khoảng {gio(bat + d_that)}")

    def mau(t):  # giờ thật -> chỉ số mẫu
        return int(round((t - bat) * he_so * FS))

    i0, i_chia, i1 = mau(hms("08:30:00")), mau(hms("09:50:00")), mau(hms("10:30:00"))
    if i0 < 0 or i1 > n:
        sys.exit(f"LỖI: khung 08:30–10:30 nằm ngoài tệp (mẫu {i0}–{i1}, tệp có {n}). Nhắn Claude.")

    # ---- dò rác theo sector, loại theo cluster (căn theo vị trí byte trong tệp, kể cả 44 byte đầu)
    lech = DAU // 2  # sector s bắt đầu ở mẫu 256*s - 22
    so_sec = (byte_dl + DAU) // SECTOR
    rac_sec = np.zeros(so_sec + 1, dtype=bool)
    k = SECTOR // 2
    buoc = 1 << 16
    for s0 in range(1, so_sec, buoc):  # sector 0 chứa phần đầu tệp, xét riêng bên dưới
        s1 = min(s0 + buoc, so_sec)
        a0, a1 = s0 * k - lech, s1 * k - lech
        y = np.asarray(x[a0:a1], dtype=np.float32).reshape(-1, k)
        y = y - y.mean(axis=1, keepdims=True)
        e = (y ** 2).mean(axis=1)
        db = 10 * np.log10(e / 32768 ** 2 + 1e-20)
        r1 = (y[:, 1:] * y[:, :-1]).mean(axis=1) / (e + 1e-9)
        rac_sec[s0:s1] = (db > -8) & (np.abs(r1) < 0.2)
    spc = CLUSTER // SECTOR
    so_cl = len(rac_sec) // spc + 1
    pad = np.zeros(so_cl * spc, dtype=bool)
    pad[:len(rac_sec)] = rac_sec
    rac_cl = pad.reshape(so_cl, spc).any(axis=1)

    # đoạn loại trong khung, tính theo mẫu của tệp cắt
    kc = CLUSTER // 2
    doan = []
    c_dau, c_cuoi = (i0 + lech) // kc, (i1 + lech) // kc
    for c in range(c_dau, c_cuoi + 1):
        if c < len(rac_cl) and rac_cl[c]:
            m0 = max(c * kc - lech, i0) - i0
            m1 = min((c + 1) * kc - lech, i1) - i0
            if m1 <= m0:
                continue
            if doan and doan[-1][1] == m0:
                doan[-1][1] = m1
            else:
                doan.append([m0, m1])

    # ---- ghi tệp cắt (giữ nguyên byte gốc)
    ten = "nen_2026-11-26_0830-1030.wav"
    p_wav = os.path.join(ra, ten)
    with open(p_wav, "wb") as f:
        f.write(dau_wav(i1 - i0))
        for b0 in range(i0, i1, 1 << 22):
            f.write(np.asarray(x[b0:min(b0 + (1 << 22), i1)]).tobytes())
    # kiểm tra lại: đọc tệp cắt so với tệp gốc
    y = np.memmap(p_wav, dtype="<i2", mode="r", offset=DAU)
    if len(y) != i1 - i0 or not np.array_equal(y[::997], np.asarray(x[i0:i1:997])) \
            or not np.array_equal(y[-FS:], np.asarray(x[i1 - FS:i1])):
        sys.exit("LỖI: tệp cắt không khớp tệp gốc. Không xóa gì. Nhắn Claude.")

    p_csv = os.path.join(ra, "loai_tru.csv")
    with open(p_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mau_bat_dau", "mau_ket_thuc", "giay_bat_dau", "giay_ket_thuc", "phan", "ly_do"])
        for m0, m1 in doan:
            w.writerow([m0, m1, f"{m0 / FS:.4f}", f"{m1 / FS:.4f}",
                        "huan_luyen" if m0 < i_chia - i0 else "hieu_chinh", "the_ghi_hong"])

    def tong(lo, hi):
        return sum(max(0, min(m1, hi) - max(m0, lo)) for m0, m1 in doan) / FS

    chia = i_chia - i0
    tt = {
        "tep_goc": os.path.basename(wav), "sha256_tep_goc": sha(wav),
        "tep_cat": ten, "sha256_tep_cat": sha(p_wav), "sha256_loai_tru": sha(p_csv),
        "moc_gio": cach, "tep_bat_dau_uoc_luong": gio(bat), "tep_ket_thuc_uoc_luong": gio(bat + d_that),
        "mau_goc_08_30": i0, "mau_goc_10_30": i1, "mau_cat_09_50": chia,
        "thoi_luong_cat_s": round((i1 - i0) / FS, 3),
        "huan_luyen_08_30_09_50": {"tong_s": round(chia / FS, 1), "loai_s": round(tong(0, chia), 1),
                                    "con_s": round(chia / FS - tong(0, chia), 1)},
        "hieu_chinh_09_50_10_30": {"tong_s": round((i1 - i_chia) / FS, 1),
                                    "loai_s": round(tong(chia, i1 - i0), 1),
                                    "con_s": round((i1 - i_chia) / FS - tong(chia, i1 - i0), 1)},
        "so_doan_loai": len(doan),
        "cach_loai": "cluster 8192 byte (0,256 s) chứa sector 512 byte có mức > −8 dBFS và |tương quan| < 0,2",
    }
    with open(os.path.join(ra, "tom_tat.json"), "w", encoding="utf-8") as f:
        json.dump(tt, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ra, "SHA256.txt"), "w") as f:
        f.write(f"{tt['sha256_tep_cat']}  {ten}\n{tt['sha256_loai_tru']}  loai_tru.csv\n")
    hl, hc = tt["huan_luyen_08_30_09_50"], tt["hieu_chinh_09_50_10_30"]
    print(f"\nĐã cắt {ten}: {tt['thoi_luong_cat_s']:.0f} s, khớp tệp gốc.")
    print(f"Huấn luyện 08:30–09:50: còn {hl['con_s'] / 60:.1f} / {hl['tong_s'] / 60:.1f} phút (loại {hl['loai_s']:.0f} s)")
    print(f"Hiệu chỉnh 09:50–10:30: còn {hc['con_s'] / 60:.1f} / {hc['tong_s'] / 60:.1f} phút (loại {hc['loai_s']:.0f} s)")
    print(f"{len(doan)} đoạn loại ghi trong loai_tru.csv. XONG.")


if __name__ == "__main__":
    main()
