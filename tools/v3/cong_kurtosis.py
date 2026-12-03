"""Cổng Kurtosis (Protocol 2.0 Mục VII.3e, tùy chọn): thử trên tập hiệu chỉnh, quyết định giữ/bỏ theo Mục VII.4.

    python cong_kurtosis.py --ten v3_2b --diem ~/ei/diem --ra ket_qua_kurtosis_v3_2b.json

Định nghĩa cổng: với mỗi cửa sổ 1 s (bước 0,5 s, đúng lưới cửa sổ của mô hình), lọc thông dải 300–4.000 Hz (Butterworth bậc 4)
rồi tính độ nhọn Pearson κ = m4 / m2² của các mẫu trong cửa sổ (nhiễu Gauss: κ ≈ 3; tiếng ho bật mạnh, ngắn: κ lớn).
Cửa sổ chỉ được tính là vượt ngưỡng khi p_cough ≥ θ VÀ κ ≥ κ0; còn lại coi p = 0 trước khi gộp sự kiện.
Lưới: κ0 ∈ {3,5; 4; 5; 6; 8; 10; 12} × toàn bộ lưới θ, k, g, loại > 2 s của danh_gia_hc.py. Chọn như Mục VII.4c,
rồi so với bước đã giữ gần nhất (mô hình không cổng) theo VII.4a.
"""
import argparse, csv, json, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfilt_zi

