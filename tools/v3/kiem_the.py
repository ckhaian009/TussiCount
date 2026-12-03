"""Phép thử ghi rồi đọc lại thẻ nhớ (sau khi đã format FAT32, thẻ tên TC02).

    python3 kiem_the.py ghi  /Volumes/TC02 300     # ghi 300 MB mẫu
    (Eject thẻ, rút ra, cắm lại — để Mac đọc thật từ thẻ, không đọc từ bộ nhớ đệm)
    python3 kiem_the.py doc  /Volumes/TC02 300     # đọc lại và so từng byte

FAT32 không cho tệp lớn hơn 4 GB, nên mẫu được chia thành các tệp KT_000.BIN, KT_001.BIN… mỗi tệp 2048 MB.
Mẫu dữ liệu tạo từ vị trí khối nên không cần lưu bản gốc. Báo số MB sai, vị trí sai đầu tiên.
"""
import glob
import hashlib
import os
import sys
import time

KHOI = 1 << 20
MOI_TEP = 2048  # MB mỗi tệp


def mau(i):
    h = hashlib.sha256(f"TC02-{i}".encode()).digest()
    return (h * (KHOI // len(h)))[:KHOI]


def ten_tep(thu_muc, i):
    return os.path.join(thu_muc, f"KT_{i // MOI_TEP:03d}.BIN")


def main():
    viec, thu_muc, mb = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t0 = time.time()
    if viec == "ghi":
        for cu in glob.glob(os.path.join(thu_muc, "KT_*.BIN")) + glob.glob(os.path.join(thu_muc, "KIEM_TRA.BIN")):
            os.remove(cu)
        f = None
        for i in range(mb):
            if i % MOI_TEP == 0:
                if f:
                    f.flush(); os.fsync(f.fileno()); f.close()
                f = open(ten_tep(thu_muc, i), "wb")
            f.write(mau(i))
            if i % 32 == 31:
                f.flush()
                os.fsync(f.fileno())
                print(f"đã ghi {i + 1} / {mb} MB ({(i + 1) / (time.time() - t0):.1f} MB/s)", flush=True)
        f.flush(); os.fsync(f.fileno()); f.close()
        print("Ghi xong. Eject thẻ, rút ra, cắm lại rồi chạy bước 'doc'.")
    else:
        sai, dau, f, tep = 0, None, None, None
        for i in range(mb):
            if ten_tep(thu_muc, i) != tep:
                if f:
                    f.close()
                tep = ten_tep(thu_muc, i)
                f = open(tep, "rb")
            b = f.read(KHOI)
            if b != mau(i):
                sai += 1
                dau = dau if dau is not None else i
            if i % 32 == 31:
                print(f"đã đọc {i + 1} / {mb} MB, sai {sai} MB ({(i + 1) / (time.time() - t0):.1f} MB/s)", flush=True)
        f.close()
        if sai == 0:
            print(f"ĐẠT: {mb} MB đọc lại đúng từng byte. Xoá các tệp KT_*.BIN trước khi cắm vào TC-02.")
        else:
            print(f"KHÔNG ĐẠT: {sai} / {mb} MB sai, đầu tiên ở MB thứ {dau}. KHÔNG dùng thẻ này để ghi dữ liệu.")


if __name__ == "__main__":
    main()
