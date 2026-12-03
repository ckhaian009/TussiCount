"""Đọc thẻ exFAT KHÔNG cần driver exFAT của macOS (chỉ đọc, không ghi gì lên thẻ).

    sudo python3 exfat_doc.py xem /dev/rdisk4s1              # liệt kê thư mục, dung lượng
    sudo python3 exfat_doc.py chep /dev/rdisk4s1 ~/the256_saoluu [thu_muc_con]   # chép tệp ra Mac

Đọc thẳng từ thiết bị thô theo từng khối 512 byte thẳng hàng (thiết bị /dev/rdisk… đòi hỏi vậy).
"""
import os
import struct
import sys


class Thiet_bi:
    def __init__(self, p):
        self.f = open(p, "rb", buffering=0)

    def doc(self, vt, n):
        a = vt - vt % 512
        b = -(-(vt + n) // 512) * 512
        self.f.seek(a)
        out = bytearray()
        while len(out) < b - a:
            k = self.f.read(min(b - a - len(out), 1 << 22))
            if not k:
                break
            out += k
        return bytes(out[vt - a:vt - a + n])


class ExFat:
    def __init__(self, tb):
        self.tb = tb
        bs = tb.doc(0, 512)
        if bs[3:11] != b"EXFAT   ":
            sys.exit("Không phải exFAT.")
        self.fat_off, self.fat_len, self.heap_off, self.so_cl, self.goc = struct.unpack_from("<IIIII", bs, 0x50)
        self.bps = 1 << bs[0x6C]
        self.cb = self.bps << bs[0x6D]
        self._fat = None

    def fat(self, c):
        if self._fat is None:
            raw = self.tb.doc(self.fat_off * self.bps, (self.so_cl + 2) * 4)
            self._fat = struct.unpack(f"<{len(raw) // 4}I", raw)
        return self._fat[c]

    def vt(self, c):
        return self.heap_off * self.bps + (c - 2) * self.cb

    def chuoi(self, dau, dai, lien_tuc):
        if dau < 2:
            return []
        n = max(1, -(-dai // self.cb))
        if lien_tuc:
            return list(range(dau, dau + n))
        out, c = [], dau
        while 2 <= c < 0xFFFFFFF7 and len(out) < n:
            out.append(c)
            c = self.fat(c)
        return out

    def doc_du_lieu(self, dau, dai, lien_tuc):
        for c in self.chuoi(dau, dai, lien_tuc):
            k = min(self.cb, dai)
            if k <= 0:
                break
            yield self.tb.doc(self.vt(c), k)
            dai -= k

    def thu_muc(self, dau, dai=None, lien_tuc=False):
        if dai is None:  # thư mục gốc: theo chuỗi FAT
            raw, c = b"", dau
            while 2 <= c < 0xFFFFFFF7:
                raw += self.tb.doc(self.vt(c), self.cb)
                c = self.fat(c)
        else:
            raw = b"".join(self.doc_du_lieu(dau, dai, lien_tuc))
        out, i = [], 0
        while i + 32 <= len(raw):
            t = raw[i]
            if t == 0x00:
                break
            if t == 0x85:
                so_phu = raw[i + 1]
                thuoc_tinh = struct.unpack_from("<H", raw, i + 4)[0]
                st = raw[i + 32:i + 64]
                co, = struct.unpack_from("<B", st, 1)
                dai_ten = st[3]
                c_dau, = struct.unpack_from("<I", st, 20)
                kich, = struct.unpack_from("<Q", st, 24)
                ten = b""
                for j in range(2, so_phu + 1):
                    ten += raw[i + 32 * j + 2:i + 32 * j + 32]
                ten = ten.decode("utf-16-le", "replace")[:dai_ten]
                out.append(dict(ten=ten, thu_muc=bool(thuoc_tinh & 0x10), dau=c_dau, kich=kich, lien_tuc=bool(co & 2)))
                i += 32 * (so_phu + 1)
            else:
                i += 32
        return out

    def duyet(self, muc=None, duong=""):
        ds = self.thu_muc(self.goc) if muc is None else self.thu_muc(muc["dau"], muc["kich"], muc["lien_tuc"])
        for m in ds:
            p = duong + "/" + m["ten"]
            yield p, m
            if m["thu_muc"]:
                yield from self.duyet(m, p)


def co(n):
    for d in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {d}"
        n /= 1024
    return f"{n:.1f} TB"


def main():
    viec, tb = sys.argv[1], Thiet_bi(sys.argv[2])
    fs = ExFat(tb)
    print(f"exFAT: cluster {fs.cb // 1024} KB, {fs.so_cl} cluster ({co(fs.so_cl * fs.cb)})")
    if viec == "xem":
        tong, so_tep, cap1 = 0, 0, {}
        for p, m in fs.duyet():
            goc = p.split("/")[1]
            if not m["thu_muc"]:
                tong += m["kich"]; so_tep += 1
                cap1.setdefault(goc, [0, 0])
                cap1[goc][0] += m["kich"]; cap1[goc][1] += 1
            elif p.count("/") == 1:
                cap1.setdefault(goc, [0, 0])
        print(f"\nTổng: {so_tep} tệp, {co(tong)}\n")
        print("Mục ở thư mục gốc:")
        for k, (b, n) in sorted(cap1.items(), key=lambda x: -x[1][0]):
            print(f"  {co(b):>10}  {n:>6} tệp  {k}")
    else:
        ra = os.path.expanduser(sys.argv[3])
        chi = "/" + sys.argv[4].strip("/") if len(sys.argv) > 4 else ""
        n = 0
        for p, m in fs.duyet():
            if chi and not (p == chi or p.startswith(chi + "/")):
                continue
            dich = os.path.join(ra, p.lstrip("/"))
            if m["thu_muc"]:
                os.makedirs(dich, exist_ok=True); continue
            os.makedirs(os.path.dirname(dich), exist_ok=True)
            with open(dich, "wb") as f:
                for k in fs.doc_du_lieu(m["dau"], m["kich"], m["lien_tuc"]):
                    f.write(k)
            n += 1
            if n % 50 == 0:
                print(f"đã chép {n} tệp…", flush=True)
        print(f"Xong: chép {n} tệp vào {ra}")


if __name__ == "__main__":
    main()
