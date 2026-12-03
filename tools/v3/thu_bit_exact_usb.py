"""Phép thử đồng nhất bit (Protocol 7.6) cho TC-02 qua cáp USB – không cần thẻ nhớ.

    python3 thu_bit_exact_usb.py /dev/cu.usbmodemXXXX

1. Chạy lệnh, rồi bấm RST trên TC-02 (firmware tc02-van-hanh-1.2 trở lên).
2. Script chờ dòng "TDN SAN SANG", gửi thu_dong_nhat.wav (60 s, 119 cửa sổ), nhận điểm từng cửa sổ.
3. So với bộ chạy trên máy tính (v3_2b_tdn.csv). ĐẠT khi mọi cửa sổ lệch 0 bậc int8 và suy luận lớn nhất < 500 ms.
Kết quả ghi vào du_lieu/<ngày>/bit_exact/.
"""
import csv, os, sys, time, wave
from datetime import datetime
import serial

GOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "du_lieu")
WAV = os.path.join(GOC, "2026-12-01", "bit_exact", "thu_dong_nhat.wav")
THAM = os.path.join(GOC, "2026-12-01", "bit_exact", "v3_2b_tdn.csv")


def mo(cong, han):
    t = time.time()
    while time.time() - t < han:
        try:
            s = serial.Serial(); s.port = cong; s.baudrate = 115200; s.timeout = 0.5
            s.dtr = False; s.rts = False      # đặt trước khi mở: mở cổng không làm mạch tự khởi động lại
            s.open(); return s
        except Exception:
            time.sleep(0.2)
    sys.exit("Không mở được cổng " + cong)


def main():
    cong = sys.argv[1]
    w = wave.open(WAV); assert w.getframerate() == 16000 and w.getnchannels() == 1 and w.getsampwidth() == 2
    pcm = w.readframes(w.getnframes())
    print(f"Tệp thử: {len(pcm)//2} mẫu. Đang khởi động lại TC-02…")
    s = mo(cong, 10)
    s.rts = True; time.sleep(0.15); s.rts = False   # khởi động lại mạch qua USB (như nút RST)
    try: s.close()
    except Exception: pass
    time.sleep(0.5); s = mo(cong, 15)
    print("Nếu sau 15 giây chưa thấy 'Đã gửi tệp', bấm RST trên TC-02 một lần.")
    t0 = time.time(); gui = False; ket = []; cuoi = ""; thu = 0
    while time.time() - t0 < 180:
        try:
            dong = s.readline().decode("utf-8", "replace").strip()
        except Exception:                      # cổng mất khi bo khởi động lại: mở lại
            try: s.close()
            except Exception: pass
            s = mo(cong, 15); continue
        if not dong:
            continue
        if dong == "TDN SAN SANG" and not gui:
            try:
                s.write(f"TDN {len(pcm)}\n".encode()); s.flush()
                time.sleep(0.8)   # chờ mạch đọc xong dòng lệnh, cấp bộ nhớ rồi mới gửi dữ liệu (nếu gửi liền, vòng đọc lệnh nuốt mất dữ liệu)
                # gửi chậm, từng gói 128 byte: bộ đệm nhận USB của ESP32-S3 chỉ 256 byte, gửi nhanh thì mạch làm rơi dữ liệu
                tg = time.time()
                for i in range(0, len(pcm), 128):
                    s.write(pcm[i:i + 128])
                    s.flush(); time.sleep(0.0015)
                    if i % 192000 == 0: print(f"  đã gửi {100 * i // len(pcm)} %", flush=True)
                print(f"  đã gửi 100 % trong {time.time() - tg:.0f} s")
                s.flush(); gui = True; print("Đã gửi tệp, đang chấm 119 cửa sổ…")
            except Exception:
                thu += 1
                if thu >= 3: sys.exit("Mạch mất kết nối 3 lần khi đang gửi. Đổi cáp/lỗ USB rồi chạy lại.")
                print(f"Mạch mất kết nối khi đang gửi (lần {thu}) – bấm RST trên TC-02 một lần…")
                try: s.close()
                except Exception: pass
                s = mo(cong, 30)
        elif dong.startswith("TDN,"):
            ket.append(dong.split(",")[1:])
        elif dong.startswith("TDN "):
            print(dong)
            if dong.startswith("TDN END") or dong.startswith("TDN LOI"):
                cuoi = dong; break
    s.close()
    if not ket:
        sys.exit("Không nhận được điểm. Kiểm tra firmware 1.2, cổng, rồi chạy lại và bấm RST.")
    ra = os.path.join(GOC, datetime.now().strftime("%Y-%m-%d"), "bit_exact"); os.makedirs(ra, exist_ok=True)
    tep = os.path.join(ra, "chip_tdn_" + datetime.now().strftime("%H%M%S") + ".csv")
    with open(tep, "w") as f:
        f.write("cua_so,t_bat_dau_s,p_cough,ms_xu_ly\n")
        for r in ket: f.write(",".join(r) + "\n")
    may = list(csv.DictReader(open(THAM)))
    n = min(len(ket), len(may))
    bac = [round(abs(float(ket[i][2]) - float(may[i]["p_cough"])) * 256) for i in range(n)]
    ms = max(int(r[3]) for r in ket)
    print(f"\n===== KẾT QUẢ =====\nCửa sổ: chip {len(ket)}, máy tính {len(may)}")
    print(f"Lệch 0 bậc: {bac.count(0)}/{n}; ≤ 1 bậc: {sum(b <= 1 for b in bac)}/{n}; lệch lớn nhất {max(bac)} bậc")
    print(f"Suy luận lớn nhất: {ms} ms")
    print("ĐẠT" if n == 119 and max(bac) == 0 and ms < 500 else "CHƯA ĐẠT – gửi Claude kết quả này")
    for i in range(n):
        if bac[i]: print(f"  cửa sổ {i}: chip {ket[i][2]} · máy tính {may[i]['p_cough']}")
    print("Lưu:", tep)


if __name__ == "__main__":
    main()
