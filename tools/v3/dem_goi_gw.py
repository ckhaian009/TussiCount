"""Đếm gói ESP-NOW mà Gateway nhận được (phép thử 10.000 gói, việc fk33).

Gateway (firmware TC_Gateway) in mỗi gói thành một dòng JSON qua USB. Bộ gửi thử (TC_Gui_Thu) gửi
10.000 gói "min" có src "TEST-01", số thứ tự seq từ 1 đến 10.000, mỗi 200 ms.

    python3 dem_goi_gw.py                 # tự tìm cổng /dev/cu.usbmodem*
    python3 dem_goi_gw.py /dev/cu.usbmodem1101

Chạy trước khi cắm nguồn bộ gửi. Dừng: Ctrl+C, hoặc tự dừng 60 s sau gói cuối.
Ghi nhật ký vào ../../du_lieu/<ngày>/gateway/dem_goi_<giờ>.csv. Đạt khi nhận ≥ 99 % (Đề cương XI.3.d).
"""
import glob
import json
import os
import sys
import time
from datetime import datetime

import serial

TONG = 10000
NGUON = "TEST-01"


def tim_cong():
    c = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not c:
        sys.exit("Không thấy cổng /dev/cu.usbmodem*. Cắm Gateway vào laptop, đóng Arduino IDE rồi chạy lại.")
    if len(c) > 1:
        print("Thấy nhiều cổng:", ", ".join(c), "→ dùng", c[0], "(ghi rõ cổng nếu sai)")
    return c[0]


def main():
    cong = sys.argv[1] if len(sys.argv) > 1 else tim_cong()
    goc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "du_lieu",
                       datetime.now().strftime("%Y-%m-%d"), "gateway")
    os.makedirs(goc, exist_ok=True)
    tep = os.path.join(goc, "dem_goi_" + datetime.now().strftime("%H%M%S") + ".csv")
    s = serial.Serial(cong, 115200, timeout=1)
    s.dtr = False
    s.rts = False
    print(f"Đang nghe {cong}. Giờ cắm nguồn bộ gửi thử. Nhật ký: {tep}")
    da_thay = set()
    lap = 0
    loi_json = 0
    seq_max = 0
    lan_cuoi = None
    bat_dau = time.time()
    with open(tep, "w") as f:
        f.write("gio,seq,rssi_khong_co\n")
        try:
            while True:
                dong = s.readline().decode("utf-8", "replace").strip()
                if not dong:
                    if lan_cuoi and time.time() - lan_cuoi > 60:
                        print("60 s không có gói mới, dừng.")
                        break
                    continue
                if not dong.startswith("{"):
                    continue
                try:
                    g = json.loads(dong)
                except ValueError:
                    loi_json += 1
                    continue
                if g.get("type") == "gw":
                    if "mac" in g:
                        print("Gateway sẵn sàng, MAC", g["mac"])
                    elif "tran" in g:
                        print(f"[gateway] chạy {g.get('up')} s, gói bị bỏ do hàng đợi đầy: {g.get('tran')}")
                    continue
                if g.get("type") != "min" or g.get("src") != NGUON:
                    continue
                q = int(g.get("seq", 0))
                lan_cuoi = time.time()
                if q in da_thay:
                    lap += 1
                    continue
                da_thay.add(q)
                seq_max = max(seq_max, q)
                f.write(f"{datetime.now().isoformat(timespec='milliseconds')},{q},\n")
                if len(da_thay) % 500 == 0:
                    mat = seq_max - len(da_thay)
                    print(f"Nhận {len(da_thay)} gói, seq lớn nhất {seq_max}, hụt {mat} "
                          f"({100 * len(da_thay) / max(seq_max, 1):.2f} %)")
                    f.flush()
                if q >= TONG:
                    time.sleep(2)
                    break
        except KeyboardInterrupt:
            print("\nDừng theo Ctrl+C.")
    s.close()
    n = len(da_thay)
    mau = max(seq_max, 1)
    ty_le = 100 * n / mau
    print("\n===== KẾT QUẢ =====")
    print(f"Thời gian: {(time.time() - bat_dau) / 60:.1f} phút")
    print(f"Gói nhận được: {n} / {seq_max} gói đã gửi tới lúc dừng ({ty_le:.2f} %), gói lặp {lap}, dòng lỗi {loi_json}")
    if seq_max < TONG:
        print(f"Chú ý: bộ gửi mới tới seq {seq_max}, chưa đủ {TONG} gói.")
    print("ĐẠT (≥ 99 %)." if ty_le >= 99 and seq_max >= TONG else
          "CHƯA ĐẠT hoặc chưa đủ gói. Gửi file nhật ký cho Claude.")
    print("Nhật ký:", tep)


if __name__ == "__main__":
    main()
