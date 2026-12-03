# Sơ đồ nguyên lý và bảng kết nối dạng chuẩn cho báo cáo (đơn sắc, chú thích hình/bảng) – bản 2.0, 01/12/2026.
# Hình 1 TC-01, Hình 2 TC-02, Hình 3 TussiPod-5; Bảng 1 TC-01/TC-02, Bảng 2 TussiPod-5.
import base64, html, pathlib
OUT = pathlib.Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
SERIF = "'LMRoman','Latin Modern Roman',serif"
LM = '/usr/share/texmf/fonts/opentype/public/lm/'
def _ff(f, w, st):
    d = base64.b64encode(open(LM + f, 'rb').read()).decode()
    return f"@font-face{{font-family:'LMRoman';src:url(data:font/otf;base64,{d}) format('opentype');font-weight:{w};font-style:{st}}}"
FONT_CSS = _ff('lmroman10-regular.otf', 400, 'normal') + _ff('lmroman10-bold.otf', 700, 'normal') + _ff('lmroman10-italic.otf', 400, 'italic')
K = "#000"
e = html.escape

def T(x, y, s, size=13, anchor="start", weight=400, italic=False):
    st = ' font-style="italic"' if italic else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" font-family="{SERIF}" fill="{K}"{st}>{e(s)}</text>'
