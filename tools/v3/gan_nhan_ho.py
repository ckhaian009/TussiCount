"""Gán nhãn tiếng ho theo hiệu lệnh (Mục VI.3.c): tìm khởi đầu/kết thúc trên tệp WAV, dùng giờ bấm làm mốc tìm kiếm.

    python gan_nhan_ho.py du_lieu/2026-11-30/ho

Đọc bam_gio_nhom_A.csv (giờ bấm trên điện thoại) và ghi_nhat_ky_usb.csv (giờ laptop của mẫu đầu mỗi tệp).
Độ lệch đồng hồ điện thoại -> laptop ước lượng riêng cho từng tệp bằng cách khớp chuỗi giờ bấm với chuỗi
khởi đầu xung dải cao (2–6 kHz). Mỗi lần bấm: chọn khởi đầu dải cao mạnh nhất trong cửa sổ [-0,5; +0,6] s quanh giờ dự đoán
(không có thì mở rộng ±1,2 s và đánh dấu can_duyet). Kết thúc khi mức dải rộng xuống dưới max(nền + 8, đỉnh − 25) dB
trong 60 ms, tối đa 1 s mỗi tiếng. Tiếng ho cách nhau dưới 1 s gộp thành một tràng. Ghi nhan_ho.csv và _xem/<tep>.npz để duyệt.
"""
import csv, datetime as dt, os, sys, wave
import numpy as np

FS, HOP = 16000, 80                      # khung 5 ms
TZ = dt.timezone(dt.timedelta(hours=7))

def doc(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768

def loc_dai(y, f1, f2):
    Y = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / FS); Y[(f < f1) | (f > f2)] = 0
    return np.fft.irfft(Y, len(y))

def bao(y):
    k = len(y) // HOP
    return 10 * np.log10(np.mean(y[:k * HOP].reshape(k, HOP) ** 2, 1) + 1e-12)

def khoi_dau(e, nen):
    """Khởi đầu xung: mức vượt nền >= 15 dB và tăng >= 10 dB so với 50 ms trước."""
    out = []
    i = 10
    while i < len(e):
        if e[i] - nen >= 15 and e[i] - e[i - 10:i].min() >= 10:
            j = i
            while j > 0 and e[j - 1] < e[j] and e[j - 1] - nen > 6: j -= 1
            pk = e[i:i + 60].max()
            out.append((j, pk)); i += 60
        else:
            i += 1
    return out

def main(thu_muc):
    log = {r['tep'][:-4]: r for r in csv.DictReader(open(os.path.join(thu_muc, 'ghi_nhat_ky_usb.csv')))}
    bam = [r for r in csv.DictReader(open(os.path.join(thu_muc, 'bam_gio_nhom_A.csv'))) if r['loai'] == 'ho']
    os.makedirs(os.path.join(thu_muc, '_xem'), exist_ok=True)
    dong = []
    for tep in sorted({r['tep'] for r in bam}):
        y = doc(os.path.join(thu_muc, tep + '.wav'))
        eh = bao(loc_dai(y, 2000, 6000)); ea = bao(loc_dai(y, 150, 7900))
        nen_h, nen_a = np.percentile(eh, 20), np.percentile(ea, 20)
        kd = khoi_dau(eh, nen_h)
        t0 = dt.datetime.fromisoformat(log[tep]['bat_dau']).replace(tzinfo=TZ).timestamp()
        rs = [r for r in bam if r['tep'] == tep]
        tb = np.array([float(r['t_ms']) / 1000 - t0 for r in rs])
        tk = np.array([j * HOP / FS for j, _ in kd]); pk = np.array([p for _, p in kd])
        # độ lệch: tối đa tổng mức đỉnh của khởi đầu gần nhất trong ±0,25 s
        best = (-1, 0)
        for c in np.arange(18, 28, 0.01):
            s = 0
            for t in tb + c:
                m = np.abs(tk - t) < 0.25
                if m.any(): s += pk[m].max() - nen_h
            if s > best[0]: best = (s, c)
        c = best[1]
        seg = []
        for r, t in zip(rs, tb + c):
            m = (tk > t - 0.5) & (tk < t + 0.6)
            tt = 'tu_dong'
            if not m.any():
                m = (tk > t - 1.2) & (tk < t + 1.2); tt = 'can_duyet'
            if not m.any():
                dong.append(dict(tep=tep, nguoi=r['nguoi'], vi_tri=r['vi_tri'], thu_tu=r['thu_tu'], gian_doan=r['gian_doan'],
                                 bat_dau_s='', ket_thuc_s='', lech_bam_s='', dinh_db='', cat_dinh=0, trang_thai='khong_thay')); continue
            idx = np.where(m)[0]; i = idx[np.argmax(pk[idx])]
            a = int(tk[i] * FS / HOP)
            # kết thúc: mức dải rộng về dưới nền + 8 dB trong 100 ms liên tục, gộp nếu khởi đầu kế tiếp < 1 s
            b = a + 20
            pa = ea[a:a + 60].max()
            lim = min(len(ea), a + int(1.0 * FS / HOP))
            while b < lim:
                if (ea[b:b + 12] < max(nen_a + 8, pa - 25)).all():
                    nxt = (tk > b * HOP / FS) & (tk < b * HOP / FS + 1.0)
                    if nxt.any() and pk[nxt].max() - nen_h > 20 and b < a + int(2.5 * FS / HOP):
                        a2 = int(tk[nxt][0] * FS / HOP); b = a2 + 20; lim = min(len(ea), a2 + int(1.0 * FS / HOP)); continue
                    break
                b += 1
            s0, s1 = max(0, a * HOP / FS - 0.02), b * HOP / FS
            x = y[int(s0 * FS):int(s1 * FS)]
            dong.append(dict(tep=tep, nguoi=r['nguoi'], vi_tri=r['vi_tri'], thu_tu=r['thu_tu'], gian_doan=r['gian_doan'],
                             bat_dau_s=round(s0, 3), ket_thuc_s=round(s1, 3), lech_bam_s=round(s0 - t, 2),
                             dinh_db=round(pk[i] - nen_h, 1), cat_dinh=int((np.abs(x) >= 0.999).sum()),
                             trang_thai=tt if pk[i] - nen_h >= 15 else 'can_duyet'))
            seg.append(y[max(0, int((s0 - 1.5) * FS)):int((s0 + 2.5) * FS)])
        # ứng viên ho ngoài hiệu lệnh: khởi đầu mạnh (>= 25 dB) cách mọi nhãn > 2 s
        nh = [d for d in dong if d['tep'] == tep and d['bat_dau_s'] != '']
        ngoai = [round(t, 2) for t, p in zip(tk, pk) if p - nen_h >= 25 and all(abs(t - d['bat_dau_s']) > 2 for d in nh)]
        L = 64000; arr = np.zeros((len(seg), L), np.int16)
        for k, s in enumerate(seg): arr[k, :len(s[:L])] = np.round(s[:L] * 32767)
        np.savez_compressed(os.path.join(thu_muc, '_xem', tep + '.npz'), seg=arr)
        print(f"{tep}: lệch đồng hồ {c:.2f} s, {len(nh)}/{len(rs)} nhãn, ứng viên ngoài hiệu lệnh {len(ngoai)}: {ngoai[:12]}")
    with open(os.path.join(thu_muc, 'nhan_ho.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(dong[0].keys())); w.writeheader(); w.writerows(dong)

if __name__ == '__main__':
    main(sys.argv[1])
