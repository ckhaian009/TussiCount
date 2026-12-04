"""Đổi nhật ký flash của TC-02 (CSV do lay_nhat_ky.py tạo) thành tệp .jsonl theo giao thức Gateway, để phát lại
trong TussiWeb (trang Nguồn dữ liệu › Phát lại tệp nhật ký). Mỗi phút → một gói "min", mỗi sự kiện → một gói "ev".

    python3 nk_sang_jsonl.py THU_MUC_NK RA.jsonl [--tu "2026-12-02 18:21"] [--den "2026-12-03 18:20"] [--fw f01b7056]

laeq/la90 (dB(A)) = HC_A × dBFS + HC_B theo tham_so.h của firmware vận hành 1.3 (khi cột *_dba trống).
Chỉ dùng cho nhật ký không phải dữ liệu kiểm định (ví dụ chạy thử 24 giờ); không chạy trên nhật ký K1–K3 trước khi chấm.
"""
import argparse, csv, datetime as dt, glob, json, os

HC_A, HC_B = 1.050, 95.12
VN = dt.timezone(dt.timedelta(hours=7))

def main():
    p = argparse.ArgumentParser(); p.add_argument("thu_muc"); p.add_argument("ra")
    p.add_argument("--tu"); p.add_argument("--den"); p.add_argument("--fw", default="f01b7056"); p.add_argument("--src", default="TC-02")
    a = p.parse_args()
    f = "%Y-%m-%d %H:%M"
    tu = dt.datetime.strptime(a.tu, f).replace(tzinfo=VN) if a.tu else None
    den = dt.datetime.strptime(a.den, f).replace(tzinfo=VN) if a.den else None
    goi = []
    for ten in sorted(glob.glob(os.path.join(a.thu_muc, "*_moi_phut.csv"))):
        for r in csv.DictReader(open(ten, encoding="utf-8")):
            t = dt.datetime.strptime(r["phut_bat_dau_gio_vn"], f).replace(tzinfo=VN)
            if (tu and t < tu) or (den and t > den): continue
            def dba(c):
                if r.get(c + "_dba"): return round(float(r[c + "_dba"]), 1)
                return round(HC_A * float(r[c + "_dbfs"]) + HC_B, 1) if r.get(c + "_dbfs") else None
            goi.append((t.timestamp(), {"type": "min", "src": a.src, "t": int(t.timestamp()), "ev": int(r["so_su_kien_trong_phut"] or 0),
                        "laeq": dba("laeq"), "la90": dba("la90"), "up": int(float(r["thoi_gian_chay_s"])), "fw": a.fw}))
    for ten in sorted(glob.glob(os.path.join(a.thu_muc, "*_su_kien.csv"))):
        for r in csv.DictReader(open(ten, encoding="utf-8")):
            t = float(r["t_su_kien_epoch"])
            if (tu and t < tu.timestamp()) or (den and t > den.timestamp() + 60): continue
            goi.append((t, {"type": "ev", "src": a.src, "t": round(t, 1), "score": float(r["diem_tin_cay"]), "dur": float(r["do_dai_s"])}))
    goi.sort(key=lambda x: x[0]); seq = 0
    with open(a.ra, "w", encoding="utf-8") as o:
        for _, g in goi:
            if g["type"] == "min": seq += 1; g["seq"] = seq
            o.write(json.dumps(g, ensure_ascii=False) + "\n")
    print(f"{a.ra}: {seq} gói min, {len(goi) - seq} gói ev")

if __name__ == "__main__":
    main()
