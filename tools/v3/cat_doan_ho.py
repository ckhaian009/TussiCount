"""Cắt đoạn tiếng ho nhóm A từ nhan_ho.csv (Mục VI.6.b, VI.6.e): đoạn 2 s, bắt đầu 0,3 s trước khởi đầu.

    python cat_doan_ho.py du_lieu/2026-11-30/ho

Đánh dấu mat_goi khi có chuỗi >= 32 mẫu bằng 0 trong [bắt đầu − 0,5; kết thúc + 0,5] s (gói USB bị mất).
Chỉ cắt nhãn tu_dong, không gián đoạn, không mất gói. A-huấn luyện -> cat/huan_luyen/, A-hiệu chỉnh -> cat/hieu_chinh/
(tập hiệu chỉnh không dùng để huấn luyện, Mục VII.2).
"""
import csv, os, sys, wave
import numpy as np
FS = 16000
HUAN_LUYEN = {"TNV07", "TNV02", "TNV10", "TNV09"}
HIEU_CHINH = {"TNV12", "TNV01"}

def main(d):
    rows = list(csv.DictReader(open(os.path.join(d, "nhan_ho.csv"), encoding="utf-8")))
    cache = {}
    for sub in ("huan_luyen", "hieu_chinh"): os.makedirs(os.path.join(d, "cat", sub), exist_ok=True)
    dem = {"huan_luyen": 0, "hieu_chinh": 0, "bo": 0}
    for r in rows:
        r["mat_goi"] = 0; r["doan"] = ""
        if not r["bat_dau_s"]:
            dem["bo"] += 1; continue
        if r["tep"] not in cache:
            with wave.open(os.path.join(d, r["tep"] + ".wav")) as w:
                cache[r["tep"]] = (w.getparams(), np.frombuffer(w.readframes(w.getnframes()), "<i2"))
        p, y = cache[r["tep"]]
        s0, s1 = float(r["bat_dau_s"]), float(r["ket_thuc_s"])
        x = y[max(0, int((s0 - 0.5) * FS)):int((s1 + 0.5) * FS)]
        e = np.flatnonzero(np.diff(np.concatenate([[0], (x == 0).astype(int), [0]])))
        if len(e) and ((e[1::2] - e[::2]) >= 32).any(): r["mat_goi"] = 1
        if r["trang_thai"] != "tu_dong" or r["gian_doan"] == "1" or r["mat_goi"]:
            dem["bo"] += 1; continue
        sub = "huan_luyen" if r["nguoi"] in HUAN_LUYEN else "hieu_chinh"
        a = int((s0 - 0.3) * FS); seg = y[max(0, a):a + 2 * FS]
        ten = f"{r['nguoi']}_{r['vi_tri'].replace('Đ', 'D')}_{r['thu_tu']}.wav"
        with wave.open(os.path.join(d, "cat", sub, ten), "wb") as g:
            g.setparams(p); g.writeframes(seg.tobytes())
        r["doan"] = f"cat/{sub}/{ten}"; dem[sub] += 1
    with open(os.path.join(d, "nhan_ho.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(dem)

if __name__ == "__main__":
    main(sys.argv[1])
