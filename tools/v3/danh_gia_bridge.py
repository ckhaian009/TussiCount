"""Mục XII TussiBridge từ bản ghi 29/11/2026 (chỉ xung quét; nhiễu hồng bị loại vì SNR 0–3 dB, Mục XVII).

    python3 danh_gia_bridge.py ../../du_lieu/2026-11-29/bridge

Thứ tự 9 lần đo theo sổ thực địa 29/11 (thu_tu_bridge.py, hạt giống 2026). Mỗi tệp: giải chập Farina, giữ các lần
quét không cắt đỉnh và PNR ≥ tốt nhất − 6 dB (như lam_ir.py); năng lượng theo dải 1/3 quãng tám của từng đáp ứng
(không chuẩn hoá biên độ: loa, vị trí và âm lượng giữ cố định), lấy trung bình dB các lần quét giữ lại.
Độ lợi chèn mỗi lần đo A/B = mức dải − trung bình mức dải của 3 lần trạng thái 0. Tiêu chí (i): trung bình 7 dải
250–1.000 Hz ≥ 3 dB. Tiêu chí (ii): B thấp hơn A ≥ 5 dB tại ≥ 2/3 tần số chặn (FFT đáp ứng, ±50 Hz).
Chọn cho K2 (XII.đ): biến thể có độ lợi chèn trung bình 250–1.000 Hz lớn hơn.
"""
import json, os, sys, wave
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
from xung_quet import xung_16k, loc_nguoc

FS = 16000
DAI = [125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300]
LAN = [(1, "0", "GHI_0006"), (2, "0", "GHI_0012"), (3, "B", "GHI_0014"), (4, "B", "GHI_0016"), (5, "A", "GHI_0018"),
       (6, "A", "GHI_0020"), (7, "0", "GHI_0023"), (8, "B", "GHI_0025"), (9, "A", "GHI_0027")]
HEP = [2140, 2520, 2860]

def doc(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768

def cac_ir(y, inv, n):
    h = fftconvolve(y, inv); a = np.abs(h); aa = a.copy(); pk = []
    for _ in range(8):
        i = int(np.argmax(aa)); pk.append(i); aa[max(0, i - 3 * FS):i + 3 * FS] = 0
    top = a[pk].max(); pk = sorted(i for i in pk if a[i] > top * 0.5)
    tr = int(0.005 * FS); L = int(0.5 * FS); cand = []
    for i in pk:
        if i - tr < 0 or i + int(1.6 * FS) > len(h): continue
        s = h[i - tr:i + int(1.6 * FS)]
        pnr = 20 * np.log10(np.abs(s).max() / np.sqrt(np.mean(s[tr + FS:tr + int(1.5 * FS)] ** 2)))
        cat = int((np.abs(y[max(0, i - n):i]) >= 0.999).sum())
        cand.append((s[:L + tr], pnr, cat))
    best = max(c[1] for c in cand)
    return [c for c in cand if c[2] == 0 and c[1] >= best - 6], len(cand), best, sum(c[2] > 0 for c in cand)

def muc_dai(h):
    hh = np.concatenate([h, np.zeros(FS // 4)]); out = []
    for f in DAI:
        sos = butter(4, [f / 2 ** (1 / 6), min(f * 2 ** (1 / 6), FS / 2 * 0.99)], btype="band", fs=FS, output="sos")
        out.append(10 * np.log10(np.sum(sosfilt(sos, hh) ** 2) + 1e-30))
    return np.array(out)

def muc_hep(h, f, bw=50):
    N = 1 << 16; X = np.abs(np.fft.rfft(h, N)) ** 2; fr = np.fft.rfftfreq(N, 1 / FS)
    return 10 * np.log10(np.mean(X[(fr >= f - bw) & (fr <= f + bw)]) + 1e-30)

def main(goc, ra=None):
    x = xung_16k(); inv = loc_nguoc(x, FS); n = len(x); kq = {}
    for lan, tt, tep in LAN:
        giu, so, best, cat = cac_ir(doc(os.path.join(goc, tep + ".wav")), inv, n)
        if not giu: print(f"Lần {lan} {tt} {tep}: không còn lần quét hợp lệ"); continue
        kq[lan] = dict(tt=tt, tep=tep, quet=so, giu=len(giu), cat=cat, pnr=round(best, 1),
                       dai=np.mean([muc_dai(c[0]) for c in giu], 0),
                       hep=[float(np.mean([muc_hep(c[0], f) for c in giu])) for f in HEP])
        print(f"Lần {lan} ({tt}, {tep}): giữ {len(giu)}/{so} lần quét (bỏ vì cắt đỉnh {cat}), PNR tốt nhất {best:.1f} dB")
    m = [i for i, f in enumerate(DAI) if 250 <= f <= 1000]
    g0 = np.mean([v["dai"] for v in kq.values() if v["tt"] == "0"], 0)
    sd0 = [float(np.mean(v["dai"][m] - g0[m])) for v in kq.values() if v["tt"] == "0"]
    print(f"\nĐộ lặp lại trạng thái 0 (TB 250–1.000 Hz so với trung bình 0): {[round(s, 2) for s in sd0]}")
    res = {}
    for bt in ("A", "B"):
        il = [v["dai"] - g0 for v in kq.values() if v["tt"] == bt]
        tb = [float(np.mean(i[m])) for i in il]
        res[bt] = dict(tung_lan=[round(t, 2) for t in tb], tb=round(float(np.mean(tb)), 2), sd=round(float(np.std(tb, ddof=1)), 2),
                       theo_dai={str(f): round(float(np.mean([i[k] for i in il])), 2) for k, f in enumerate(DAI)},
                       dat_i=bool(np.mean(tb) >= 3))
        print(f"{bt}: TB 250–1.000 Hz từng lần {res[bt]['tung_lan']} → {res[bt]['tb']} dB (SD {res[bt]['sd']}); (i) ≥ 3 dB: "
              f"{'ĐẠT' if res[bt]['dat_i'] else 'KHÔNG ĐẠT'}")
        print("   theo dải: " + "  ".join(f"{f}:{res[bt]['theo_dai'][str(f)]:+.1f}" for f in DAI))
    hA = np.mean([v["hep"] for v in kq.values() if v["tt"] == "A"], 0); hB = np.mean([v["hep"] for v in kq.values() if v["tt"] == "B"], 0)
    d = hB - hA; so = int(sum(d <= -5))
    print("\nB − A tại tần số chặn: " + ", ".join(f"{f} Hz {x:+.1f} dB" for f, x in zip(HEP, d)) +
          f" → (ii): {so}/3, {'ĐẠT' if so >= 2 else 'KHÔNG ĐẠT'}")
    chon = "A" if res["A"]["tb"] >= res["B"]["tb"] else "B"
    print(f"\nBiến thể dùng cho K2 (XII.đ): {chon}")
    out = dict(nguon="du_lieu/2026-11-29/bridge, xung quét", lan={k: {kk: vv for kk, vv in v.items() if kk not in ("dai", "hep")} for k, v in kq.items()},
               lap_lai_trang_thai_0=[round(s, 2) for s in sd0], ket_qua=res,
               b_tru_a_tan_so_chan={str(f): round(float(x), 2) for f, x in zip(HEP, d)}, dat_ii=so >= 2, chon_k2=chon)
    json.dump(out, open(ra or os.path.join(goc, "ket_qua_muc_XII.json"), "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
