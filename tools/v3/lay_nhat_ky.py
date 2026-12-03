"""Lấy nhật ký flash của TC-01/TC-02 qua cáp USB và dựng lại các tệp CSV như trên thẻ nhớ cũ (firmware 1.2 trở lên).

    python3 lay_nhat_ky.py --thiet_bi TC-02 --ra ~/TussiCount_KTX/chung_ket/du_lieu/nhat_ky/TC-02_$(date +%F_%H%M)
    python3 lay_nhat_ky.py --thiet_bi TC-02 --xoa      # sau khi đã lấy và kiểm xong: xoá nhật ký (hai bước, có mã)

Thoát Arduino IDE (Cmd+Q) trước khi chạy. Gửi "NK DUMP", nhận mọi dòng "D|stt|loai|ngay|nội dung", kiểm SHA-256 do thiết bị
tính; khớp thì ghi: nhat_ky_tho.txt (nguyên văn các dòng D|…), SHA256.txt, và các tệp <thiết bị>_<YYYY-MM-DD>_<loại>.csv
có dòng tiêu đề giống firmware. Kiểm thêm: stt tăng dần, không trùng; báo số chỗ hở (thường chỉ ở đầu nhật ký quay vòng
hoặc sau một lần mất điện đúng lúc ghi). Không khớp SHA thì dừng, không ghi CSV.
"""
import argparse, glob, hashlib, os, sys, time
import serial

DUOI = {0: "su_kien", 1: "diem", 2: "moi_phut", 3: "dong_bo"}
DAU_COT = {
    0: "du_lieu,thiet_bi,mo_hinh,nguong,k,g_s,stt,t_su_kien_epoch,t_gio_vn,do_dai_s,diem_tin_cay,so_cua_so",
    1: "t_bat_dau_epoch,p_cough_v1,p_cough_v2",
    2: ("du_lieu,thiet_bi,phut_bat_dau_gio_vn,laeq_dbfs,la90_dbfs,laeq_dba,la90_dba,dien_ap_v,thoi_gian_chay_s,"
        "nhiet_do_chip_c,heap_trong_nho_nhat_b,psram_trong_nho_nhat_b,suy_luan_lon_nhat_ms,khung_bi_mat,cua_so_bo_qua,"
        "so_su_kien_trong_phut,dong_bo_lan_cuoi_gio_vn,dong_bo_lech_ms,dong_bo_nguon,wifi_rssi,loi_the,wifi_bat"),
    3: "du_lieu,thiet_bi,t_epoch,t_gio_vn,nguon,da_co_gio_truoc,lech_ms,rtt_ms",
}

def mo_cong(cong):
    if not cong:
        c = sorted(glob.glob("/dev/cu.usbmodem*")) or sorted(glob.glob("/dev/ttyACM*"))
        if not c: sys.exit("Không thấy cổng USB của thiết bị. Cắm cáp và thoát Arduino IDE.")
        cong = c[0]
    t = time.time()
    while True:
        try:
            s = serial.Serial(); s.port = cong; s.baudrate = 115200; s.timeout = 2
            s.dtr = False; s.rts = False          # đặt trước khi mở: mở cổng không làm mạch khởi động lại
            s.open(); break
        except Exception:
            if time.time() - t > 20: sys.exit("Không mở được cổng " + cong)
            time.sleep(0.5)
    time.sleep(0.3); s.reset_input_buffer()
    return s

def lenh(s, l):
    s.write((l + "\n").encode()); s.flush()

def cho_dong(s, dau, han=20):
    t = time.time()
    while time.time() - t < han:
        d = s.readline().decode("utf-8", "replace").strip()
        if d.startswith(dau): return d
    sys.exit(f"Hết giờ chờ '{dau}'.")

