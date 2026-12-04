"""Chấm K1–K3 một lần sau đóng băng (protocol 2.0, Mục XI). Có thể chạy lại để đối chiếu, nhưng không đổi tham số.

    python cham_k.py k1 --moc tang2_lan_bam_K1.csv --tc01 TC-01_..._su_kien.csv --tc02 TC-02_..._su_kien.csv --tre 0.0
    python cham_k.py quet --moc ... --diem_k1 TC-02_..._diem.csv --dau <epoch> --cuoi <epoch> --tre 0.0 \
                          --su_kien_k1 TC-02_..._su_kien.csv --diem_k3 diem_v3_k3.csv --nhan ... --khoi ...
    python cham_k.py k3 --nhan nhan_day_du.csv --xac_minh xac_minh_mu.csv --v2 su_kien_v2.csv --v3 su_kien_v3.csv --gio 3.0

K1: --moc là CSV của trang “Bấm giờ ho thật” (cột nguoi, khoang_cach_m, loai, t_ms, huy, gian_doan).
    Chỉ lấy dòng loai = ho, không huỷ, không gián đoạn. khoang_cach_m = 1 → P1, 3 → P3, khác → PĐ.
    --tre: độ trễ hệ thống (giây) đo từ 10 tiếng ho kiểm tra theo quy tắc P1 16.6; bằng 0 nếu ≤ 0,3 s.
K3: số phát hiện sai của mỗi mô hình = sự kiện không ghép được với tiếng ho có nhãn (2 giờ gán nhãn đầy đủ)
    + sự kiện bị đánh giá “không ho” trong xác minh mù (1 giờ còn lại). Xem hàm cham_k3.
quet: phân tích phụ đăng ký trước (Mục XVII dòng 33). θ′ chọn trên K1 (F1 lớn nhất, lưới 0,30–0,85 bước 0,05),
    đánh giá trên 4 khối K3 gán nhãn đầy đủ cạnh θ = 0,85. Không thay kết quả chính C1–C3.
Mọi khoảng tin cậy 95%; bootstrap 10.000 lần, hạt giống 2026, lấy mẫu lại theo người.
"""
import argparse
import csv
import json
import math

import numpy as np
from scipy.stats import beta, binom, chi2

from chung import SEED

Z = 1.959963984540054


# ---------- thống kê ----------
def wilson(x, n):
    if n == 0:
        return (float("nan"), float("nan"))
    p = x / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_chinh_xac(b, c):
    """p hai phía của kiểm định nhị thức trên b + c cặp bất đồng."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return float(min(1.0, 2 * binom.cdf(k, n, 0.5)))


def newcombe_ghep_cap(a, b, c, d):
    """KTC 95% của p1 − p2 cho dữ liệu ghép cặp (Newcombe 1998, phương pháp 10).
    a: cả hai bắt; b: chỉ 1 bắt; c: chỉ 2 bắt; d: không bắt. p1 = (a+b)/n, p2 = (a+c)/n."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    tu = a * d - b * c
    if den == 0:
        phi = 0.0
    else:
        tu = max(tu - n / 2, 0) if tu > 0 else tu
        phi = tu / math.sqrt(den)
    dl = p1 - p2
    lo = dl - math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    hi = dl + math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    return lo, hi


