"""Ghi mọi gói Gateway nhận được trong lần chạy 24 giờ (việc fk23) và tóm tắt tỉ lệ gói đến.

    caffeinate -i python3 ghi_gateway.py /dev/cu.usbmodemXXXX

- Ghi từng dòng JSON kèm giờ máy tính vào du_lieu/<ngày>/chay_24h/gateway_<giờ>.jsonl (ghi ngay, không mất khi ngắt).
- Mỗi 10 phút in: số gói "min" và "ev" của TC-02, seq lớn nhất, tỉ lệ đến.
- Dừng: Ctrl+C. Cổng mất (rút cáp) thì tự mở lại.
Tỉ lệ đến = số seq "min" khác nhau nhận được / (seq lớn nhất − seq nhỏ nhất + 1). Đạt khi ≥ 99 % (fk23).
"""
import json, os, sys, time
from datetime import datetime
import serial

NGUON = "TC-02"


def mo(cong):
    while True:
        try:
            s = serial.Serial(cong, 115200, timeout=1); s.dtr = False; s.rts = False; return s
        except Exception:
            print("Chờ cổng", cong, "…"); time.sleep(2)


def tom_tat(seq, ev, gw_tran):
    if not seq:
        return "chưa có gói 'min' từ " + NGUON
    a, b = min(seq), max(seq); mau = b - a + 1
    return (f"min: {len(seq)}/{mau} ({100 * len(seq) / mau:.2f} %), seq {a}–{b} · ev: {len(ev)} · "
            f"Gateway bỏ do hàng đợi đầy: {gw_tran}")


def main():
    cong = sys.argv[1]
    ra = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "du_lieu",
                      datetime.now().strftime("%Y-%m-%d"), "chay_24h")
    os.makedirs(ra, exist_ok=True)
    tep = os.path.join(ra, "gateway_" + datetime.now().strftime("%H%M%S") + ".jsonl")
    print("Ghi vào", tep)
    s = mo(cong); seq = set(); ev = set(); gw_tran = 0; lan_in = time.time()
    with open(tep, "a", buffering=1) as f:
        try:
            while True:
                try:
                    dong = s.readline().decode("utf-8", "replace").strip()
                except Exception:
                    print(datetime.now().strftime("%H:%M:%S"), "mất cổng, mở lại…")
                    try: s.close()
                    except Exception: pass
                    s = mo(cong); continue
                if dong.startswith("{"):
                    f.write(json.dumps({"pc": datetime.now().isoformat(timespec="milliseconds"), "goi": dong}, ensure_ascii=False) + "\n")
                    try:
                        g = json.loads(dong)
                    except ValueError:
                        g = {}
                    if g.get("src") == NGUON and g.get("type") == "min": seq.add(int(g.get("seq", 0)))
                    if g.get("src") == NGUON and g.get("type") == "ev": ev.add(int(g.get("seq", 0)))
                    if g.get("type") == "gw" and "tran" in g: gw_tran = g["tran"]
                if time.time() - lan_in >= 600:
                    lan_in = time.time(); print(datetime.now().strftime("%H:%M"), tom_tat(seq, ev, gw_tran))
        except KeyboardInterrupt:
            pass
    print("\n===== KẾT QUẢ =====\n" + tom_tat(seq, ev, gw_tran))
    if seq:
        a, b = min(seq), max(seq)
        print("ĐẠT (≥ 99 %)" if len(seq) / (b - a + 1) >= 0.99 else "CHƯA ĐẠT")
    print("Tệp:", tep)


if __name__ == "__main__":
    main()
