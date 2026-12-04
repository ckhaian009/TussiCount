"""Ghi âm thanh TC-02 qua cáp USB (firmware TC02_Ghi_USB) thành các tệp WAV trên Mac.

    python3 ghi_usb.py THU_MUC_RA
      Enter       : đóng tệp đang ghi, mở ngay tệp kế tiếp (như bấm nhanh BOOT)
      q rồi Enter : đóng tệp, dừng hẳn (chữ q, x hoặc "dung"; tắt bộ gõ tiếng Việt cho chắc)
      Ctrl+C      : cũng đóng tệp an toàn rồi dừng

Mỗi tệp GHI_xxxx.wav (16 kHz, 16 bit, một kênh) kèm một dòng trong ghi_nhat_ky_usb.csv:
giờ máy tính lúc mẫu đầu tiên đến, số gói mất/hỏng (đã chèn im lặng đúng độ dài để giữ trục thời gian),
số lần tràn bộ đệm và số mẫu cắt đỉnh trên bo. Đóng Serial Monitor của Arduino IDE trước khi chạy.
"""
import csv
import datetime as dt
import glob
import os
import queue
import struct
import sys
import threading
import time
import zlib

try:
    import serial
except ImportError:
    sys.exit("Thiếu pyserial. Chạy: pip install pyserial   rồi chạy lại.")

FS = 16000
N = 512
DAI_GOI = 18 + N * 2 + 4


def tim_cong():
    ds = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not ds:
        sys.exit("Không thấy TC-02. Cắm cáp vào cổng USB của bo, đóng Serial Monitor, rồi chạy lại.")
    return ds[0]


def dau_wav(n_mau):
    b = n_mau * 2
    return (b"RIFF" + struct.pack("<I", 36 + b) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 1, 1, FS, FS * 2, 2, 16) + b"data" + struct.pack("<I", b))