def ghep_cac_lan(thu_muc, sha, n):
    """Ghép mọi tệp lan_loi_<sha12>_*.txt cùng SHA thiết bị: mỗi stt lấy dòng xuất hiện nhiều nhất (hợp lệ),
    xếp theo stt tăng dần, rồi kiểm SHA-256. Trả danh sách byte nếu khớp, None nếu chưa."""
    import glob, collections
    ung = collections.defaultdict(collections.Counter)
    for ten in sorted(glob.glob(os.path.join(thu_muc, f"lan_loi_{sha[:12]}_*.txt"))):
        for x in open(ten, encoding="latin-1", newline="").read().split("\n"):
            b = x.encode("latin-1")
            phan = b.split(b"|", 4)
            if len(phan) != 5 or phan[0] != b"D" or not phan[1].isdigit(): continue
            ung[int(phan[1])][b] += 1
    if len(ung) != n: 
        print(f"  Ghép được {len(ung)}/{n} stt."); return None
    import itertools
    lua = [sorted(c.items(), key=lambda kv: -kv[1]) for _, c in sorted(ung.items())]
    chon = [l[0][0] for l in lua]
    def kiem(ds):
        h = hashlib.sha256()
        for b in ds: h.update(b + b"\n")
        return h.hexdigest() == sha
    if kiem(chon): return chon
    mo = [i for i, l in enumerate(lua) if len(l) > 1][:12]          # stt có hơn một phiên bản: thử các tổ hợp
    for to_hop in itertools.product(*[range(len(lua[i])) for i in mo]):
        ds = list(chon)
        for i, j in zip(mo, to_hop): ds[i] = lua[i][j][0]
        if kiem(ds): return ds
    print("  Đủ stt nhưng SHA chưa khớp."); return None

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--thiet_bi", required=True); p.add_argument("--cong"); p.add_argument("--ra")
    p.add_argument("--xoa", action="store_true"); a = p.parse_args()
    s = mo_cong(a.cong)
    # Hỏi NK? nhắc lại mỗi 2 s trong 40 s: TC-02 vừa khởi động thì chờ 8 s phép thử bit-exact rồi mới nhận lệnh.
    info = None; t = time.time()
    while time.time() - t < 40 and not info:
        try:
            lenh(s, "NK?"); t2 = time.time()
            while time.time() - t2 < 2:
                d = s.readline().decode("utf-8", "replace").strip()
                if d.startswith("NK INFO"): info = d; break
        except Exception:                          # cổng mất khi mạch khởi động lại: mở lại
            try: s.close()
            except Exception: pass
            s = mo_cong(a.cong or s.port)
    if not info: sys.exit("Hết giờ chờ 'NK INFO' (40 s). Kiểm tra cổng, đóng Serial Monitor, chạy lại.")
    print(info)
    if a.xoa:
        if input("Xoá TOÀN BỘ nhật ký trên thiết bị? Gõ XOA để xác nhận: ").strip() != "XOA": sys.exit("Không xoá.")
        lenh(s, "NK XOA"); ma = cho_dong(s, "NK MA").split()[-1]
        lenh(s, f"NK XOA {ma}"); print(cho_dong(s, "NK "), flush=True); return
    if not a.ra: sys.exit("Thiếu --ra")
    os.makedirs(a.ra, exist_ok=True)
    lenh(s, "NK DUMP"); cho_dong(s, "NK BEGIN")
    # Đọc theo khối lớn (không readline từng dòng) để máy tính rút dữ liệu khỏi cổng USB thật nhanh:
    # nếu máy đọc chậm, bộ đệm phát của ESP32-S3 đầy và chip bỏ byte (03/12: mất 11/179053 dòng).
    h = hashlib.sha256(); dong = []; tho = []; t = time.time(); dem = bytearray(); n = sha = None
    s.timeout = 0.2
    while n is None:
        k = s.read(max(1, s.in_waiting))
        if not k:
            if time.time() - t > 30: sys.exit("Mất dữ liệu giữa chừng (30 s không nhận được gì).")
            continue
        t = time.time(); dem += k
        while True:
            i = dem.find(b"\n")
            if i < 0: break
            b = bytes(dem[:i + 1]); del dem[:i + 1]
            if b.startswith(b"NK END"):
                _, _, n, sha = b.decode().split(); break
            if b.startswith(b"D|"):
                h.update(b); tho.append(b.rstrip(b"\n")); dong.append(tho[-1].decode("utf-8", "replace"))
                if len(dong) % 20000 == 0: print(f"  {len(dong)} dòng…", flush=True)
    if int(n) != len(dong) or h.hexdigest() != sha:
        # Lưu lần đọc lỗi (giữ nguyên byte), rồi thử ghép với các lần lỗi trước: mỗi lần chip bỏ những dòng khác nhau,
        # nên ghép theo stt thường đủ dòng. Bản ghép chỉ được nhận khi SHA-256 trùng đúng SHA do thiết bị tính.
        ten = os.path.join(a.ra, f"lan_loi_{sha[:12]}_{time.strftime('%H%M%S')}.txt")
        with open(ten, "w", encoding="latin-1", newline="") as f: f.write("\n".join(x.decode("latin-1") for x in tho) + "\n")
        print(f"Lần này nhận {len(dong)}/{n} dòng. Đã lưu {os.path.basename(ten)}; thử ghép với các lần trước…", flush=True)
        ghep = ghep_cac_lan(a.ra, sha, int(n))
        if ghep is None:
            sys.exit("Chưa ghép đủ. Chạy lại đúng lệnh này thêm một lần (các lần đọc được cộng dồn).")
        tho = ghep; dong = [x.decode("utf-8", "replace") for x in tho]
        print(f"GHÉP THÀNH CÔNG từ các lần đọc: {len(dong)} dòng, SHA-256 trùng thiết bị.", flush=True)
    with open(os.path.join(a.ra, "nhat_ky_tho.txt"), "w", encoding="utf-8") as f: f.write("\n".join(dong) + "\n")
    with open(os.path.join(a.ra, "SHA256.txt"), "w") as f: f.write(f"{sha}  nhat_ky_tho.txt (SHA-256 do thiết bị tính)\n")
    tep = {}; truoc = 0; ho = 0; lui = 0
    for d in dong:
        _, stt, loai, ngay, nd = d.split("|", 4); stt = int(stt); loai = int(loai)
        if truoc and stt <= truoc: lui += 1
        elif truoc and stt != truoc + 1: ho += 1
        truoc = stt
        ten = f"{a.thiet_bi}_{ngay[:4]}-{ngay[4:6]}-{ngay[6:]}_{DUOI.get(loai, f'loai{loai}')}.csv"
        tep.setdefault(ten, (loai, []))[1].append(nd)
    for ten, (loai, ds) in sorted(tep.items()):
        with open(os.path.join(a.ra, ten), "w", encoding="utf-8") as f:
            f.write(DAU_COT.get(loai, "noi_dung") + "\n" + "\n".join(ds) + "\n")
    print(f"KHỚP SHA-256. {len(dong)} dòng → {len(tep)} tệp CSV trong {a.ra}. stt lùi: {lui}; chỗ hở: {ho}.")
    if lui: print("CẢNH BÁO: stt không tăng dần — giữ nguyên nhật ký trên thiết bị và báo lại.")

if __name__ == "__main__":
    main()
