"""Đầu và cuối buổi K1 (Protocol X.1.d, Kịch bản 3 Mục IX): 3 bíp đồng bộ + 10 tiếng ho kiểm tra để đo độ trễ hệ thống.

    python3 phat_dau_k1.py dau      # đầu buổi: 3 bíp, chờ 5 s, 10 tiếng ho kiểm tra cách nhau 8 s (loa tại vạch 1 m)
    python3 phat_dau_k1.py cuoi     # cuối buổi: 3 bíp

Dùng đúng 10 tệp ho kiểm tra đầu buổi của trình phát P1 (stt 148, 411, 534, 542, 792, 831, 837, 905, 1055, 1074; mức vừa
−10 dB) trong ~/Documents/GitHub/TussiCount/data/phat_lai/tep. Ghi thời điểm phát (giây Unix theo đồng hồ Mac) vào
du_lieu/<ngày>/k1/phat_<dau|cuoi>_<giờ>.csv. Đồng hồ Mac phải bật “Đặt giờ tự động”.
"""
import csv, os, subprocess, sys, time
from datetime import datetime

TEP = os.path.expanduser("~/Documents/GitHub/TussiCount/data/phat_lai/tep")
STT = [148, 411, 534, 542, 792, 831, 837, 905, 1055, 1074]
GOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "du_lieu")


def main():
    phan = sys.argv[1] if len(sys.argv) > 1 else ""
    if phan not in ("dau", "cuoi"): sys.exit("Dùng: python3 phat_dau_k1.py dau | cuoi")
    ds = [("bip", os.path.join(TEP, "bip.wav"))] * 3
    if phan == "dau": ds += [(f"ho_{s:04d}", os.path.join(TEP, f"{s:04d}_-10dB.wav")) for s in STT]
    thieu = [t for _, t in ds if not os.path.exists(t)]
    if thieu: sys.exit("Thiếu tệp: " + ", ".join(thieu))
    ra = os.path.join(GOC, datetime.now().strftime("%Y-%m-%d"), "k1"); os.makedirs(ra, exist_ok=True)
    duong = os.path.join(ra, f"phat_{phan}_{datetime.now().strftime('%H%M%S')}.csv")
    with open(duong, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["thu_tu", "loai", "tep", "t_phat_epoch", "gio_vn"])
        t0 = time.time()
        for i, (loai, tep) in enumerate(ds):
            muc_tieu = t0 + (i * 2 if i < 3 else 6 + 5 + (i - 3) * 8)    # bíp cách 2 s; ho cách 8 s
            while time.time() < muc_tieu: time.sleep(0.005)
            t = time.time(); subprocess.Popen(["afplay", tep])
            w.writerow([i + 1, loai, os.path.basename(tep), f"{t:.3f}", datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]]); f.flush()
            print(f"{i + 1:2d} {loai:8s} {datetime.fromtimestamp(t).strftime('%H:%M:%S')}", flush=True)
        time.sleep(3)
    print("Đã ghi", duong)


if __name__ == "__main__":
    main()
