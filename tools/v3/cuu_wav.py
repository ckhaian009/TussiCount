"""Cứu tệp WAV của TC-02 từ thẻ nhớ hỏng hệ thống tệp (chỉ ĐỌC thẻ, không ghi gì lên thẻ).

    diskutil list                                   # tìm thẻ ~16 GB, ví dụ /dev/disk4
    sudo python3 cuu_wav.py /dev/rdisk4 ~/TussiCount_KTX/chung_ket/du_lieu/2026-11-26/cuu_the

Quét 6 GB đầu của thẻ (đổi bằng --gb), tìm đầu tệp RIFF/WAVE 16 kHz, 16 bit, một kênh do firmware
hieu-chuan ghi, rồi chép phần dữ liệu ra tệp WAV mới. Firmware ghi tệp liên tục từ đầu vùng trống,
và cập nhật đầu tệp mỗi 5 s, nên kích thước trong đầu tệp gần đúng; nếu đầu tệp ghi 0, công cụ lấy tới
đầu tệp kế tiếp hoặc tới vùng toàn số 0. Kết quả: cuu_*.wav và bao_cao.txt (vị trí, độ dài, SHA-256).
"""
import hashlib
import os
import struct
import sys

CHUNK = 1024 * 1024   # 1 MB: một số đầu đọc thẻ treo khi đọc khối 4 MB


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    dev, out = sys.argv[1], os.path.expanduser(sys.argv[2])
    gb = 6.0
    if "--gb" in sys.argv:
        gb = float(sys.argv[sys.argv.index("--gb") + 1])
    lim = int(gb * 1024 ** 3)
    os.makedirs(out, exist_ok=True)
    f = open(dev, "rb", buffering=0)
    print("Đã mở", dev, "- bắt đầu quét", flush=True)

    # 1) tìm mọi đầu tệp WAV hợp lệ (đầu tệp luôn bắt đầu ở đầu sector 512 byte)
    heads = []
    pos = 0
    while pos < lim:
        buf = f.read(CHUNK)
        if not buf:
            break
        i = buf.find(b"RIFF")
        while i != -1:
            off = pos + i
            if off % 512 == 0 and buf[i + 8:i + 16] == b"WAVEfmt " and i + 44 <= len(buf):
                ch, fs, _, _, bits = struct.unpack("<HIIHH", buf[i + 22:i + 36])
                if ch == 1 and fs == 16000 and bits == 16 and buf[i + 36:i + 40] == b"data":
                    size = struct.unpack("<I", buf[i + 40:i + 44])[0]
                    heads.append((off, size))
            i = buf.find(b"RIFF", i + 4)
        pos += len(buf)
        if pos % (32 * 1024 * 1024) < CHUNK:
            print(f"đã quét {pos / 1024 ** 2:.0f} MB, thấy {len(heads)} đầu tệp", flush=True)
    print(f"Tổng: {len(heads)} đầu tệp WAV")
    with open(os.path.join(out, "dau_tep.txt"), "w") as o:
        for off, size in heads:
            o.write(f"{off} {size}\n")
            print("  đầu tệp tại", off, "kích thước ghi trong đầu tệp", size, flush=True)

    # 2) chép dữ liệu của từng tệp
    bc = []
    for k, (off, size) in enumerate(heads):
        nxt = heads[k + 1][0] if k + 1 < len(heads) else lim
        maxlen = nxt - (off + 44)
        n = size if 0 < size <= maxlen else maxlen
        f.seek(off)                                 # thiết bị thô: chỉ đọc được từ vị trí và độ dài bội số 512
        dau = f.read(512)[44:]
        ten = os.path.join(out, f"cuu_{k + 1:02d}_off{off // 512}.wav")
        h = hashlib.sha256()
        con = n
        da = 0
        tin = 0 < size <= maxlen
        buoc = CHUNK if tin else 65536
        with open(ten, "wb") as o:
            o.write(b"\0" * 44)
            zeros = 0
            du = dau
            while con > 0:
                if du:
                    b, du = du[:con], b""
                else:
                    b = f.read(buoc)
                    if not b:
                        break
                    b = b[:con]
                if not tin:                             # không tin kích thước: dừng khi gặp 1 MB toàn số 0
                    zeros = zeros + len(b) if b.count(0) == len(b) else 0
                    if zeros >= 1024 * 1024:
                        da -= zeros - len(b)
                        break
                o.write(b)
                da += len(b)
                con -= len(b)
            da -= da % 2
            o.truncate(44 + da)
            o.seek(0)
            o.write(b"RIFF" + struct.pack("<I", 36 + da) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 16000, 32000, 2, 16)
                    + b"data" + struct.pack("<I", da))
            o.truncate(44 + da)
        with open(ten, "rb") as o:
            for b in iter(lambda: o.read(CHUNK), b""):
                h.update(b)
        dong = f"{os.path.basename(ten)}  vi_tri={off}  kich_thuoc_dau_tep={size}  da_chep={da}  thoi_luong={da / 32000:.1f}s  sha256={h.hexdigest()}"
        print(dong)
        bc.append(dong)
    with open(os.path.join(out, "bao_cao.txt"), "w") as o:
        o.write(f"thiet_bi={dev}  quet={gb} GB\n" + "\n".join(bc) + "\n")
    print("Xong. Mở", out)


if __name__ == "__main__":
    main()