def L(x1, y1, x2, y2, w=1.4):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{K}" stroke-width="{w}"/>'
def R(x, y, w, h, sw=1.6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="{K}" stroke-width="{sw}"/>'
def gnd(x, y):
    return L(x, y, x, y + 10) + L(x - 12, y + 10, x + 12, y + 10) + L(x - 8, y + 15, x + 8, y + 15) + L(x - 4, y + 20, x + 4, y + 20)
def vcc(x, y, ten):
    return L(x, y, x, y - 22) + L(x - 12, y - 22, x + 12, y - 22, 1.8) + T(x, y - 28, ten, 12.5, "middle")
def khoi(x, y, w, h, ten, phu):
    return R(x, y, w, h) + T(x + w / 2, y + 22, ten, 14, "middle", 700) + T(x + w / 2, y + 39, phu, 11.5, "middle", italic=True)
def dien_tro(x, y, ten):  # ngang, từ x tới x+72
    return (f'<path d="M{x},{y} l6,-7 l12,14 l12,-14 l12,14 l12,-14 l12,14 l6,-7" fill="none" stroke="{K}" stroke-width="1.4"/>'
            + T(x + 36, y - 14, ten, 11.5, "middle"))
def nut(x, y, ten):  # công tắc nhấn: chân trái tại (x,y), chân phải tại (x+50,y)
    return (L(x, y, x + 12, y) + f'<circle cx="{x+14}" cy="{y}" r="2.2" fill="#fff" stroke="{K}" stroke-width="1.2"/>'
            + f'<circle cx="{x+36}" cy="{y}" r="2.2" fill="#fff" stroke="{K}" stroke-width="1.2"/>' + L(x + 38, y, x + 50, y)
            + L(x + 10, y - 10, x + 40, y - 10, 1.4) + L(x + 25, y - 10, x + 25, y - 18, 1.4) + T(x + 25, y - 22, ten, 11, "middle"))
def anten(x, y, ten):
    return (L(x, y, x, y - 26) + f'<path d="M{x-10},{y-36} L{x},{y-26} L{x+10},{y-36}" fill="none" stroke="{K}" stroke-width="1.4"/>'
            + L(x, y - 26, x, y - 38) + T(x + 16, y - 30, ten, 11.5, italic=True))

def hinh(cfg):
    """cfg: mcu, mcu_phu, anten, khoi (danh sách ngoại vi). Mỗi ngoại vi: ten, phu, vcc ('+3,3 V'|'+5 V'|None), vcc_pin,
    chan: [(luoi, chan_mcu, chan_lk)], lr (bool), gnd (bool), dac_biet ('led'|'quat'|'nut'|None)."""
    s = []
    mx, mw = 300, 200
    hx, hw = 700, 190
    y = 95
    noi_y = []                     # tung độ các đường nối để tính chiều cao MCU
    for kb in cfg["khoi"]:
        n = len(kb["chan"])
        if kb.get("dac_biet") == "nut":
            h = 50 + 58 * n
            s.append(T(hx + hw / 2, y + 16, kb["ten"], 14, "middle", 700) + T(hx + hw / 2, y + 32, kb["phu"], 11.5, "middle", italic=True))
            for i, (luoi, a, b) in enumerate(kb["chan"]):
                yy = y + 80 + 58 * i
                s.append(L(mx + mw, yy, hx + 20, yy) + T(mx + mw - 6, yy + 4.5, a, 12, "end") + T((mx + mw + hx) / 2, yy - 5, luoi, 11, "middle"))
                s.append(nut(hx + 20, yy, b) + L(hx + 70, yy, hx + 110, yy) + gnd(hx + 110, yy))
                noi_y.append(yy)
            y += h + 40
            continue
        h = 60 + 30 * n + (28 if kb.get("lr") or kb.get("gnd") else 0)
        s.append(khoi(hx, y, hw, h, kb["ten"], kb["phu"]))
        if kb.get("vcc"):
            s.append(vcc(hx + hw - 40, y, kb["vcc"]) + T(hx + hw - 34, y - 8, kb.get("vcc_pin", "VCC"), 11))
        for i, (luoi, a, b) in enumerate(kb["chan"]):
            yy = y + 62 + 30 * i
            if kb.get("dac_biet") == "led" and i == 0:
                xr = mx + mw + 70
                s.append(L(mx + mw, yy, xr, yy) + dien_tro(xr, yy, "R1  330 Ω") + L(xr + 72, yy, hx, yy)
                         + T(mx + mw - 6, yy + 4.5, a, 12, "end") + T(mx + mw + 35, yy - 5, luoi, 11, "middle") + T(hx + 6, yy + 4.5, b, 12))
            else:
                s.append(L(mx + mw, yy, hx, yy) + T((mx + mw + hx) / 2, yy - 5, luoi, 11, "middle")
                         + T(mx + mw - 6, yy + 4.5, a, 12, "end") + T(hx + 6, yy + 4.5, b, 12))
            noi_y.append(yy)
        yb = y + h - 14
        if kb.get("lr"):
            s.append(T(hx + 6, yb + 4.5, "L/R", 12) + L(hx, yb, hx - 40, yb) + gnd(hx - 40, yb))
        if kb.get("lr") or kb.get("gnd"):
            s.append(T(hx + hw - 6, yb + 4.5, "GND", 12, "end") + L(hx + hw, yb, hx + hw + 30, yb) + gnd(hx + hw + 30, yb))
        if kb.get("dac_biet") == "quat":
            ym = y + 62
            s.append(T(hx + hw - 6, ym + 4.5, "OUT", 12, "end") + L(hx + hw, ym, hx + hw + 50, ym)
                     + f'<circle cx="{hx+hw+72}" cy="{ym}" r="20" fill="#fff" stroke="{K}" stroke-width="1.6"/>' + T(hx + hw + 72, ym + 5, "M", 14, "middle", 700)
                     + T(hx + hw + 72, ym - 28, "M1  quạt 5 V", 11.5, "middle"))
        y += h + 46
    H = max(y, 560)
    my = 70
    mh = max(noi_y) - my + 60
    s.insert(0, khoi(mx, my, mw, mh, cfg["mcu"], cfg["mcu_phu"]))
    s.append(vcc(mx + 55, my, "+3,3 V") + T(mx + 55, my + 58, "3V3", 12, "middle"))
    if cfg.get("v5"):
        s.append(vcc(mx + 145, my, "+5 V") + T(mx + 145, my + 58, "5V", 12, "middle"))
    if cfg.get("anten"):
        s.append(anten(mx + mw - 20, my, cfg["anten"]))
    s.append(T(mx + mw / 2, my + mh - 8, "GND", 12, "middle") + L(mx + mw / 2, my + mh, mx + mw / 2, my + mh + 14) + gnd(mx + mw / 2, my + mh + 14))
    bx, by = 40, my + mh / 2 - 40
    s.append(R(bx, by, 150, 80) + T(bx + 75, by + 30, "BT1", 14, "middle", 700) + T(bx + 75, by + 50, "nguồn 5 V", 12, "middle")
             + T(bx + 75, by + 66, cfg.get("nguon", "(sạc dự phòng)"), 11.5, "middle", italic=True))
    s.append(L(bx + 150, by + 30, mx, by + 30) + T(mx + 6, by + 34.5, "VBUS", 12) + T((bx + 150 + mx) / 2, by + 25, "USB", 11, "middle"))
    s.append(L(bx + 150, by + 55, 250, by + 55) + gnd(250, by + 55))
    w = 1010
    h = max(H, my + mh + 60)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<style>{FONT_CSS}</style><rect width="{w}" height="{h}" fill="#fff"/>{"".join(s)}</svg>')

MIC = lambda: dict(ten="U2  INMP441", phu="micro MEMS, I2S", vcc="+3,3 V", vcc_pin="VDD", lr=True,
                   chan=[("I2S_SCK", "GPIO4", "SCK"), ("I2S_WS", "GPIO5", "WS"), ("I2S_SD", "GPIO6", "SD")])
SD = lambda: dict(ten="U3  Module microSD", phu="giao tiếp SPI", vcc="+3,3 V", gnd=True,
                  chan=[("SD_CS", "GPIO15", "CS"), ("SPI_MOSI", "GPIO16", "MOSI"), ("SPI_SCK", "GPIO17", "SCK"), ("SPI_MISO", "GPIO18", "MISO")])
TC01 = dict(mcu="U1  ESP32-S3-DevKitC-1", mcu_phu="ESP32-S3 N16R8", khoi=[MIC(), SD()])
TC02 = dict(mcu="U1  ESP32-S3-DevKitC-1", mcu_phu="ESP32-S3 N16R8", anten="ESP-NOW 2,4 GHz", khoi=[MIC(), SD()])
POD = dict(mcu="U1  ESP32-S3-DevKitC-1", mcu_phu="ESP32-S3 N16R8", anten="ESP-NOW 2,4 GHz", v5=True, nguon="(adapter 5 V)", khoi=[
    MIC(),
    dict(ten="U3  VL6180X", phu="cảm biến khoảng cách, I2C 0x29", vcc="+3,3 V", vcc_pin="VIN", gnd=True,
         chan=[("I2C0_SDA", "GPIO8", "SDA"), ("I2C0_SCL", "GPIO9", "SCL")]),
    dict(ten="U4  MLX90614-DCC", phu="nhiệt kế hồng ngoại, I2C 0x5A", vcc="+3,3 V", vcc_pin="VIN", gnd=True,
         chan=[("I2C1_SDA", "GPIO1", "SDA"), ("I2C1_SCL", "GPIO2", "SCL")]),
    dict(ten="U5  ST7789 2,0 inch", phu="màn hình TFT, SPI", vcc="+3,3 V", gnd=True,
         chan=[("LCD_SCK", "GPIO16", "SCK"), ("LCD_MOSI", "GPIO17", "MOSI"), ("LCD_CS", "GPIO14", "CS"), ("LCD_DC", "GPIO15", "DC"),
               ("LCD_RST", "GPIO18", "RST"), ("LCD_BL", "GPIO21", "BL")]),
    dict(ten="U6  WS2812B × 12", phu="vòng LED địa chỉ", vcc="+5 V", vcc_pin="5V", gnd=True, dac_biet="led",
         chan=[("LED_DIN", "GPIO10", "DIN")]),
    dict(ten="Q1  Module MOSFET", phu="AO3400 / D4184", vcc="+5 V", vcc_pin="VIN", gnd=True, dac_biet="quat",
         chan=[("FAN_EN", "GPIO11", "SIG")]),
    dict(ten="SW1–SW3  Nút nhấn", phu="kéo lên trong (INPUT_PULLUP)", dac_biet="nut",
         chan=[("BTN_START", "GPIO7", "SW1 BẮT ĐẦU"), ("BTN_YES", "GPIO12", "SW2 CÓ"), ("BTN_NO", "GPIO13", "SW3 KHÔNG")]),
])

BANG1 = [
    ("U1 – ESP32-S3 N16R8", [("—", "Vi điều khiển (DevKitC-1)", "—", "—")]),
    ("U2 – Micro INMP441", [("VDD", "Nguồn 3,3 V", "3V3", "3V3"), ("GND", "Đất", "GND", "GND"), ("L/R", "Chọn kênh trái", "GND", "GND"),
                           ("SCK", "Xung nhịp bit I2S", "GPIO4", "GPIO4"), ("WS", "Chọn kênh I2S", "GPIO5", "GPIO5"),
                           ("SD", "Dữ liệu I2S", "GPIO6", "GPIO6")]),
    ("U3 – Module microSD", [("VCC", "Nguồn 3,3 V", "3V3", "3V3"), ("GND", "Đất", "GND", "GND"), ("CS", "Chọn chip SPI", "GPIO15", "GPIO15"),
                            ("MOSI", "Dữ liệu SPI vào thẻ", "GPIO16", "GPIO16"), ("SCK", "Xung nhịp SPI", "GPIO17", "GPIO17"),
                            ("MISO", "Dữ liệu SPI ra từ thẻ", "GPIO18", "GPIO18")]),
    ("BT1 – Nguồn 5 V", [("USB", "Cấp nguồn cho bo", "USB-C", "USB-C")]),
]
BANG2 = [
    ("U2 – Micro INMP441", [("VDD", "Nguồn 3,3 V", "3V3"), ("GND", "Đất", "GND"), ("L/R", "Chọn kênh trái", "GND"), ("SCK", "Xung nhịp bit I2S", "GPIO4"),
                           ("WS", "Chọn kênh I2S", "GPIO5"), ("SD", "Dữ liệu I2S", "GPIO6")]),
    ("U3 – VL6180X (0x29)", [("VIN", "Nguồn 3,3 V", "3V3"), ("GND", "Đất", "GND"), ("SDA", "Dữ liệu I2C, bus 0 (400 kHz)", "GPIO8"),
                            ("SCL", "Xung nhịp I2C, bus 0", "GPIO9")]),
    ("U4 – MLX90614-DCC (0x5A)", [("VIN", "Nguồn 3,3 V", "3V3"), ("GND", "Đất", "GND"), ("SDA", "Dữ liệu I2C, bus 1 (100 kHz)", "GPIO1"),
                                 ("SCL", "Xung nhịp I2C, bus 1", "GPIO2")]),
    ("U5 – Màn hình ST7789 2,0 inch", [("VCC", "Nguồn 3,3 V", "3V3"), ("GND", "Đất", "GND"), ("SCK", "Xung nhịp SPI", "GPIO16"),
                                      ("MOSI", "Dữ liệu SPI", "GPIO17"), ("CS", "Chọn chip SPI", "GPIO14"), ("DC", "Lệnh/dữ liệu", "GPIO15"),
                                      ("RST", "Khởi động lại", "GPIO18"), ("BL", "Đèn nền", "GPIO21")]),
    ("U6 – Vòng WS2812B 12 LED", [("5V", "Nguồn 5 V", "5V"), ("GND", "Đất", "GND"), ("DIN", "Dữ liệu LED (qua R1 330 Ω)", "GPIO10")]),
    ("Q1 – Module MOSFET, M1 – quạt 5 V", [("VIN", "Nguồn 5 V", "5V"), ("GND", "Đất", "GND"), ("SIG", "Bật/tắt quạt", "GPIO11")]),
    ("SW1–SW3 – Nút nhấn", [("SW1", "BẮT ĐẦU (chân kia về GND)", "GPIO7"), ("SW2", "CÓ (chân kia về GND)", "GPIO12"),
                           ("SW3", "KHÔNG (chân kia về GND)", "GPIO13")]),
    ("BT1 – Nguồn 5 V", [("USB", "Cấp nguồn cho bo", "USB-C")]),
]

def bang1_html():
    h = ['<table class="bk"><thead><tr><th rowspan="2" style="width:28%">Linh kiện</th><th rowspan="2" style="width:12%">Chân</th><th rowspan="2" style="width:30%">Chức năng</th>'
         '<th colspan="2" class="nhom">Chân nối trên bo</th></tr><tr><th style="width:15%">TC-01<br><span>ESP32-S3</span></th><th>TC-02<br><span>ESP32-S3</span></th></tr></thead><tbody>']
    for lk, dong in BANG1[1:]:
        for i, (c, cn, a, b) in enumerate(dong):
            cls = ' class="dau"' if i == 0 and lk != BANG1[1][0] else ""
            o = f'<td rowspan="{len(dong)}" class="lk">{e(lk)}</td>' if i == 0 else ""
            h.append(f'<tr{cls}>{o}<td>{e(c)}</td><td>{e(cn)}</td><td class="c">{e(a)}</td><td class="c">{e(b)}</td></tr>')
    h.append("</tbody></table>")
    return "".join(h)

def bang2_html():
    h = ['<table class="bk"><thead><tr><th style="width:34%">Linh kiện</th><th style="width:12%">Chân</th><th style="width:36%">Chức năng</th>'
         '<th style="width:18%" class="c2">Chân ESP32-S3</th></tr></thead><tbody>']
    for lk, dong in BANG2:
        for i, (c, cn, a) in enumerate(dong):
            cls = ' class="dau"' if i == 0 and lk != BANG2[0][0] else ""
            o = f'<td rowspan="{len(dong)}" class="lk">{e(lk)}</td>' if i == 0 else ""
            h.append(f'<tr{cls}>{o}<td>{e(c)}</td><td>{e(cn)}</td><td class="c">{e(a)}</td></tr>')
    h.append("</tbody></table>")
    return "".join(h)

CSS = FONT_CSS + f'''@page {{ size: A4; margin: 25mm 20mm 25mm 30mm }}
body {{ font-family: {SERIF}; color: #000; font-size: 13pt; margin: 0 }}
figure {{ margin: 0 0 10mm; text-align: center; page-break-inside: avoid }} figure svg {{ width: 100%; height: auto }}
figcaption {{ font-size: 12pt; margin-top: 2mm }} figcaption b, .cap b {{ font-weight: 700 }}
.cap {{ font-size: 12pt; text-align: center; margin: 0 0 2.5mm }}
table.bk {{ border-collapse: collapse; width: 100%; font-size: 11pt; border-top: 1.5pt solid #000; border-bottom: 1.5pt solid #000 }}
.bk th {{ font-weight: 700; padding: 1.6mm 1.6mm; text-align: left; vertical-align: bottom }} .bk th span {{ font-weight: 400; font-style: italic; font-size: 10.5pt }}
.bk thead tr:last-child th, .bk thead th[rowspan] {{ border-bottom: .8pt solid #000 }} .bk th.nhom {{ text-align: center; border-bottom: .5pt solid #000 }}
.bk td {{ padding: 1.1mm 1.6mm; vertical-align: top }} .bk td.c, .bk thead tr:last-child th, .bk th.c2 {{ text-align: center }}
.bk tr.dau td {{ border-top: .5pt solid #000 }}
.tb {{ page-break-inside: avoid; margin-bottom: 10mm }}
.trang {{ page-break-after: always }}
.don {{ background:#fff; padding: 0; width: 160mm }}
#h3 svg {{ height: 222mm; width: auto; max-width: 100% }}
#b2 {{ page-break-inside: auto }}
'''

CAP = {
    "h1": "<b>Hình 1.</b> Sơ đồ nguyên lý thiết bị đếm TC-01 (ESP32-S3)",
    "h2": "<b>Hình 2.</b> Sơ đồ nguyên lý thiết bị đếm TC-02 (ESP32-S3, mô hình v3, ESP-NOW)",
    "h3": "<b>Hình 3.</b> Sơ đồ nguyên lý trạm tự kiểm tra TussiPod-5 (ESP32-S3)",
    "b1": "<b>Bảng 1.</b> Kết nối giữa linh kiện và bo vi điều khiển của TC-01 và TC-02",
    "b2": "<b>Bảng 2.</b> Kết nối giữa linh kiện và bo vi điều khiển của TussiPod-5",
}

def main():
    svg = {"h1": hinh(TC01), "h2": hinh(TC02), "h3": hinh(POD)}
    ten = {"h1": "Hinh_1_So_do_TC-01", "h2": "Hinh_2_So_do_TC-02", "h3": "Hinh_3_So_do_TussiPod-5"}
    for k, v in svg.items():
        (OUT / f"{ten[k]}.svg").write_text(v, encoding="utf-8")
    fig = lambda k: f'<figure id="{k}">{svg[k]}<figcaption>{CAP[k]}</figcaption></figure>'
    tb = lambda k, b: f'<div class="tb" id="{k}"><p class="cap">{CAP[k]}</p>{b}</div>'
    doc = (f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>TussiCount 2.0 – sơ đồ nguyên lý và bảng kết nối</title><style>{CSS}</style><body>'
           f'<div class="trang">{fig("h1")}{fig("h2")}</div><div class="trang">{fig("h3")}</div>'
           f'<div class="trang">{tb("b1", bang1_html())}</div>{tb("b2", bang2_html())}</body></html>')
    (OUT / "formal.html").write_text(doc, encoding="utf-8")
    # trang lẻ để chụp PNG từng hình/bảng
    for k in ("h1", "h2", "h3"):
        (OUT / f"{k}.html").write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS} body{{margin:0}}</style><body><div class="don">{fig(k)}</div></body>', encoding="utf-8")
    (OUT / "b1.html").write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS} body{{margin:0}}</style><body><div class="don">{tb("b1", bang1_html())}</div></body>', encoding="utf-8")
    (OUT / "b2.html").write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS} body{{margin:0}}</style><body><div class="don">{tb("b2", bang2_html())}</div></body>', encoding="utf-8")

main()
