"""Trình phát K2 (Protocol 2.0, Mục X.2): 10 tiếng ho kiểm tra + 5 ô × 40 tiếng, cách nhau 8 s. Chạy trên MacBook nối loa.

Từ gốc kho (cd ~/Documents/GitHub/TussiCount):
    python3 tools/phat_lai/phat_k2.py dau      # đầu buổi: 3 bíp + 10 tiếng ho kiểm tra (loa tại vị trí H1)
    python3 tools/phat_lai/phat_k2.py o        # ô kế tiếp chưa xong, theo thứ tự cố định (hạt giống 2026)
    python3 tools/phat_lai/phat_k2.py o H3     # chạy (lại) đúng một ô
    python3 tools/phat_lai/phat_k2.py cuoi     # cuối buổi: 3 bíp
    thêm --thu để chạy thử không phát âm thanh và không chờ.
Mỗi ô: đặt loa, Enter; phát tệp hiệu chuẩn K2_001 ba lần (cách 8 s), sau mỗi lần nhập mức đỉnh dB(A) đọc trên máy đo
(chế độ MAX, đặt sát micro TC-02); rồi tự phát 40 tiếng ho. Trong lúc phát: g = tiếng vừa phát bị gián đoạn,
p = tạm dừng/tiếp tục, q = dừng (phần còn lại ghi “chưa phát”). Âm lượng Mac và loa để tối đa, giữ nguyên cả buổi.
Nhật ký: results/phat_lai_nhat_ky/k2_<phần>_<ngày-giờ>.csv (không âm thanh, không thông tin cá nhân).
"""
import csv, datetime as dt, glob, json, os, subprocess, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, "tools", "phat_lai"))
from phat_lai import Ban_phim, do_lech_dong_ho, gio  # noqa: E402

TEP, LICH, NK = "data/phat_lai/k2", "results/k2_lich_phat.csv", "results/phat_lai_nhat_ky"
CACH, BIP_CACH, HIEU_CHUAN = 8.0, 2.0, "K2_001.wav"
THU_TU_O = ["PĐ", "H1", "H3", "PĐ+B", "H5"]          # random.Random(2026), xem tools/phat_lai/tao_tep_k2.py
VI_TRI = {"H1": "HANH LANG tang 1, loa cach micro TC-02 1 m (cung truc, cao ngang micro)",
          "H3": "HANH LANG tang 1, loa cach micro TC-02 3 m",
          "H5": "HANH LANG tang 1, loa cach micro TC-02 5 m",
          "PĐ": "TRONG PHONG B2.103, CUA DONG, loa cach cua 1 m, KHONG gan TussiBridge",
          "PĐ+B": "TRONG PHONG B2.103, CUA DONG, loa cach cua 1 m, CO gan TussiBridge bien the B"}
COT = ["phan", "o", "thu_tu_trong_o", "stt_k2", "tep", "loai", "t_phat_epoch", "t_phat", "muc_do_dba", "gian_doan", "ghi_chu"]


class Nhat_ky:
    def __init__(self, phan, thu):
        os.makedirs(NK, exist_ok=True)
        self.duong = os.path.join(NK, f"k2_{phan}_{dt.datetime.now():%Y%m%d-%H%M%S}{'_thu' if thu else ''}.csv")
        self.f = open(self.duong, "w", newline="", encoding="utf-8")
        self.w = csv.DictWriter(self.f, fieldnames=COT); self.w.writeheader(); self.phan = phan; self.thu = thu

    def ghi(self, **k):
        k.setdefault("phan", self.phan); self.w.writerow(k); self.f.flush()

    def phat(self, ten):
        t = time.time()
        if not self.thu:
            p = os.path.join(TEP, ten)
            if not os.path.exists(p): raise FileNotFoundError(p)
            subprocess.Popen(["afplay", p])
        return t

    def hoi(self, cau):
        if self.thu: return ""
        try: return input(cau).strip()
        except EOFError: return ""


def bip3(nk):
    for j in range(3):
        t = nk.phat("bip.wav"); nk.ghi(loai="bip", tep="bip.wav", t_phat_epoch=f"{t:.3f}", t_phat=gio(t), ghi_chu=f"bip {j + 1}")
        print(f"  [{gio(t)}] bip {j + 1}/3"); time.sleep(0 if nk.thu else BIP_CACH)


