"""Phép thử có đáp án biết trước cho bộ công cụ v3 (chạy trước khi dùng với dữ liệu thật).

    python kiem_thu.py

In ĐẠT/KHÔNG ĐẠT cho từng phép thử và trả mã thoát 1 nếu có phép thử không đạt.
"""
import math
import sys

import numpy as np
from scipy.signal import fftconvolve, resample_poly
from scipy.stats import binomtest

import cham_k as ck
import chia_nhom
import mo_phong_bridge
from chung import FS, rms
from giai_chap import giai_chap, schroeder_t
from tang_cuong import snr_do_lai, tang_cuong_mot
from xung_quet import tep_phat

KQ = []


def bao(ten, ok, chi_tiet=""):
    KQ.append(ok)
    print(f"[{'ĐẠT' if ok else 'KHÔNG ĐẠT'}] {ten}{' · ' + chi_tiet if chi_tiet else ''}")


def ir_tong_hop(rt60, fs=FS, dai=1.2, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(int(dai * fs)) / fs
    h = rng.standard_normal(len(t)) * np.exp(-6.908 * t / rt60)
    h[0] = 4.0
    return h / np.max(np.abs(h))


def thu_giai_chap():
    for rt in (0.4, 0.8):
        h = ir_tong_hop(rt)
        phat = resample_poly(tep_phat(48000), 1, 3)
        y = fftconvolve(phat, h)[:len(phat)] * 0.3
        y += np.random.default_rng(2).standard_normal(len(y)) * 10 ** (-70 / 20)
        ir, pnr = giai_chap(y, FS)
        uoc = schroeder_t(ir, FS)
        that = schroeder_t(h, FS)
        sai = abs(uoc - rt) / rt
        bao(f"Giải chập Farina, RT60 = {rt} s", sai < 0.05 and pnr >= 35,
            f"ước lượng {uoc:.3f} s (từ IR gốc {that:.3f} s), sai số {sai * 100:.1f}%, PNR {pnr:.0f} dB")


def thu_tang_cuong():
    rng = np.random.default_rng(3)
    irs = [("H-T3.wav", ir_tong_hop(0.6, seed=4)), ("D1_B2103_dong.wav", ir_tong_hop(0.9, seed=5) * np.hanning(int(1.2 * FS)))]
    nhieu = rng.standard_normal(FS * 30) * 0.05
    lech, dinh = [], []
    for i in range(60):
        s = np.zeros(FS * 2)
        a = int(rng.integers(0, FS))
        s[a:a + 4000] = rng.standard_normal(4000) * np.hanning(4000) * rng.uniform(0.05, 0.9)
        y, info = tang_cuong_mot(s, irs[1:], irs[:1], nhieu, rng)
        lech.append(abs(info["snr_do"] - info["snr_yeu_cau"]))
        dinh.append(np.max(np.abs(y)))
    bao("Tăng cường: SNR thực tế đúng ±0,5 dB", max(lech) <= 0.5, f"lệch lớn nhất {max(lech):.3f} dB trên 60 tệp")
    bao("Tăng cường: không tệp nào vượt −1 dBFS", max(dinh) <= 10 ** (-1 / 20) + 1e-9, f"đỉnh lớn nhất {20 * math.log10(max(dinh)):.2f} dBFS")


def thu_thong_ke():
    # McNemar chính xác so với kiểm định nhị thức của scipy
    ok = all(abs(ck.mcnemar_chinh_xac(b, c) - binomtest(b, b + c, 0.5).pvalue) < 1e-12 for b, c in [(9, 1), (24, 0), (15, 3), (5, 5)])
    bao("McNemar chính xác khớp scipy.binomtest", ok)
    # Wilson: 72/120 → 51,1–68,3% (đã ghi trong protocol XI.1c)
    lo, hi = ck.wilson(72, 120)
    bao("Wilson 72/120", round(lo * 100, 1) == 51.1 and round(hi * 100, 1) == 68.3, f"{lo * 100:.1f}–{hi * 100:.1f}%")
    # Garwood: 12 sự kiện / 3 giờ → 2,07–6,99 mỗi giờ
    g = ck.garwood(12, 3)
    bao("Poisson Garwood 12/3 giờ", round(g[0], 2) == 2.07 and round(g[1], 2) == 6.99, f"{g[0]:.2f}–{g[1]:.2f}")
    # Newcombe ghép cặp: độ phủ thực của KTC 95% qua 3.000 lần mô phỏng (n = 120, p1 = 0,60, p2 = 0,30, tương quan dương)
    rng = np.random.default_rng(11)
    pr = np.array([0.25, 0.35, 0.05, 0.35])          # a, b, c, d → p1 = 0,60; p2 = 0,30
    phu = 0
    for _ in range(3000):
        a, b, c, d = rng.multinomial(120, pr)
        lo, hi = ck.newcombe_ghep_cap(a, b, c, d)
        phu += lo <= 0.30 <= hi
    bao("Newcombe ghép cặp: độ phủ KTC 95% qua mô phỏng", 0.93 <= phu / 3000 <= 0.975, f"độ phủ {phu / 30:.1f}%")
    # ghép một–một, ưu tiên gần nhất
    g, dung = ck.ghep([10.0, 10.5, 30.0], [10.4, 10.6, 50.0], 1.0)
    bao("Ghép sự kiện một–một", list(g) == [True, True, False] and len(dung) == 2)


def thu_k1_mo_phong():
    rng = np.random.default_rng(9)
    moc, e1, e2 = [], [], []
    t = 1.8e9
    for ng in range(6):
        for vt in ["P1"] * 10 + ["P3"] * 10 + ["PĐ"] * 10:
            t += 8
            moc.append({"nguoi": f"TNV{ng}", "vt": vt, "t": t})
            if rng.random() < 0.25:
                e1.append(t + rng.uniform(-0.3, 0.6))
            if rng.random() < 0.80:
                e2.append(t + rng.uniform(-0.3, 0.6))
    kq = ck.cham_k1(moc, e1, e2)
    s1 = sum(m["tc01"] for m in moc if m["vt"] != "PĐ")
    s2 = sum(m["tc02"] for m in moc if m["vt"] != "PĐ")
    ok = kq["C1"]["tc02"] == f"{s2}/120" and kq["C2"]["tc01"] == f"{s1}/120" and kq["C2"]["hieu"] > 0.4
    bao("Chấm K1 trên dữ liệu mô phỏng có đáp án", ok, f"TC-01 {s1}/120, TC-02 {s2}/120, p = {kq['C2']['p_mcnemar']:.1e}")


def thu_chia_nhom():
    ma = [f"TNV{i:02d}" for i in range(1, 13)]
    a, b = chia_nhom.chia(ma), chia_nhom.chia(list(reversed(ma)))
    ok = a == b and len(a["B"]) == 6 and len(a["A-huấn luyện"]) == 4 and len(a["A-hiệu chỉnh"]) == 2 \
        and set(sum(a.values(), [])) == set(ma)
    bao("Chia nhóm: tất định, đủ 4 + 2 + 6, không trùng", ok)


if __name__ == "__main__":
    thu_chia_nhom()
    thu_giai_chap()
    thu_tang_cuong()
    thu_thong_ke()
    thu_k1_mo_phong()
    bao("Ma trận truyền: c/2L và c/4L", mo_phong_bridge.kiem_thu())
    print(f"\n{sum(KQ)}/{len(KQ)} phép thử đạt.")
    sys.exit(0 if all(KQ) else 1)
