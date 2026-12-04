"""Gán nhãn K3 (Protocol 2.0, Mục X.3.c–d). Không nghe âm thanh nào ngoài 4 khối được chọn.

Từ ~/TussiCount_KTX/chung_ket/tools/v3:
    python3 gan_nhan_k3.py chon  ../../du_lieu/2026-12-04/k3
        Chọn 4 trong 6 khối 30 phút bằng random.Random(2026).sample(range(1, 7), 4) (thứ tự chọn giữ nguyên;
        khối chọn đầu tiên do 2 người gán nhãn độc lập). Cắt 4 khối thành nhan/K3_khoi<k>.wav, ghi khoi_k3.csv
        (cột khoi, thu_tu_chon, dau, cuoi theo epoch — đúng định dạng --khoi của cham_k.py) và khoi_xac_minh.csv
        (2 khối còn lại, chỉ dùng cho xác minh mù ngày 06/12; KHÔNG mở nghe).
    python3 gan_nhan_k3.py doi   ../../du_lieu/2026-12-04/k3
        Đọc nhãn Audacity nhan/K3_khoi<k>_<nguoi>.txt (File > Export > Export Labels; mỗi dòng: đầu<TAB>cuối<TAB>nhãn,
        giây tính từ đầu tệp khối). Nhãn: ho (bắt buộc gán đủ); tuỳ chọn noi, cuoi, cua, buoc, hang, khac.
        Tiếng ho cách nhau < 1 s gộp thành một tràng (theo P1). Ghi nhan_k3.csv (cột t = epoch khởi đầu tràng ho,
        t_ket_thuc, khoi, nguoi) — dùng làm --nhan của cham_k.py — và nhan_k3_khac.csv cho các nhãn khác.
        Khối đôi dùng nhãn của người thứ nhất (theo thứ tự tên tệp), sau khi đã đạt F1.
    python3 gan_nhan_k3.py f1    ../../du_lieu/2026-12-04/k3
        F1 giữa 2 người trên khối chọn đầu tiên, dung sai ±0,5 s trên khởi đầu tràng ho. F1 < 0,80: thống nhất lại
        quy ước rồi gán lại khối đó (Mục X.3.c).
Tệp nguồn: K3_1900-2200.wav, mẫu đầu = 19:00:00.000 ngày 04/12/2026 (+07), 16 kHz, 10.800 s (GHI_CHU_cat.md).
"""
import csv, datetime as dt, glob, os, random, sys, wave

T0 = dt.datetime(2026, 12, 4, 19, 0, 0, tzinfo=dt.timezone(dt.timedelta(hours=7))).timestamp()
KHOI_S = 1800
NGUON = "K3_1900-2200.wav"


def chon_khoi():
    return random.Random(2026).sample(range(1, 7), 4)


def chon(thu):
    ds = chon_khoi()
    os.makedirs(os.path.join(thu, "nhan"), exist_ok=True)
    w = wave.open(os.path.join(thu, NGUON), "rb"); fs = w.getframerate()
    assert w.getnframes() == 6 * KHOI_S * fs, "tệp nguồn không đúng 3 giờ"
    with open(os.path.join(thu, "khoi_k3.csv"), "w", newline="", encoding="utf-8") as f:
        c = csv.writer(f); c.writerow(["khoi", "thu_tu_chon", "dau", "cuoi", "gio"])
        for j, k in enumerate(ds, 1):
            a = (k - 1) * KHOI_S
            c.writerow([k, j, f"{T0 + a:.3f}", f"{T0 + a + KHOI_S:.3f}",
                        f"{19 + a // 3600:02d}:{a % 3600 // 60:02d}–{19 + (a + KHOI_S) // 3600:02d}:{(a + KHOI_S) % 3600 // 60:02d}"])
            o = wave.open(os.path.join(thu, "nhan", f"K3_khoi{k}.wav"), "wb")
            o.setnchannels(1); o.setsampwidth(2); o.setframerate(fs)
            w.setpos(a * fs); con = KHOI_S * fs
            while con:
                n = min(con, 60 * fs); o.writeframes(w.readframes(n)); con -= n
            o.close()
    with open(os.path.join(thu, "khoi_xac_minh.csv"), "w", newline="", encoding="utf-8") as f:
        c = csv.writer(f); c.writerow(["khoi", "dau", "cuoi"])
        for k in sorted(set(range(1, 7)) - set(ds)):
            a = (k - 1) * KHOI_S; c.writerow([k, f"{T0 + a:.3f}", f"{T0 + a + KHOI_S:.3f}"])
    print("Khối gán nhãn đầy đủ (thứ tự chọn):", ds, "— khối", ds[0], "do 2 người gán độc lập")
    print("Khối xác minh mù (không nghe):", sorted(set(range(1, 7)) - set(ds)))