def newcombe_doc_lap(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    l1, u1 = wilson(x1, n1)
    l2, u2 = wilson(x2, n2)
    d = p1 - p2
    return d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def garwood(x, t=1.0):
    lo = chi2.ppf(0.025, 2 * x) / 2 / t if x > 0 else 0.0
    hi = chi2.ppf(0.975, 2 * x + 2) / 2 / t
    return float(lo), float(hi)


def ti_so_toc_do(x3, x2):
    """Tỉ số x3/x2 trên cùng thời lượng; KTC từ Clopper–Pearson của x3/(x2+x3)."""
    n = x2 + x3
    if n == 0:
        return float("nan"), (float("nan"), float("nan"))
    lo = beta.ppf(0.025, x3, n - x3 + 1) if x3 > 0 else 0.0
    hi = beta.ppf(0.975, x3 + 1, n - x3) if x3 < n else 1.0
    f = lambda p: p / (1 - p) if p < 1 else float("inf")
    return (x3 / x2 if x2 else float("inf")), (f(lo), f(hi))


def bootstrap_nguoi(nhom, ham, lan=10000, seed=SEED):
    """nhom: dict người → danh sách bản ghi; ham(list bản ghi) → số. Trả KTC phân vị 2,5–97,5%."""
    keys = sorted(nhom)
    rng = np.random.default_rng(seed)
    v = []
    for _ in range(lan):
        chon = rng.integers(0, len(keys), len(keys))
        v.append(ham([r for i in chon for r in nhom[keys[i]]]))
    v = np.array(v, dtype=float)
    v = v[~np.isnan(v)]
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


# ---------- ghép sự kiện ----------
def ghep(moc, su_kien, dung_sai=1.0, tre=0.0):
    """Ghép một–một, ưu tiên cặp gần nhất. Trả mảng bool: mốc i có được ghép không; và tập chỉ số sự kiện đã dùng."""
    ev = np.sort(np.asarray(su_kien, dtype=float) - tre)
    cap = []
    for i, m in enumerate(moc):
        lo, hi = np.searchsorted(ev, m - dung_sai), np.searchsorted(ev, m + dung_sai, side="right")
        for j in range(lo, hi):
            cap.append((abs(ev[j] - m), i, j))
    cap.sort()
    da_moc, da_ev = set(), set()
    for _, i, j in cap:
        if i not in da_moc and j not in da_ev:
            da_moc.add(i)
            da_ev.add(j)
    return np.array([i in da_moc for i in range(len(moc))]), da_ev


def doc_su_kien(f):
    with open(f, encoding="utf-8") as fo:
        r = csv.DictReader(fo)
        cot = "t_su_kien_epoch" if "t_su_kien_epoch" in r.fieldnames else "t"
        return [float(x[cot]) for x in r]


def doc_moc_k1(f):
    out = []
    with open(f, encoding="utf-8-sig") as fo:
        for r in csv.DictReader(fo):
            if (r.get("loai") or "").strip().lower() != "ho":
                continue
            if str(r.get("huy", "")).strip().lower() in ("1", "true", "x", "co"):
                continue
            if str(r.get("gian_doan", "")).strip().lower() in ("1", "true", "x", "?", "co"):
                continue
            kc = str(r.get("khoang_cach_m", "")).strip()
            vt = "P1" if kc in ("1", "1.0") else "P3" if kc in ("3", "3.0") else "PĐ"
            out.append({"nguoi": r["nguoi"], "vt": vt, "t": float(r["t_ms"]) / 1000.0})
    return out


def cham_k1(moc, ev1, ev2, tre=0.0, dung_sai=1.0):
    t = [m["t"] for m in moc]
    g1, _ = ghep(t, ev1, dung_sai, tre)
    g2, _ = ghep(t, ev2, dung_sai, tre)
    for m, a, b in zip(moc, g1, g2):
        m["tc01"], m["tc02"] = bool(a), bool(b)
    hl = [m for m in moc if m["vt"] in ("P1", "P3")]
    kq = {"n_hanh_lang": len(hl)}
    x2, x1 = sum(m["tc02"] for m in hl), sum(m["tc01"] for m in hl)
    n = len(hl)
    nhom = {}
    for m in hl:
        nhom.setdefault(m["nguoi"], []).append(m)
    se = lambda rs, k: (sum(r[k] for r in rs) / len(rs)) if rs else float("nan")
    a_ = sum(m["tc02"] and m["tc01"] for m in hl)
    b_ = sum(m["tc02"] and not m["tc01"] for m in hl)
    c_ = sum(m["tc01"] and not m["tc02"] for m in hl)
    d_ = n - a_ - b_ - c_
    w2 = wilson(x2, n)
    bs2 = bootstrap_nguoi(nhom, lambda rs: se(rs, "tc02"))
    bsd = bootstrap_nguoi(nhom, lambda rs: se(rs, "tc02") - se(rs, "tc01"))
    p = mcnemar_chinh_xac(b_, c_)
    kq.update({
        "C1": {"tc02": f"{x2}/{n}", "do_nhay": x2 / n, "wilson": w2, "bootstrap_nguoi": bs2,
               "dat": x2 / n >= 0.60 and min(w2[0], bs2[0]) >= 0.50},
        "C2": {"tc01": f"{x1}/{n}", "b_chi_tc02": b_, "c_chi_tc01": c_, "p_mcnemar": p, "hieu": (b_ - c_) / n,
               "ktc_bootstrap": bsd, "ktc_newcombe": newcombe_ghep_cap(a_, b_, c_, d_),
               "dat": p < 0.05 and (b_ - c_) / n >= 0.20},
    })
    pd = [m for m in moc if m["vt"] == "PĐ"]
    if pd:
        b3 = sum(m["tc02"] and not m["tc01"] for m in pd)
        c3 = sum(m["tc01"] and not m["tc02"] for m in pd)
        kq["mo_ta_PD"] = {"n": len(pd), "tc01": sum(m["tc01"] for m in pd), "tc02": sum(m["tc02"] for m in pd),
                          "wilson_tc02": wilson(sum(m["tc02"] for m in pd), len(pd)), "p_mcnemar": mcnemar_chinh_xac(b3, c3)}
    g1b, _ = ghep(t, ev1, 1.5, tre)
    g2b, _ = ghep(t, ev2, 1.5, tre)
    idx = [i for i, m in enumerate(moc) if m["vt"] in ("P1", "P3")]
    kq["do_nhay_dung_sai_1_5s"] = {"tc01": float(np.mean(g1b[idx])) if idx else None, "tc02": float(np.mean(g2b[idx])) if idx else None}
    return kq


def cham_k3(nhan, ev_v2, ev_v3, gio, xac_minh=None, dung_sai=1.0):
    """nhan: thời điểm (s) các tiếng ho có nhãn trong 2 giờ gán nhãn đầy đủ, kèm danh sách khoảng [đầu, cuối] của các khối.
    xac_minh: dict thời điểm sự kiện → True/False (có ho hay không) cho 1 giờ còn lại."""
    moc, khoi = nhan
    trong = lambda t: any(a <= t < b for a, b in khoi)
    kq = {}
    fp = {}
    for ten, ev in (("v2", ev_v2), ("v3", ev_v3)):
        e1 = [t for t in ev if trong(t)]
        g, dung = ghep(moc, e1, dung_sai)
        sai1 = len(e1) - len(dung)
        e2 = [t for t in ev if not trong(t)]
        sai2 = sum(1 for t in e2 if not (xac_minh or {}).get(round(t, 1), False))
        x = sai1 + sai2
        fp[ten] = x
        kq[ten] = {"phat_hien_sai": x, "moi_gio": x / gio, "garwood": garwood(x, gio),
                   "do_nhay_ho_tu_nhien": f"{int(g.sum())}/{len(moc)}", "ppv": (len(dung) / len(e1)) if e1 else None}
    r, ci = ti_so_toc_do(fp["v3"], fp["v2"])
    kq["ti_so_v3_v2"] = {"uoc_luong": r, "ktc": ci}
    kq["C3_dat"] = kq["v3"]["moi_gio"] <= 4.0
    return kq


# ---------- phân tích phụ: quét ngưỡng (Mục XVII dòng 33, đăng ký trước khi chấm) ----------
LUOI_NGUONG = [round(0.30 + 0.05 * i, 2) for i in range(12)]   # 0,30; 0,35; …; 0,85
NGUONG_DONG_BANG = 0.85


def doc_diem(tep):
    """Đọc một hay nhiều tệp điểm cửa sổ. Nhận cột (t_bat_dau_epoch, p_cough_v1) của TC-02
    hoặc (t_bat_dau_s, p_cough) của chay_mo_hinh. Trả danh sách (t_bat_dau, p) đã sắp xếp, bỏ dòng trùng."""
    out = {}
    for f in ([tep] if isinstance(tep, str) else tep):
        with open(f, encoding="utf-8") as fo:
            r = csv.DictReader(fo)
            ct = "t_bat_dau_epoch" if "t_bat_dau_epoch" in r.fieldnames else "t_bat_dau_s"
            cp = "p_cough_v1" if "p_cough_v1" in r.fieldnames else "p_cough"
            for x in r:
                if x.get(cp, "") != "":
                    out[round(float(x[ct]), 1)] = float(x[cp])
    return sorted(out.items())


def su_kien_tu_diem(diem, nguong, dau=None, cuoi=None, buoc=0.5):
    """Gộp điểm thành sự kiện đúng như firmware đóng băng với k = 1, g = 0 (tools/chay_mo_hinh/gop_su_kien.py):
    chuỗi cửa sổ liền nhau có p ≥ θ là một sự kiện, thời điểm = tâm cửa sổ điểm cao nhất (bằng nhau lấy sớm nhất).
    Cửa sổ bị mất (khoảng trống trong tệp) coi như dưới ngưỡng. dau/cuoi: chỉ giữ sự kiện có thời điểm trong [dau, cuoi]."""
    if not diem:
        return []
    t_goc = diem[0][0]
    ev, nhom = [], None   # nhom = [chỉ số cuối, t_max, p_max]
    for t, p in diem:
        i = round((t - t_goc) / buoc)
        if p >= nguong:
            if nhom and i == nhom[0] + 1:
                nhom[0] = i
                if p > nhom[2]:
                    nhom[1], nhom[2] = t, p
                continue
            if nhom:
                ev.append(nhom[1] + 0.5)
            nhom = [i, t, p]
        elif nhom:
            ev.append(nhom[1] + 0.5)
            nhom = None
    if nhom:
        ev.append(nhom[1] + 0.5)
    return [e for e in ev if (dau is None or e >= dau) and (cuoi is None or e <= cuoi)]


def quet_k1(moc, diem, dau, cuoi, tre=0.0, dung_sai=1.0, luoi=LUOI_NGUONG):
    """Chọn θ′ trên K1. Sự thật: tiếng ho hành lang (P1, P3). Sự kiện ghép được với tiếng ho PĐ không tính đúng, không tính sai.
    F1 = 2·TP / (2·TP + FP + FN). θ′ = ngưỡng có F1 lớn nhất; bằng nhau lấy ngưỡng cao hơn (ít báo sai hơn)."""
    hl = [m["t"] for m in moc if m["vt"] in ("P1", "P3")]
    pd = [m["t"] for m in moc if m["vt"] == "PĐ"]
    bang = []
    for th in luoi:
        ev = su_kien_tu_diem(diem, th, dau, cuoi)
        g, dung = ghep(hl, ev, dung_sai, tre)
        con = [e for j, e in enumerate(sorted(ev)) if j not in dung]
        _, dung_pd = ghep(pd, con, dung_sai, tre) if pd else (None, set())
        tp = int(g.sum())
        fp = len(ev) - len(dung) - len(dung_pd)
        fn = len(hl) - tp
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
        bang.append({"nguong": th, "su_kien": len(ev), "tp": tp, "fp": fp, "fn": fn,
                     "do_nhay": tp / len(hl) if hl else None, "f1": f1})
    tot = max(bang, key=lambda r: (round(r["f1"], 12), r["nguong"]))
    return {"n_hanh_lang": len(hl), "n_PD": len(pd), "bang": bang, "nguong_chon": tot["nguong"],
            "ghi_chu": "Độ nhạy K1 tại θ′ là trong mẫu (θ′ chọn trên chính K1), chỉ để mô tả."}


def danh_gia_k3(diem, nhan, nguong_chon, dung_sai=1.0):
    """Đánh giá θ′ và θ = 0,85 trên 4 khối K3 gán nhãn đầy đủ (cùng tín hiệu, cùng tiếng ho).
    Giờ thứ ba (xác minh mù) chỉ có nhãn cho sự kiện ở θ = 0,85, nên không dùng ở đây."""
    moc, khoi = nhan
    trong = lambda t: any(a <= t < b for a, b in khoi)
    gio = sum(b - a for a, b in khoi) / 3600.0
    kq, bat = {}, {}
    for ten, th in (("dong_bang_0_85", NGUONG_DONG_BANG), ("nguong_chon", nguong_chon)):
        ev = [e for e in su_kien_tu_diem(diem, th) if trong(e)]
        g, dung = ghep(moc, ev, dung_sai)
        x = int(g.sum())
        sai = len(ev) - len(dung)
        bat[ten] = g
        kq[ten] = {"nguong": th, "do_nhay": f"{x}/{len(moc)}", "do_nhay_ty_le": x / len(moc) if moc else None,
                   "wilson": wilson(x, len(moc)), "phat_hien_sai": sai, "gio": gio, "sai_moi_gio": sai / gio if gio else None,
                   "garwood_moi_gio": garwood(sai, gio) if gio else None, "ppv": len(dung) / len(ev) if ev else None}
    a, b = bat["nguong_chon"].astype(bool), bat["dong_bang_0_85"].astype(bool)
    chi_moi, chi_cu = int((a & ~b).sum()), int((b & ~a).sum())
    kq["so_sanh_ghep_cap"] = {"chi_nguong_chon_bat": chi_moi, "chi_0_85_bat": chi_cu,
                              "p_mcnemar": mcnemar_chinh_xac(chi_moi, chi_cu)}
    return kq


def doi_chieu_thiet_bi(diem, su_kien_csv, dau, cuoi):
    """Kiểm tra bộ gộp lại khớp firmware: sự kiện tính lại ở θ = 0,85 so với sự kiện TC-02 tự ghi, trong [dau, cuoi].
    Chỉ trả khớp/không khớp và số sự kiện lệch, không in thời điểm."""
    tinh = su_kien_tu_diem(diem, NGUONG_DONG_BANG, dau, cuoi)
    tb = [t for t in doc_su_kien(su_kien_csv) if dau <= t <= cuoi]
    _, dung = ghep(tb, tinh, 0.05)
    return {"khop": len(dung) == len(tb) == len(tinh), "lech": len(tb) + len(tinh) - 2 * len(dung)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="lenh", required=True)
    k1 = sp.add_parser("k1")
    k1.add_argument("--moc", required=True)
    k1.add_argument("--tc01", required=True)
    k1.add_argument("--tc02", required=True)
    k1.add_argument("--tre", type=float, default=0.0)
    k3 = sp.add_parser("k3")
    k3.add_argument("--nhan", required=True, help="CSV cột t (s, epoch) các tiếng ho có nhãn; và CSV khối ở --khoi")
    k3.add_argument("--khoi", required=True, help="CSV cột dau, cuoi (epoch) của 4 khối gán nhãn đầy đủ")
    k3.add_argument("--xac_minh", help="CSV cột t (epoch, 1 chữ số thập phân), co_ho (0/1)")
    k3.add_argument("--v2", required=True)
    k3.add_argument("--v3", required=True)
    k3.add_argument("--gio", type=float, default=3.0)
    q = sp.add_parser("quet", help="phân tích phụ, Mục XVII dòng 33")
    q.add_argument("--moc", required=True, help="CSV Bấm giờ ho thật của K1")
    q.add_argument("--diem_k1", required=True, nargs="+", help="TC-02_*_diem.csv của buổi K1")
    q.add_argument("--dau", type=float, required=True, help="epoch tiếng bíp bắt đầu K1")
    q.add_argument("--cuoi", type=float, required=True, help="epoch tiếng bíp kết thúc K1")
    q.add_argument("--tre", type=float, default=0.0)
    q.add_argument("--su_kien_k1", help="TC-02_*_su_kien.csv để đối chiếu bộ gộp với firmware ở θ = 0,85")
    q.add_argument("--diem_k3", nargs="+", help="điểm v3 từng cửa sổ của K3 (chay_mo_hinh, đã quy về epoch)")
    q.add_argument("--nhan")
    q.add_argument("--khoi")
    p.add_argument("--ra", default=None)
    a = p.parse_args()
    if a.lenh == "quet":
        d1 = doc_diem(a.diem_k1)
        kq = {"k1": quet_k1(doc_moc_k1(a.moc), d1, a.dau, a.cuoi, a.tre)}
        if a.su_kien_k1:
            kq["doi_chieu_firmware"] = doi_chieu_thiet_bi(d1, a.su_kien_k1, a.dau, a.cuoi)
        if a.diem_k3:
            with open(a.nhan, encoding="utf-8") as f:
                moc = [float(r["t"]) for r in csv.DictReader(f)]
            with open(a.khoi, encoding="utf-8") as f:
                khoi = [(float(r["dau"]), float(r["cuoi"])) for r in csv.DictReader(f)]
            kq["k3"] = danh_gia_k3(doc_diem(a.diem_k3), (moc, khoi), kq["k1"]["nguong_chon"])
    elif a.lenh == "k1":
        kq = cham_k1(doc_moc_k1(a.moc), doc_su_kien(a.tc01), doc_su_kien(a.tc02), a.tre)
    else:
        with open(a.nhan, encoding="utf-8") as f:
            moc = [float(r["t"]) for r in csv.DictReader(f)]
        with open(a.khoi, encoding="utf-8") as f:
            khoi = [(float(r["dau"]), float(r["cuoi"])) for r in csv.DictReader(f)]
        xm = None
        if a.xac_minh:
            with open(a.xac_minh, encoding="utf-8") as f:
                xm = {round(float(r["t"]), 1): r["co_ho"] in ("1", "true") for r in csv.DictReader(f)}
        kq = cham_k3((moc, khoi), doc_su_kien(a.v2), doc_su_kien(a.v3), a.gio, xm)
    s = json.dumps(kq, ensure_ascii=False, indent=1, default=float)
    print(s)
    if a.ra:
        open(a.ra, "w", encoding="utf-8").write(s)


if __name__ == "__main__":
    main()