sys.path.insert(0, os.path.expanduser("~/mnt/TussiCount/tools/chay_mo_hinh"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gop_su_kien import doc_diem, gop
from danh_gia_hc import ghep, loc, GOC

FS, BUOC_M = 16000, 8000
K0 = [None, 3.5, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]


def kurt_cua_so(duong, n_cs, cache):
    if os.path.exists(cache):
        k = np.load(cache)
        if len(k) == n_cs: return k
    fs, x = wavfile.read(duong, mmap=True)
    assert fs == FS
    sos = butter(4, [300, 4000], btype="band", fs=FS, output="sos")
    zi = sosfilt_zi(sos) * 0.0
    nb = len(x) // BUOC_M
    s2 = np.zeros(nb); s4 = np.zeros(nb)
    KH = BUOC_M * 200
    for a in range(0, nb * BUOC_M, KH):
        b = min(a + KH, nb * BUOC_M)
        y, zi = sosfilt(sos, x[a:b].astype(np.float64), zi=zi)
        y = y.reshape(-1, BUOC_M); y2 = y * y
        s2[a // BUOC_M:b // BUOC_M] = y2.sum(1); s4[a // BUOC_M:b // BUOC_M] = (y2 * y2).sum(1)
    m2 = (s2[:-1] + s2[1:]) / (2 * BUOC_M); m4 = (s4[:-1] + s4[1:]) / (2 * BUOC_M)
    k = np.where(m2 > 0, m4 / np.maximum(m2, 1e-30) ** 2, 0.0)
    k = np.concatenate([k, np.zeros(max(0, n_cs - len(k)))])[:n_cs]
    np.save(cache, k)
    return k


def main():
    p = argparse.ArgumentParser(); p.add_argument("--ten"); p.add_argument("--diem"); p.add_argument("--ra"); a = p.parse_args()
    D = lambda s: doc_diem(os.path.join(a.diem, f"{a.ten}_{s}.csv"))[1]
    tep = {"tnv12": f"{GOC}/2026-11-30/ho/GHI_0010.wav", "tnv01": f"{GOC}/2026-11-30/ho/GHI_0011.wav",
           "sua": f"{GOC}/hieu_chinh/luong_sua_60p.wav", "cvd": f"{GOC}/hieu_chinh/luong_cvd_hc.wav"}
    P = {s: np.array(D(s)) for s in tep}
    K = {s: kurt_cua_so(tep[s], len(P[s]), os.path.join(a.diem, f"kurt_{s}.npy")) for s in tep}
    nh = list(csv.DictReader(open(os.path.join(GOC, "2026-11-30/ho/nhan_ho.csv"), encoding="utf-8")))
    def nhan(t, vt): return [(float(r["bat_dau_s"]), float(r["ket_thuc_s"])) for r in nh
                             if r["tep"] == t and r["vi_tri"] in vt and r["bat_dau_s"] and r["gian_doan"] == "0"]
    nh_cvd = [(float(r["bat_dau_s"]), float(r["ket_thuc_s"])) for r in csv.DictReader(open(os.path.join(GOC, "hieu_chinh/luong_cvd_hc.csv"), encoding="utf-8"))]
    gio_sua = len(P["sua"]) * 0.5 / 3600
    ten_tep = {"tnv12": "GHI_0010", "tnv01": "GHI_0011"}
    # mô tả: độ nhọn tại cửa sổ chứa tâm tiếng ho thật so với luồng sinh hoạt
    mo_ta = {"kurt_trung_vi_sua": float(np.median(K["sua"])),
             "kurt_trung_vi_ho_that": float(np.median([K[s][max(0, int(((b0 + b1) / 2 - 0.5) / 0.5))] for s in ("tnv12", "tnv01")
                                                        for b0, b1 in nhan(ten_tep[s], ("P1", "P3", "P5", "PĐ"))]))}
    hang = []
    for k0 in K0:
        G = {s: (P[s] if k0 is None else np.where(K[s] >= k0, P[s], 0.0)).tolist() for s in tep}
        for ti in range(1, 20):
            th = round(ti * 0.05, 2)
            for k in (1, 2):
                for g in (0.0, 0.5, 1.0):
                    ev = {s: gop(G[s], th, k, g) for s in tep}
                    for bo in (False, True):
                        def sA(vt):
                            tong = sum(len(nhan(ten_tep[s], vt)) for s in ten_tep)
                            return sum(ghep(loc(ev[s], bo), nhan(ten_tep[s], vt)) for s in ten_tep), tong
                        i_tr, i_n = sA(("P1", "P3")); ii_tr = ghep(loc(ev["cvd"], bo), nh_cvd)
                        si, sii = i_tr / i_n, ii_tr / len(nh_cvd)
                        hang.append(dict(kurt=k0, nguong=th, k=k, g=g, loai_dai=bo, s_hc=round((si + sii) / 2, 4),
                                         fp_gio=round(len(loc(ev["sua"], bo)) / gio_sua, 2), i=f"{i_tr}/{i_n}",
                                         ii=f"{ii_tr}/{len(nh_cvd)}", p5="%d/%d" % sA(("P5",)), pd="%d/%d" % sA(("PĐ",))))
    def chon(ds):
        d = [h for h in ds if h["fp_gio"] <= 4]
        return max(d, key=lambda h: (h["s_hc"], not h["loai_dai"], h["nguong"])) if d else None
    goc = chon([h for h in hang if h["kurt"] is None])
    cong = chon([h for h in hang if h["kurt"] is not None])
    giu = bool(cong) and ((cong["fp_gio"] < goc["fp_gio"] and goc["s_hc"] - cong["s_hc"] <= 0.02) or
                          (cong["s_hc"] > goc["s_hc"] and cong["fp_gio"] <= 4))
    # bằng S_hc và FP thì ưu tiên ít thành phần hơn (không cổng)
    ket = {"ten": a.ten, "mo_ta": mo_ta, "khong_cong": goc, "co_cong": cong, "giu_cong": giu,
           "theo_k0": {str(k0): chon([h for h in hang if h["kurt"] == k0]) for k0 in K0}, "luoi": hang}
    json.dump(ket, open(a.ra, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({x: ket[x] for x in ("mo_ta", "khong_cong", "co_cong", "giu_cong")}, ensure_ascii=False, indent=1))
    for k0, h in ket["theo_k0"].items(): print(k0, h and (h["nguong"], h["k"], h["g"], h["s_hc"], h["fp_gio"], h["i"], h["ii"]))

if __name__ == "__main__":
    main()