def doc_nhan(p):
    ho, khac = [], []
    for d in open(p, encoding="utf-8-sig"):
        x = d.rstrip("\n").split("\t")
        if len(x) < 3 or x[0].startswith("\\"):
            continue
        a, b, n = float(x[0].replace(",", ".")), float(x[1].replace(",", ".")), x[2].strip().lower()
        (ho if n == "ho" else khac).append((a, max(a, b), n))
    ho.sort(); tr = []
    for a, b, _ in ho:
        if tr and a - tr[-1][1] < 1.0:
            tr[-1][1] = max(tr[-1][1], b)
        else:
            tr.append([a, b])
    return tr, khac


def tep_nhan(thu, k):
    return sorted(glob.glob(os.path.join(thu, "nhan", f"K3_khoi{k}_*.txt")))


def doi(thu):
    ds = chon_khoi(); rows, khac = [], []
    for k in ds:
        ts = tep_nhan(thu, k)
        if not ts:
            sys.exit(f"Thiếu nhãn khối {k}: nhan/K3_khoi{k}_<nguoi>.txt")
        nguoi = os.path.basename(ts[0])[len(f"K3_khoi{k}_"):-4]
        tr, kh = doc_nhan(ts[0]); goc = T0 + (k - 1) * KHOI_S
        rows += [[f"{goc + a:.3f}", f"{goc + b:.3f}", k, nguoi] for a, b in tr]
        khac += [[f"{goc + a:.3f}", f"{goc + b:.3f}", n, k, nguoi] for a, b, n in kh]
        print(f"khối {k}: {len(tr)} tràng ho ({nguoi})")
    with open(os.path.join(thu, "nhan_k3.csv"), "w", newline="", encoding="utf-8") as f:
        c = csv.writer(f); c.writerow(["t", "t_ket_thuc", "khoi", "nguoi"]); c.writerows(rows)
    with open(os.path.join(thu, "nhan_k3_khac.csv"), "w", newline="", encoding="utf-8") as f:
        c = csv.writer(f); c.writerow(["t", "t_ket_thuc", "loai", "khoi", "nguoi"]); c.writerows(khac)
    print(f"Ghi nhan_k3.csv: {len(rows)} tràng ho trên 4 khối (2 giờ).")


def f1(thu):
    k = chon_khoi()[0]; ts = tep_nhan(thu, k)
    if len(ts) < 2:
        sys.exit(f"Khối {k} cần 2 tệp nhãn độc lập: nhan/K3_khoi{k}_<nguoi1>.txt và _<nguoi2>.txt")
    a = [x[0] for x in doc_nhan(ts[0])[0]]; b = [x[0] for x in doc_nhan(ts[1])[0]]
    cap = sorted((abs(x - y), i, j) for i, x in enumerate(a) for j, y in enumerate(b) if abs(x - y) <= 0.5)
    da, db = set(), set()
    for _, i, j in cap:
        if i not in da and j not in db:
            da.add(i); db.add(j)
    tp = len(da); f = 2 * tp / (len(a) + len(b)) if (a or b) else 1.0
    print(f"Khối {k}: {os.path.basename(ts[0])} {len(a)} tràng, {os.path.basename(ts[1])} {len(b)} tràng, khớp {tp} → F1 = {f:.3f}",
          "ĐẠT (≥ 0,80)" if f >= 0.80 else "CHƯA ĐẠT: thống nhất quy ước rồi gán lại khối này")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("chon", "doi", "f1"):
        sys.exit(__doc__)
    {"chon": chon, "doi": doi, "f1": f1}[sys.argv[1]](sys.argv[2])