class Tep:
    def __init__(self, thu_muc, so, phien_ban):
        self.ten = f"GHI_{so:04d}.wav"
        self.p = os.path.join(thu_muc, self.ten)
        self.f = open(self.p, "wb")
        self.f.write(dau_wav(0))
        self.n = 0
        self.mat = 0
        self.hong = 0
        self.bat_dau = None
        self.tran0 = None
        self.cat0 = None
        self.tran = 0
        self.cat = 0
        self.tong_bp = 0.0
        self.khoi_dong_lai = 0
        self.phien_ban = phien_ban
        self.cap_nhat = time.time()

    def ghi(self, b, n_mau):
        self.f.write(b)
        self.n += n_mau
        if time.time() - self.cap_nhat > 10:
            self.dong_dau()

    def dong_dau(self):
        vt = self.f.tell()
        self.f.seek(0)
        self.f.write(dau_wav(self.n))
        self.f.seek(vt)
        self.f.flush()
        os.fsync(self.f.fileno())
        self.cap_nhat = time.time()

    def dong(self, nhat_ky):
        self.dong_dau()
        self.f.close()
        ket = dt.datetime.now()
        moi = not os.path.exists(nhat_ky)
        with open(nhat_ky, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if moi:
                w.writerow(["tep", "phien_ban", "bat_dau", "ket_thuc", "thoi_luong_s", "so_mau",
                            "goi_mat", "goi_hong", "tran_bo_dem", "cat_dinh", "bo_khoi_dong_lai"])
            w.writerow([self.ten, self.phien_ban,
                        self.bat_dau.isoformat(timespec="milliseconds") if self.bat_dau else "",
                        ket.isoformat(timespec="milliseconds"), f"{self.n / FS:.2f}", self.n,
                        self.mat, self.hong, self.tran, self.cat, self.khoi_dong_lai])
        print(f"\nĐóng {self.ten}: {self.n / FS:.1f} s, gói mất {self.mat}, gói hỏng {self.hong}, "
              f"tràn {self.tran}, cắt đỉnh {self.cat}", flush=True)


def doc_phim(q):
    for dong in sys.stdin:
        q.put(dong.strip().lower())


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ra = os.path.expanduser(sys.argv[1])
    os.makedirs(ra, exist_ok=True)
    nhat_ky = os.path.join(ra, "ghi_nhat_ky_usb.csv")
    cong = sys.argv[2] if len(sys.argv) > 2 else tim_cong()
    s = serial.Serial()
    s.port = cong
    s.baudrate = 115200
    s.timeout = 0.2
    s.dtr = False
    s.rts = False
    s.open()
    time.sleep(0.3)
    s.reset_input_buffer()
    s.write(b"?")
    print(f"Mở {cong}. Chờ dữ liệu từ TC-02…", flush=True)

    phien_ban = "?"
    so = 1
    while os.path.exists(os.path.join(ra, f"GHI_{so:04d}.wav")):
        so += 1
    q = queue.Queue()
    threading.Thread(target=doc_phim, args=(q,), daemon=True).start()

    buf = bytearray()
    tep = None
    seq_truoc = None
    t_bao = time.time()
    t_cuoi_goi = time.time()
    t_hoi = time.time()
    try:
        while True:
            k = s.read(8192)
            if k:
                buf += k
            if phien_ban == "?" and time.time() - t_hoi > 1.0:   # TC-02 có thể đang khởi động lại khi mở cổng: hỏi lại mỗi giây
                s.write(b"?")
                t_hoi = time.time()
            # gói chữ
            i = buf.find(b"TC2I")
            if i >= 0:
                j = buf.find(b"\n", i)
                if j > 0:
                    phien_ban = buf[i + 4:j].decode("ascii", "replace").split("|")[0]
                    if tep is not None and tep.phien_ban == "?":
                        tep.phien_ban = phien_ban
                    print(f"Firmware: {buf[i + 4:j].decode('ascii', 'replace')}", flush=True)
                    del buf[i:j + 1]
            # gói âm thanh
            while True:
                i = buf.find(b"TC2A")
                if i < 0:
                    del buf[:max(0, len(buf) - 3)]
                    break
                if i:
                    del buf[:i]
                if len(buf) < DAI_GOI:
                    break
                seq, tran, cat, n = struct.unpack_from("<IIIH", buf, 4)
                if n != N:
                    del buf[:4]
                    continue
                ck, = struct.unpack_from("<I", buf, 18 + N * 2)
                if zlib.adler32(bytes(buf[4:18 + N * 2])) != ck:
                    if tep:
                        tep.hong += 1
                    del buf[:4]
                    continue
                du_lieu = bytes(buf[18:18 + N * 2])
                del buf[:DAI_GOI]
                t_cuoi_goi = time.time()
                if tep is None:
                    tep = Tep(ra, so, phien_ban)
                    so += 1
                    print(f"Mở {tep.ten}", flush=True)
                if tep.bat_dau is not None and seq < seq_truoc:
                    # bo vừa khởi động lại (thường do máy tính mở cổng USB): số thứ tự quay về 0
                    if tep.n < 5 * FS:      # mới vài giây đầu: bỏ phần trước khi bo khởi động lại, bắt đầu tệp lại
                        tep.f.seek(44)
                        tep.f.truncate()
                        tep.n = tep.mat = tep.hong = 0
                        tep.bat_dau = None
                    else:
                        tep.khoi_dong_lai += 1
                        print("CẢNH BÁO: TC-02 vừa khởi động lại giữa chừng (mất vài giây, ghi trong nhật ký).", flush=True)
                        tep.tran0, tep.cat0 = tran - tep.tran, cat - tep.cat
                        seq_truoc = seq - 1
                if tep.bat_dau is None:
                    tep.bat_dau = dt.datetime.now() - dt.timedelta(seconds=N / FS)
                    tep.tran0, tep.cat0 = tran, cat
                    seq_truoc = seq - 1
                mat = (seq - seq_truoc - 1) & 0xFFFFFFFF
                if 0 < mat < 20000:          # chèn im lặng đúng số gói mất để giữ trục thời gian
                    tep.mat += mat
                    tep.ghi(b"\x00" * (mat * N * 2), mat * N)
                seq_truoc = seq
                tep.tran, tep.cat = tran - tep.tran0, cat - tep.cat0
                tep.ghi(du_lieu, N)
            # phím
            while not q.empty():
                lenh = q.get()
                if tep:
                    tep.dong(nhat_ky)
                    tep = None
                if lenh and (lenh[0] in "qQxX" or lenh.startswith(("dung", "dừng", "stop"))):
                    print("Đã dừng.", flush=True)
                    return
                tep = Tep(ra, so, phien_ban)
                so += 1
                print(f"Mở {tep.ten}", flush=True)
            if time.time() - t_bao > 10:
                t_bao = time.time()
                if time.time() - t_cuoi_goi > 3:
                    print("CẢNH BÁO: hơn 3 s không nhận được dữ liệu. Kiểm tra cáp USB.", flush=True)
                elif tep:
                    print(f"  {tep.ten}: {tep.n / FS:.0f} s · gói mất {tep.mat} · hỏng {tep.hong} · "
                          f"tràn {tep.tran} · cắt đỉnh {tep.cat}", flush=True)
    except KeyboardInterrupt:
        pass
    except serial.SerialException as e:
        print(f"\nLỖI: mất kết nối USB với TC-02 ({e}). Tệp đang ghi đã được đóng an toàn.", flush=True)
    finally:
        if tep:
            tep.dong(nhat_ky)
        s.close()


if __name__ == "__main__":
    main()
