"""Mẫu âm khó (Mục VI.6.c) và tiếng ho A-huấn luyện (VI.6.b) để tải lên Edge Impulse, nhãn noise/cough.

    python tao_mau_am_kho.py du_lieu/ei_v3

b2_am_kho/training/noise: hội thoại A-huấn luyện (cặp C1, C2, các lượt hợp lệ) cắt đoạn 2 s không chồng;
  tiếng ồn huấn luyện (du_lieu/nhieu/nhieu_huan_luyen.wav) cắt đoạn 1 s, bước 0,5 s.
b3_ho_A/goc/training/cough: đoạn 2 s của A-huấn luyện (du_lieu/2026-11-30/ho/cat/huan_luyen), giữ nguyên.
Tên tệp mở đầu bằng nhãn và chứa mã nhóm (__nhom-<mã>) để gắn metadata `nhom` sau khi tải.
"""
import csv, glob, os, shutil, sys, wave
import numpy as np
FS = 16000

def doc(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2")

def ghi(p, x):
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(x.astype("<i2").tobytes())

def main(ra):
    nk = os.path.join(ra, "b2_am_kho", "training", "noise"); os.makedirs(nk, exist_ok=True)
    dem = {"hoi_thoai": 0, "nen": 0, "ho_A": 0}
    ht = "du_lieu/2026-11-29/hoi_thoai"
    for r in csv.DictReader(open(os.path.join(ht, "tep_hop_le.csv"), encoding="utf-8")):
        if r["dung"] != "co" or r["cap"] not in ("C1", "C2"): continue
        y = doc(os.path.join(ht, r["tep"]))
        for k in range(len(y) // (2 * FS)):
            ghi(os.path.join(nk, f"noise.hoithoai_{r['cap']}_l{r['luot']}_{k:03d}__nhom-ht{r['cap']}.wav"), y[k * 2 * FS:(k + 1) * 2 * FS]); dem["hoi_thoai"] += 1
    y = doc("du_lieu/nhieu/nhieu_huan_luyen.wav")
    for k in range((len(y) - FS) // (FS // 2) + 1):
        a = k * FS // 2
        # nhóm theo khối 5 phút để validation không lẫn đoạn chồng nhau
        ghi(os.path.join(nk, f"noise.nen_{k:05d}__nhom-nen{a // (300 * FS):02d}.wav"), y[a:a + FS]); dem["nen"] += 1
    hc = os.path.join(ra, "b3_ho_A", "goc", "training", "cough"); os.makedirs(hc, exist_ok=True)
    for f in sorted(glob.glob("du_lieu/2026-11-30/ho/cat/huan_luyen/*.wav")):
        n = os.path.basename(f)[:-4]
        shutil.copy(f, os.path.join(hc, f"cough.hoA_{n}__nhom-{n.split('_')[0]}.wav")); dem["ho_A"] += 1
    print(dem)

if __name__ == "__main__":
    main(sys.argv[1])