def chuoi(nk, bp, cac, o):
    t0, i, vua = time.time(), 0, None
    while i < len(cac):
        dich = t0 + i * CACH
        while (con := dich - time.time()) > 0:
            k = bp.doc(min(con, 0.2))
            if k == "g" and vua:
                nk.ghi(o=o, stt_k2=vua["stt_k2"], loai="danh_dau", gian_doan=1, t_phat_epoch=f"{time.time():.3f}", t_phat=gio(time.time()), ghi_chu="gian doan (phim g)")
                print(f"   -> gian doan: stt {vua['stt_k2']}")
            elif k == "p":
                print("   TAM DUNG. Nhan p de tiep tuc."); nk.ghi(o=o, loai="tam_dung", t_phat_epoch=f"{time.time():.3f}")
                while bp.doc(0.5) != "p": pass
                nk.ghi(o=o, loai="tiep_tuc", t_phat_epoch=f"{time.time():.3f}"); print("   TIEP TUC.")
                t0 = time.time() - i * CACH + CACH; dich = t0 + i * CACH
            elif k == "q":
                for r in cac[i:]: nk.ghi(o=o, thu_tu_trong_o=r["thu_tu_trong_o"], stt_k2=r["stt_k2"], tep=r["tep"], loai="ho", ghi_chu="chua phat (dung bang q)")
                return False
        r = cac[i]; t = nk.phat(r["tep"])
        nk.ghi(o=o, thu_tu_trong_o=r["thu_tu_trong_o"], stt_k2=r["stt_k2"], tep=r["tep"], loai="ho", t_phat_epoch=f"{t:.3f}", t_phat=gio(t), gian_doan=0)
        print(f"  [{gio(t)}] {i + 1:2d}/{len(cac)}  {o:5s} stt {r['stt_k2']}"); vua = r; i += 1
    time.sleep(0 if nk.thu else 2.0)
    return True


def o_da_xong():
    xong = set()
    for f in glob.glob(os.path.join(NK, "k2_o-*.csv")):
        if f.endswith("_thu.csv"): continue
        ds = list(csv.DictReader(open(f, encoding="utf-8")))
        ho = [d for d in ds if d["loai"] == "ho"]
        if ho and len([d for d in ho if d["t_phat_epoch"]]) == 40: xong.add(ho[0]["o"])
    return xong


def main():
    os.chdir(GOC)
    global CACH
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; thu = "--thu" in sys.argv
    if thu: CACH = 0.01
    if not a or a[0] not in ("dau", "o", "cuoi"): sys.exit(__doc__)
    lich = list(csv.DictReader(open(LICH, encoding="utf-8")))
    if a[0] == "o":
        xong = o_da_xong()
        o = a[1] if len(a) > 1 else next((x for x in THU_TU_O if x not in xong), None)
        if o is None: sys.exit(f"Ca 5 o da xong: {', '.join(THU_TU_O)}. Chay: phat_k2.py cuoi")
        if o not in VI_TRI: sys.exit("O phai la mot trong: " + ", ".join(THU_TU_O))
        phan = "o-" + o.replace("Đ", "D").replace("+", "_")
    else:
        phan = a[0]
    nk = Nhat_ky(phan, thu)
    lech = "chay thu" if thu else do_lech_dong_ho()
    nk.ghi(loai="bat_dau", t_phat_epoch=f"{time.time():.3f}", t_phat=gio(time.time()), ghi_chu=f"sntp: {lech}")
    print(f"=== K2 {phan}. Lech dong ho: {lech}\n    Nhat ky: {nk.duong}")
    with Ban_phim(thu) as bp:
        if a[0] in ("dau", "cuoi"):
            bp.thuong()
            nk.hoi(("Dat loa tai H1 (hanh lang, cach micro TC-02 1 m). " if a[0] == "dau" else "") + "Enter de phat 3 tieng bip: ")
            bip3(nk)
            if a[0] == "dau":
                time.sleep(0 if thu else 5.0); bp.phim()
                print("  10 tieng ho kiem tra (8 s/tieng):")
                chuoi(nk, bp, [r for r in lich if r["muc_dich"] == "kiem_tra"], "KT")
        else:
            print(f"\nO {o} ({THU_TU_O.index(o) + 1}/5 theo thu tu {' > '.join(THU_TU_O)}; da xong: {', '.join(sorted(xong)) or 'chua'})")
            print("VI TRI LOA: " + VI_TRI[o]); bp.thuong()
            nk.hoi("Dat loa dung vi tri, may do dB(A) sat micro TC-02 (che do MAX). Enter de phat tep hieu chuan: ")
            for j in range(3):
                t = nk.phat(HIEU_CHUAN); time.sleep(0 if thu else 1.5)
                m = nk.hoi(f"  Hieu chuan {j + 1}/3 – nhap muc dinh dB(A) roi Enter (reset MAX sau khi nhap): ")
                nk.ghi(o=o, tep=HIEU_CHUAN, loai="hieu_chuan", t_phat_epoch=f"{t:.3f}", t_phat=gio(t), muc_do_dba=m.replace(",", "."))
                time.sleep(0 if thu else max(0.0, CACH - (time.time() - t)))
            nk.hoi("Enter de bat dau 40 tieng ho (g = gian doan, p = tam dung, q = dung): "); bp.phim()
            ok = chuoi(nk, bp, [r for r in lich if r["o"] == o], o)
            print("Xong o " + o if ok else "DA DUNG GIUA CHUNG o " + o + " – chay lai: phat_k2.py o " + o)
    nk.ghi(loai="ket_thuc", t_phat_epoch=f"{time.time():.3f}", t_phat=gio(time.time()))
    print(f"Nhat ky: {nk.duong}")


if __name__ == "__main__":
    main()
