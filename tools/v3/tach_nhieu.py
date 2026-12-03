"""Tách tiếng ồn nền 26/11 thành phần huấn luyện (08:30–09:50) và hiệu chỉnh (09:50–10:30), Mục VI.2.

    python tach_nhieu.py du_lieu/2026-11-26/nen_0830_1030 du_lieu/nhieu

Loại (1) các đoạn thẻ ghi hỏng trong loai_tru.csv; (2) đoạn có tiếng người nói (VI.2c), phát hiện tự động:
khung 40 ms là "hữu thanh" khi mức vượt nền (phân vị 20) ít nhất 10 dB và đỉnh tự tương quan chuẩn hoá trong dải
cao độ 80–400 Hz ≥ 0,5; cửa sổ 1 s có ≥ 30 % khung hữu thanh là tiếng nói; nới mỗi bên 0,5 s.
Ghi nhieu_huan_luyen.wav, nhieu_hieu_chinh.wav (nối các phần giữ lại), loai_noi.csv và tom_tat_nhieu.json.
"""
import csv, json, os, sys, wave
import numpy as np
FS = 16000

def main(goc, ra):
    os.makedirs(ra, exist_ok=True)
    with wave.open(os.path.join(goc, "nen_2026-11-26_0830-1030.wav")) as w:
        y = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    tt = json.load(open(os.path.join(goc, "tom_tat.json"), encoding="utf-8"))
    ranh = tt["mau_cat_09_50"]
    hong = np.zeros(len(y), bool)
    for r in csv.DictReader(open(os.path.join(goc, "loai_tru.csv"), encoding="utf-8")):
        hong[int(r["mau_bat_dau"]):int(r["mau_ket_thuc"])] = True
    # phát hiện hữu thanh theo khung 40 ms
    N = 640; k = len(y) // N
    X = y[:k * N].reshape(k, N).astype(np.float32) / 32768
    X = X - X.mean(1, keepdims=True)
    e = 10 * np.log10((X ** 2).mean(1) + 1e-12)
    nen = np.percentile(e[~hong[:k * N].reshape(k, N).any(1)], 20)
    huu = np.zeros(k, bool)
    lo, hi = FS // 400, FS // 80
    for s in range(0, k, 4096):
        B = X[s:s + 4096]
        F = np.fft.rfft(B, 2 * N, axis=1)
        ac = np.fft.irfft(np.abs(F) ** 2, axis=1)[:, :N]
        r = ac[:, lo:hi].max(1) / (ac[:, 0] + 1e-12)
        huu[s:s + len(B)] = (r >= 0.5) & (e[s:s + len(B)] - nen >= 10)
    win = 25  # 1 s
    frac = np.convolve(huu.astype(float), np.ones(win) / win, "same")
    noi = frac >= 0.3
    pad = 12
    noi = np.convolve(noi.astype(float), np.ones(2 * pad + 1), "same") > 0
    noi_mau = np.repeat(noi, N); noi_mau = np.concatenate([noi_mau, np.zeros(len(y) - len(noi_mau), bool)])
    bo = hong | noi_mau
    # ghi danh sách đoạn tiếng nói
    ed = np.flatnonzero(np.diff(np.concatenate([[0], noi.astype(int), [0]])))
    with open(os.path.join(ra, "loai_noi.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["giay_bat_dau", "giay_ket_thuc", "phan"])
        for a, b in zip(ed[::2], ed[1::2]):
            w.writerow([round(a * N / FS, 2), round(b * N / FS, 2), "huan_luyen" if a * N < ranh else "hieu_chinh"])
    tom = {}
    for ten, a, b in (("huan_luyen", 0, ranh), ("hieu_chinh", ranh, len(y))):
        giu = y[a:b][~bo[a:b]]
        with wave.open(os.path.join(ra, f"nhieu_{ten}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(giu.tobytes())
        tom[ten] = dict(tong_s=round((b - a) / FS, 1), the_hong_s=round(hong[a:b].sum() / FS, 1),
                        tieng_noi_s=round((noi_mau[a:b] & ~hong[a:b]).sum() / FS, 1), con_s=round(len(giu) / FS, 1))
    tom["cach_phat_hien_tieng_noi"] = __doc__.split("(VI.2c), ")[1].split("\nGhi")[0]
    json.dump(tom, open(os.path.join(ra, "tom_tat_nhieu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(tom, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
