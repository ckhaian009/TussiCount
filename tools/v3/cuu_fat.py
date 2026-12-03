"""Chép các tệp còn sống từ thẻ FAT32 bị hỏng bảng phân vùng (sector 0), theo đúng chuỗi cluster trong FAT.
Chỉ ĐỌC thẻ.

    sudo python3 cuu_fat.py /dev/rdisk4 ~/TussiCount_KTX/chung_ket/du_lieu/2026-11-26/cuu_the/fat

Tìm boot sector FAT32 trong 4 MB đầu, đọc FAT thứ nhất và thư mục gốc, rồi chép mọi tệp chưa bị xoá
(GHI_*.WAV, GHI_NHAT_KY.CSV) theo chuỗi cluster. In tiến độ mỗi 32 MB và ghi SHA-256 vào SHA256.txt.
"""
import hashlib
import os
import struct
import sys

SEC = 512


def doc(f, pos, n):
    """Đọc n byte tại pos trên thiết bị thô (vị trí và độ dài phải bội số 512)."""
    a = pos - pos % SEC
    b = -(-(pos + n) // SEC) * SEC
    f.seek(a)
    out = bytearray()
    while len(out) < b - a:
        k = f.read(min(1 << 20, b - a - len(out)))
        if not k:
            break
        out += k
    return bytes(out[pos - a:pos - a + n])


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    dev, out = sys.argv[1], os.path.expanduser(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    f = open(dev, "rb", buffering=0)
    dau = doc(f, 0, 4 << 20)
    p = None
    for s in range(len(dau) // SEC):
        b = dau[s * SEC:(s + 1) * SEC]
        if b[510:512] == b"\x55\xaa" and b[82:90] == b"FAT32   ":
            p = s
            break
    if p is None:
        sys.exit("Không thấy boot sector FAT32 trong 4 MB đầu.")
    b = dau[p * SEC:(p + 1) * SEC]
    bps, spc, rsv, nf = struct.unpack("<HBHB", b[11:17])
    fsz, root = struct.unpack("<I", b[36:40])[0], struct.unpack("<I", b[44:48])[0]
    cl = bps * spc
    fat = (p + rsv) * bps
    data = (p + rsv + nf * fsz) * bps
    print(f"Boot sector {p}, cluster {cl} byte, FAT tại {fat}, vùng dữ liệu tại {data}", flush=True)
    F = doc(f, fat, fsz * bps)
    nxt = lambda c: struct.unpack_from("<I", F, 4 * c)[0] & 0x0FFFFFFF

    def chuoi(c):
        r = []
        while 2 <= c < 0x0FFFFFF8 and len(r) < 4_000_000:
            r.append(c)
            c = nxt(c)
        return r

    thu_muc = b"".join(doc(f, data + (c - 2) * cl, cl) for c in chuoi(root))
    tep = []
    for i in range(0, len(thu_muc), 32):
        e = thu_muc[i:i + 32]
        if e[0] == 0:
            break
        if e[0] == 0xE5 or e[11] & 0x18 or e[11] == 0x0F:
            continue
        ten = (e[0:8].decode("ascii", "replace").strip() + "." + e[8:11].decode("ascii", "replace").strip())
        c = (struct.unpack("<H", e[20:22])[0] << 16) | struct.unpack("<H", e[26:28])[0]
        tep.append((ten, c, struct.unpack("<I", e[28:32])[0]))
    print("Tệp còn trong thư mục gốc:", [(t, s) for t, _, s in tep], flush=True)

    bang = []
    for ten, c, size in tep:
        ch = chuoi(c)
        if len(ch) * cl < size:
            print(f"CẢNH BÁO {ten}: chuỗi cluster ngắn hơn kích thước ({len(ch) * cl} < {size})", flush=True)
        # gộp các cluster liền nhau để đọc một lần
        runs, s0, pv = [], ch[0], ch[0]
        for c2 in ch[1:]:
            if c2 != pv + 1:
                runs.append((s0, pv))
                s0 = c2
            pv = c2
        runs.append((s0, pv))
        h = hashlib.sha256()
        con, da, moc = size, 0, 0
        with open(os.path.join(out, ten), "wb") as o:
            for a, z in runs:
                pos, n = data + (a - 2) * cl, (z - a + 1) * cl
                while n > 0 and con > 0:
                    k = min(n, 8 << 20)
                    blk = doc(f, pos, k)[:con]
                    o.write(blk)
                    h.update(blk)
                    con -= len(blk)
                    da += len(blk)
                    pos += k
                    n -= k
                    if da - moc >= 32 << 20:
                        moc = da
                        print(f"  {ten}: {da / 2**20:.0f} / {size / 2**20:.0f} MB", flush=True)
        dong = f"{ten}  cluster_dau={c}  kich_thuoc={size}  da_chep={da}  so_doan={len(runs)}  sha256={h.hexdigest()}"
        print(dong, flush=True)
        bang.append(f"{h.hexdigest()}  {ten}")
    with open(os.path.join(out, "SHA256.txt"), "w") as o:
        o.write("\n".join(bang) + "\n")
    print("Xong. Mở", out)


if __name__ == "__main__":
    main()
