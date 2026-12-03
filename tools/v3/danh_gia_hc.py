"""Tính S_hc và FP/giờ_hc trên tập hiệu chỉnh (Mục VII.2) và chọn ngưỡng theo Mục VII.4 cho MỘT cấu hình mô hình.

    python danh_gia_hc.py --ten v2 --diem <thư mục điểm> --ra ket_qua_hc_v2.json

Điểm cửa sổ (chay_mo_hinh dai) cần có: <ten>_tnv12.csv, <ten>_tnv01.csv (A-hiệu chỉnh), <ten>_cvd.csv (luồng COUGHVID ×
đáp ứng xung 1–3 m), <ten>_sua.csv (luồng sinh hoạt 60 phút).
(i) độ nhạy trên 20 tiếng ho thật P1, P3 của A-hiệu chỉnh (nhan_ho.csv); (ii) độ nhạy trên luồng COUGHVID.
Một nhãn được phát hiện khi có sự kiện có thời điểm trong [khởi đầu − 1 s; kết thúc + 1 s]; mỗi sự kiện ghép tối đa một nhãn.
FP/giờ_hc = số sự kiện trên luồng 60 phút. Lưới θ 0,05–0,95 bước 0,05; k ∈ {1; 2}; g ∈ {0; 0,5; 1}; loại sự kiện > 2 s hay không.
Chọn: S_hc cao nhất với FP/giờ_hc ≤ 4; bằng nhau ưu tiên không loại sự kiện dài (ít thành phần hơn), rồi ngưỡng cao hơn.
Không cấu hình nào đạt FP ≤ 4: chọn FP thấp nhất trong các tổ hợp có S_hc ≥ 50 %. Báo thêm độ nhạy A-hiệu chỉnh tại P5, PĐ.
"""
import argparse, csv, json, os, sys
sys.path.insert(0, os.path.expanduser("~/mnt/TussiCount/tools/chay_mo_hinh"))
from gop_su_kien import doc_diem, gop

GOC = os.path.expanduser("~/mnt/TussiCount_KTX/chung_ket/du_lieu")

def ghep(ev, nhan):
    dung = set(); trung = 0
    for a, b in nhan:
        for j, e in enumerate(ev):
            if j not in dung and a - 1 <= e["t_su_kien"] <= b + 1:
                dung.add(j); trung += 1; break
    return trung

def loc(ev, bo_dai):
    return [e for e in ev if not (bo_dai and e["t_cuoi"] - e["t_dau"] > 2.0)]

def main():
    p = argparse.ArgumentParser(); p.add_argument("--ten"); p.add_argument("--diem"); p.add_argument("--ra"); a = p.parse_args()
    D = lambda s: doc_diem(os.path.join(a.diem, f"{a.ten}_{s}.csv"))[1]
    nh = list(csv.DictReader(open(os.path.join(GOC, "2026-11-30/ho/nhan_ho.csv"), encoding="utf-8")))
    def nhan(tep, vt): return [(float(r["bat_dau_s"]), float(r["ket_thuc_s"])) for r in nh
                               if r["tep"] == tep and r["vi_tri"] in vt and r["bat_dau_s"] and r["gian_doan"] == "0"]
    A = {"GHI_0010": D("tnv12"), "GHI_0011": D("tnv01")}
    cvd = D("cvd"); sua = D("sua"); gio_sua = len(sua) * 0.5 / 3600
    nh_cvd = [(float(r["bat_dau_s"]), float(r["ket_thuc_s"])) for r in csv.DictReader(open(os.path.join(GOC, "hieu_chinh/luong_cvd_hc.csv"), encoding="utf-8"))]
    hang = []
    for ti in range(1, 20):
        th = round(ti * 0.05, 2)
        for k in (1, 2):
            for g in (0.0, 0.5, 1.0):
                evA = {t: gop(pp, th, k, g) for t, pp in A.items()}; evC = gop(cvd, th, k, g); evS = gop(sua, th, k, g)
                for bo in (False, True):
                    def sA(vt):
                        tong = sum(len(nhan(t, vt)) for t in A); tr = sum(ghep(loc(evA[t], bo), nhan(t, vt)) for t in A); return tr, tong
                    i_tr, i_n = sA(("P1", "P3")); ii_tr = ghep(loc(evC, bo), nh_cvd)
                    si, sii = i_tr / i_n, ii_tr / len(nh_cvd)
                    p5 = sA(("P5",)); pd = sA(("PĐ",))
                    hang.append(dict(nguong=th, k=k, g=g, loai_dai=bo, s_i=round(si, 4), s_ii=round(sii, 4), s_hc=round((si + sii) / 2, 4),
                                     fp_gio=round(len(loc(evS, bo)) / gio_sua, 2), i=f"{i_tr}/{i_n}", ii=f"{ii_tr}/{len(nh_cvd)}",
                                     p5=f"{p5[0]}/{p5[1]}", pd=f"{pd[0]}/{pd[1]}"))
    dat = [h for h in hang if h["fp_gio"] <= 4]
    if dat:
        chon = max(dat, key=lambda h: (h["s_hc"], not h["loai_dai"], h["nguong"])); cach = "S_hc cao nhất với FP/giờ_hc ≤ 4"
    else:
        c = [h for h in hang if h["s_hc"] >= 0.5]
        chon = min(c, key=lambda h: (h["fp_gio"], -h["s_hc"])) if c else None; cach = "không tổ hợp nào FP ≤ 4: FP thấp nhất trong S_hc ≥ 50 % (ghi Mục XVII)"
    json.dump({"ten": a.ten, "cach_chon": cach, "chon": chon, "luoi": hang}, open(a.ra, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(a.ten, cach, json.dumps(chon, ensure_ascii=False))

if __name__ == "__main__":
    main()
