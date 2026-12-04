"""Tạo tệp phát cho K2 (Protocol 2.0, Mục X.2): 210 tiếng ho Coswara, 10 kiểm tra + 5 ô × 40.

Chọn người (đã chạy 04/12/2026, kết quả cố định trong results/k2_danh_sach.csv):
  - Ứng viên: người KHÔNG có trong results/coswara_playlist.csv (P1), có bản ghi cough-heavy hoặc cough-shallow
    chất lượng 2 (annotations/*_labels.csv của Coswara-Data, commit 4942c97e).
  - Thư mục ngày: các thư mục P1 chưa dùng, xếp theo số ứng viên giảm dần, lấy đến khi đủ ≥ 210 người
    (như P1 chỉ lấy một số thư mục ngày): 20200415 (133) và 20220116 (129) → 262 ứng viên.
  - random.Random(2026): xáo danh sách ứng viên (sắp theo thư mục, mã người), lấy 210 người đầu; người có cả hai loại
    chất lượng 2 thì chọn một loại bằng cùng bộ sinh số; rồi xáo 5 ô H1, H3, H5, PĐ, PĐ+B → thứ tự ô.
    10 người đầu = ho kiểm tra; 40 người kế tiếp cho từng ô theo thứ tự ô.
  - Bản ghi không cắt được tiếng ho (segment() lỗi) được thay bằng ứng viên kế tiếp trong danh sách xáo
    (results/k2_du_phong.csv, bắt đầu từ thứ tự 211), cùng loại ho nếu loại đó đạt chất lượng 2; cột thay_cho ghi
    bản bị thay. 04/12: stt 138 (V3EIT06…, cough-heavy) → ứng viên 211 (UVQ8rn…, cough-heavy).
Cắt mỗi bản ghi một tiếng ho đơn bằng đúng hàm segment() của tools/chuan_bi_phat_lai.py, chuẩn hoá đỉnh −1 dBFS,
đổi về 48 kHz như tools/phat_lai/tao_tep_phat.py, hệ số số 0 dB (mức lớn nhất loa phát được; mức đo thực tế
được nhập ở mỗi ô).
Đầu vào: data/coswara/k2_goc/<thư mục>/<người>/<loại>.wav. Đầu ra: data/phat_lai/k2/K2_<stt>.wav, bip.wav
(không đưa lên GitHub), results/k2_lich_phat.csv.   Chạy từ gốc kho: python3 tools/phat_lai/tao_tep_k2.py
"""
import csv, hashlib, os, sys
import numpy as np
import soundfile as sf

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, "tools")); sys.path.insert(0, os.path.join(GOC, "tools", "phat_lai"))
from chuan_bi_phat_lai import segment, FADE_S, PEAK_DBFS  # noqa: E402
from tao_tep_phat import doi_tan_so, ghi, lafmax_db, SR  # noqa: E402

def main():
    os.chdir(GOC)
    ds = list(csv.DictReader(open("results/k2_danh_sach.csv", encoding="utf-8")))
    ra = "data/phat_lai/k2"; os.makedirs(ra, exist_ok=True)
    dong, dem = [], {}
    for r in ds:
        x, sr = sf.read(os.path.join("data/coswara/k2_goc", r["date_folder"], r["participant_id"], r["type"] + ".wav"), always_2d=True)
        x = x.mean(axis=1)
        t0, t1, n_reg, note = segment(x, sr)
        seg = x[int(t0 * sr):int(t1 * sr)].copy()
        f = int(FADE_S * sr)
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        seg *= 10 ** (PEAK_DBFS / 20) / np.max(np.abs(seg))
        y = doi_tan_so(seg, sr)
        ten = f"K2_{int(r['stt_k2']):03d}.wav"
        ghi(os.path.join(ra, ten), y)
        o = r["o"]; dem[o] = dem.get(o, 0) + 1
        dong.append({**r, "thu_tu_trong_o": dem[o], "tep": ten, "tan_so_goc": sr, "doan_bat_dau_s": f"{t0:.3f}",
                     "doan_ket_thuc_s": f"{t1:.3f}", "doan_dai_s": f"{t1 - t0:.3f}", "so_vung_ho_ban_ghi": n_reg,
                     "ghi_chu": note, "lafmax_so_db": round(lafmax_db(y), 2)})
    t = np.arange(int(0.2 * SR)) / SR
    bip = 0.5 * np.sin(2 * np.pi * 1000 * t); k = int(0.005 * SR)
    bip[:k] *= np.linspace(0, 1, k); bip[-k:] *= np.linspace(1, 0, k)
    ghi(os.path.join(ra, "bip.wav"), bip)
    with open("results/k2_lich_phat.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dong[0])); w.writeheader(); w.writerows(dong)
    h = hashlib.sha256()
    for ten in sorted(os.listdir(ra)):
        h.update(ten.encode()); h.update(open(os.path.join(ra, ten), "rb").read())
    d = np.array([float(r["doan_dai_s"]) for r in dong])
    print(f"{len(dong)} tep + bip.wav trong {ra}; doan dai {d.min():.2f}–{d.max():.2f} s (trung vi {np.median(d):.2f});"
          f" qua_ngan {sum('qua_ngan' in r['ghi_chu'] for r in dong)}; SHA-256 thu muc {h.hexdigest()}")

if __name__ == "__main__":
    main()
