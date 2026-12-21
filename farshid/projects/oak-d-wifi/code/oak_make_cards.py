#!/usr/bin/env python3
"""Generate the X/Twitter carousel cards documenting the OAK-D WiFi setup."""
import os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.expanduser("~/oak-depth")
ASSETS = f"{ROOT}/doc/assets"
OUT = f"{ROOT}/doc/cards"
os.makedirs(OUT, exist_ok=True)

W, H, S = 1080, 1350, 2
BG0, BG1 = (7, 10, 15), (13, 18, 27)
PANEL, PANEL2, BORDER = (17, 23, 33), (12, 17, 25), (33, 45, 62)
TEXT = (233, 239, 247)
MUTED = (146, 160, 179)
FAINT = (92, 106, 126)
CYAN = (56, 189, 248)
GREEN = (52, 211, 153)
AMBER = (251, 191, 36)
RED = (248, 113, 113)
VIOLET = (167, 139, 250)
ORANGE = (251, 146, 60)
WHITE = (255, 255, 255)

_fonts = {}


def F(size, weight="Regular", mono=False):
    key = (size, weight, mono)
    if key in _fonts:
        return _fonts[key]
    if mono:
        try:
            f = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", int(size * S), index=0 if weight == "Regular" else 1,
                                   layout_engine=ImageFont.Layout.BASIC)
        except Exception:
            f = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", int(size * S), index=0 if weight == "Regular" else 1)
    else:
        f = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", int(size * S))
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    _fonts[key] = f
    return f


def clamp(v):
    return max(0, min(255, int(v)))


class Card:
    def __init__(self, idx, total=8, glow=CYAN):
        self.idx, self.total = idx, total
        # vertical gradient
        t = np.linspace(0, 1, H * S, dtype=np.float32)[:, None, None]
        top = np.array(BG1, dtype=np.float32)[None, None, :]
        bot = np.array(BG0, dtype=np.float32)[None, None, :]
        arr = (top * (1 - t) + bot * t)
        arr = np.repeat(arr, W * S, axis=1)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        # soft glow top-right / bottom-left
        self.img = self._glow(img, glow)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self._chrome()

    def _glow(self, base, color):
        gw, gh = 270, 338
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        def blob(cx, cy, rx, ry, gain):
            dd = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
            return np.exp(-dd) * gain
        a = blob(gw * 0.98, gh * 0.02, gw * 0.55, gh * 0.32, 0.30) + blob(gw * 0.02, gh * 0.98, gw * 0.55, gh * 0.30, 0.16)
        gimg = Image.new("RGB", (gw, gh))
        ga = np.zeros((gh, gw, 3), dtype=np.float32)
        c1 = np.array(color, dtype=np.float32)
        c2 = np.array(ORANGE, dtype=np.float32)
        for i in range(3):
            ga[:, :, i] = a * (c1[i] * 0.75 + c2[i] * 0.25 * (xx / gw)) * 0.55
        g = Image.fromarray(np.clip(ga, 0, 255).astype(np.uint8), "RGB").resize((W * S, H * S), Image.BICUBIC)
        arr = np.clip(np.asarray(base).astype(np.float32) + np.asarray(g).astype(np.float32), 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGB")

    def _chrome(self):
        # top hairline
        self.d.line([(64 * S, 44 * S), ((W - 64) * S, 44 * S)], fill=(255, 255, 255, 14), width=S)
        self.t(64, 20, "OAK-D WIFI  /  SETUP DOC", 15, FAINT, weight="Medium", mono=True)
        self.t(W - 64, 20, "DEC 2026  ·  macOS", 15, FAINT, weight="Regular", mono=True, anchor="ra")

    # ---- primitives (logical px) ----
    def t(self, x, y, s, size, color=TEXT, weight="Regular", mono=False, anchor="la"):
        f = F(size, weight, mono)
        self.d.text((x * S, y * S), s, font=f, fill=color, anchor=anchor)

    def tw(self, s, size, weight="Regular", mono=False):
        return self.d.textlength(s, font=F(size, weight, mono)) / S

    def kicker(self, text, color=CYAN):
        self.t(64, 80, text.upper(), 19, color, weight="Bold", mono=True)

    def title(self, lines, size=68, y=120, color=TEXT, weight="Bold", lh=1.12):
        for i, ln in enumerate(lines):
            self.t(64, y + i * size * lh, ln, size, color, weight=weight)

    def para(self, x, y, w, text, size=27, color=MUTED, weight="Regular", lh=1.42):
        f = F(size, weight)
        out = []
        for raw in text.split("\n"):
            words = raw.split()
            cur = ""
            for wd in words:
                cand = (cur + " " + wd).strip()
                if self.d.textlength(cand, font=f) / S <= w or not cur:
                    cur = cand
                else:
                    out.append(cur)
                    cur = wd
            out.append(cur)
        step = size * lh
        for i, ln in enumerate(out):
            self.t(x, y + i * step, ln, size, color, weight)
        return y + len(out) * step

    def pill(self, x, y, text, size=20, fg=CYAN, bg=None, border=None, padx=16, pady=9, mono=True, weight="Bold"):
        f = F(size, weight, mono)
        w = self.d.textlength(text, font=f) / S + padx * 2
        h = size * 1.25 + pady * 2
        bg = bg or (fg[0] // 10 + 12, fg[1] // 10 + 16, fg[2] // 10 + 22, 255)
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=14 * S,
                                 fill=bg, outline=border or (fg[0], fg[1], fg[2], 90), width=S)
        self.t(x + padx, y + h / 2 - 1, text, size, fg, weight=weight, mono=mono, anchor="lm")
        return x + w, h

    def code(self, x, y, w, lines, size=21, label=None, lh=1.55, pad=22, bg=(10, 15, 24, 245), border=BORDER):
        f = F(size, "Regular", True)
        line_h = size * lh
        top = y
        if label:
            self.t(x + 2, y, label.upper(), 15, FAINT, weight="Bold", mono=True)
            y += 28
        # wrap long lines
        rendered = []
        for item in lines:
            if isinstance(item, tuple):
                txt, col = item
            else:
                txt, col = item, TEXT
            if not txt:
                rendered.append(("", col))
                continue
            maxw = w - pad * 2
            parts, cur = [], ""
            for ch in txt:
                if self.d.textlength(cur + ch, font=f) / S <= maxw:
                    cur += ch
                else:
                    parts.append(cur)
                    cur = ch
            parts.append(cur)
            for p in parts:
                rendered.append((p, col))
        h = len(rendered) * line_h + pad * 2
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=18 * S, fill=bg,
                                 outline=(border[0], border[1], border[2], 255), width=S)
        yy = y + pad
        for p, col in rendered:
            self.t(x + pad, yy, p, size, col, "Regular", True)
            yy += line_h
        return y + h

    def rows(self, x, y, w, rows, size=25, kw=190, gap=20, lh=1.45):
        """rows: list of (label, value[, color])"""
        for r in rows:
            label, value = r[0], r[1]
            col = r[2] if len(r) > 2 else TEXT
            self.t(x, y + 4, label.upper(), 16, FAINT, weight="Bold", mono=True)
            yy = self.para(x + kw, y, w - kw, value, size=size, color=col, lh=lh)
            self.d.line([(x * S, (yy - gap * 0.45) * S), ((x + w) * S, (yy - gap * 0.45) * S)], fill=(255, 255, 255, 16), width=S)
            y = yy + gap * 0.4
        return y

    def image(self, x, y, w, h, path, mode="cover", radius=22, border=True):
        im = Image.open(path).convert("RGB")
        tw, th = int(w * S), int(h * S)
        iw, ih = im.size
        if mode == "cover":
            sc = max(tw / iw, th / ih)
            nw, nh = int(iw * sc + 0.5), int(ih * sc + 0.5)
            im2 = im.resize((nw, nh), Image.LANCZOS)
            l, t = (nw - tw) // 2, (nh - th) // 2
            im2 = im2.crop((l, t, l + tw, t + th))
        else:
            sc = min(tw / iw, th / ih)
            nw, nh = int(iw * sc + 0.5), int(ih * sc + 0.5)
            im2 = Image.new("RGB", (tw, th), (9, 13, 20))
            r = im.resize((nw, nh), Image.LANCZOS)
            im2.paste(r, ((tw - nw) // 2, (th - nh) // 2))
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw, th], radius=int(radius * S), fill=255)
        self.img.paste(im2, (int(x * S), int(y * S)), mask)
        if border:
            self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=int(radius * S),
                                     outline=(255, 255, 255, 36), width=S)

    def box(self, x, y, w, h, lines, color=CYAN, size=21):
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=16 * S,
                                 fill=(16, 23, 34, 255), outline=(color[0], color[1], color[2], 120), width=int(1.5 * S))
        n = len(lines)
        lh = size * 1.35
        y0 = y + h / 2 - (n - 1) * lh / 2
        for i, (s, wt, col) in enumerate(lines):
            self.t(x + w / 2, y0 + i * lh, s, size if i == 0 else size - 3, col, weight=wt, mono=(i > 0),
                   anchor="mm")

    def arrow(self, x1, y1, x2, y2, color=FAINT, label=None, width=2):
        self.d.line([(x1 * S, y1 * S), (x2 * S, y2 * S)], fill=color, width=int(width * S))
        # arrowhead
        ang = np.arctan2(y2 - y1, x2 - x1)
        L = 11
        for da in (2.6, -2.6):
            self.d.line([(x2 * S, y2 * S), ((x2 + L * np.cos(ang + da)) * S, (y2 + L * np.sin(ang + da)) * S)],
                        fill=color, width=int(width * S))
        if label:
            self.t((x1 + x2) / 2, (y1 + y2) / 2 - 16, label, 14, MUTED, mono=True, anchor="mm")

    def callout(self, y, label, text, color=CYAN, h=104):
        self.d.rounded_rectangle([64 * S, y * S, 1016 * S, (y + h) * S], radius=18 * S,
                                 fill=(16, 23, 34, 255), outline=(color[0], color[1], color[2], 90), width=S)
        self.d.rounded_rectangle([64 * S, (y + 16) * S, 70 * S, (y + h - 16) * S], radius=3 * S, fill=color)
        self.t(92, y + 16, label.upper(), 15, color, weight="Bold", mono=True)
        self.para(92, y + 42, 892, text, size=23, color=TEXT)

    def footer(self):
        self.d.line([(64 * S, (H - 58) * S), ((W - 64) * S, (H - 58) * S)], fill=(255, 255, 255, 16), width=S)
        self.t(64, H - 42, "DM1098OAKD_WIFI  ·  Myriad X (RVC2) + ESP32-WROOM-32D", 15, FAINT, mono=True)
        self.t(W - 64, H - 42, f"{self.idx:02d} / {self.total:02d}", 15, MUTED, weight="Bold", mono=True, anchor="ra")

    def save(self, name):
        final = self.img.resize((W, H), Image.LANCZOS)
        p = os.path.join(OUT, name)
        final.save(p, optimize=True)
        print("saved", p)
        return p


# ----------------------------------------------------------------------------- 01 cover
def card01():
    c = Card(1)
    c.kicker("Hardware log  ·  21 Dec 2026", CYAN)
    c.title(["OAK-D WiFi:", "depth over USB,", "video over WiFi."], size=86, y=122, lh=1.06)
    c.para(64, 424, 940, "Bringing a DM1098OAKD_WIFI (OAK-D-IoT-75) to life on macOS — "
                         "Myriad X stereo depth, a blank ESP32, and a live MJPEG feed in Safari.", size=28, color=MUTED)
    y_img = 588
    c.image(64, y_img, 480, 270, f"{ASSETS}/hardware_photo.jpg", radius=20)
    c.image(572, y_img, 444, 270, f"{ASSETS}/dashboard.png", radius=20, mode="contain")
    c.t(64, y_img + 284, "THE BOARD  ·  DM1098OAKD_WIFI  ·  ESP32-WROOM-32D", 15, FAINT, mono=True)
    c.t(572, y_img + 284, "LIVE DASHBOARD  ·  ESP32 RGB  ·  MAC DEPTH", 15, FAINT, mono=True)

    chips = [("MJPEG 1920×1080", CYAN), ("~1.5 fps over SPI", AMBER), ("2.4 GHz Wi-Fi", GREEN)]
    x = 64
    for text, col in chips:
        x2, _ = c.pill(x, 940, text, size=21, fg=col)
        x = x2 + 14

    c.para(64, 1030, 940, "One board, two computers: the Myriad X runs DepthAI and encodes frames, "
                          "the ESP32-WROOM-32D carries them over 802.11 b/g/n as an HTTP MJPEG stream.", size=26)
    c.d.rounded_rectangle([64 * S, 1150 * S, (W - 64) * S, 1252 * S], radius=18 * S,
                          fill=(16, 23, 34, 255), outline=(33, 45, 62, 255), width=S)
    c.t(90, 1177, "8 CARDS  ·  FULL SETUP NOTES, NUMBERS AND COMMANDS", 20, TEXT, weight="Bold", mono=True)
    c.t(90, 1210, "DepthAI 3.13  ·  ESP-IDF 4.4.8  ·  depthai 2.15.3 (Rosetta)  ·  MJPEG over 2.4 GHz", 17, MUTED, mono=True)
    c.footer()
    c.save("x_post_01_cover.png")


# ----------------------------------------------------------------------------- 02 hardware
def card02():
    c = Card(2, glow=GREEN)
    c.kicker("01 · Hardware", GREEN)
    c.title(["What's on the board"], size=66)
    c.para(64, 205, 940, "Product string DM1098OAKD_WIFI — the OAK-D WiFi carrier for the OAK-D-IoT-75. "
                         "Two processors, two USB ports, three cameras.", size=27)
    y = 300
    rows = [
        ("Board", "DM1098OAKD_WIFI  (OAK-D WiFi / OAK-D-IoT-75 carrier)"),
        ("VPU", "Movidius Myriad X (RVC2)  ·  USB-C 3.1 Gen1, SuperSpeed 5 Gbps"),
        ("Colour", "CAM_A  ·  Sony IMX378 12 MP, rolling shutter, autofocus"),
        ("Stereo", "CAM_B + CAM_C  ·  2× OmniVision OV9282 mono, global shutter"),
        ("Wireless", "ESP32-WROOM-32D  ·  2.4 GHz 802.11 b/g/n  ·  SPI/QSPI to the Myriad X"),
        ("Debug", "micro-USB  →  ESP32 UART bridge (/dev/cu.usbserial-150 on macOS)"),
    ]
    y = c.rows(64, y, 952, rows, size=25, kw=150, gap=22)
    # simple diagram
    y += 8
    c.t(64, y, "HOW THE PIECES TALK", 15, FAINT, weight="Bold", mono=True)
    by = y + 34
    c.box(64, by, 240, 96, [("Cameras ×3", "Bold", TEXT), ("IMX378 + 2× OV9282", "Regular", MUTED)], CYAN)
    c.box(384, by, 220, 96, [("Myriad X", "Bold", TEXT), ("DepthAI pipeline", "Regular", MUTED)], CYAN)
    c.box(690, by, 326, 96, [("ESP32-WROOM-32D", "Bold", TEXT), ("HTTP MJPEG server", "Regular", MUTED)], GREEN)
    c.arrow(308, by + 48, 380, by + 48, MUTED, "MIPI")
    c.arrow(608, by + 48, 686, by + 48, AMBER, "SPI")
    c.para(64, by + 122, 952, "The ESP32 is a blank-slate Wi-Fi modem: it does not see DepthAI streams by itself — "
                              "firmware on it pulls frames from the Myriad X over SPI and serves them as MJPEG.", size=25)
    # facts chips
    cx = 64
    for text, col in [("Myriad X · X_LINK_MYRIAD_X", CYAN), ("MXID 14442C10E1B25ED700", MUTED), ("USB SuperSpeed", GREEN)]:
        cx2, _ = c.pill(cx, 1000, text, size=19, fg=col)
        cx = cx2 + 12
    c.callout(1086, "Bottom line", "Myriad X does vision, depth and MJPEG encode. The ESP32 is only the 2.4 GHz Wi-Fi + HTTP bridge to the network.", GREEN)
    c.footer()
    c.save("x_post_02_hardware.png")


# ----------------------------------------------------------------------------- 03 depth
def card03():
    c = Card(3, glow=CYAN)
    c.kicker("02 · Depth over USB", CYAN)
    c.title(["Depth works out of the box"], size=62)
    c.para(64, 200, 940, "DepthAI 3.13 (Python 3.12 venv) opens the device and the new node API gives stereo depth directly — "
                         "no ESP32 involved.", size=26)
    # image right/left: depth
    c.image(64, 300, 520, 330, f"{ASSETS}/depth_vis.png", radius=20)
    # stats to the right
    sx = 620
    stats = [("30.0", "fps measured (stereo + RGB)"),
             ("320×200", "depth out · req. 640×400"),
             ("uint16", "millimetres, 0 = no match"),
             ("640×400", "rectified left view")]
    yy = 306
    for val, lab in stats:
        c.t(sx, yy, val, 34, CYAN if val != "uint16" else GREEN, weight="Bold")
        c.t(sx, yy + 44, lab, 18, MUTED)
        yy += 82
    code = [
        "pipeline = dai.Pipeline()",
        "stereo = pipeline.create(dai.node.StereoDepth).build(",
        "    autoCreateCameras=True,",
        "    presetMode=dai.node.StereoDepth.PresetMode.HIGH_DETAIL,",
        "    size=(640, 400), fps=30)",
        "stereo.setLeftRightCheck(True)",
        "stereo.setSubpixel(True)",
        "q = stereo.depth.createOutputQueue(blocking=True)",
    ]
    cols = [TEXT, TEXT, CYAN, CYAN, CYAN, GREEN, GREEN, AMBER]
    yb = c.code(64, 676, 952, list(zip(code, cols)), size=21, label="DepthAI 3 · python")
    c.para(64, yb + 26, 952, "Same pipeline feeds two viewers: a 3-window live preview (RGB, depth, rectified left) and a "
                             "one-shot snapshot script that writes 16-bit PNGs in millimetres. Measured on the scene above: "
                             f"{25.2:.1f}% of pixels valid, median 2075 mm, 30 fps.", size=25)
    c.callout(1160, "Two outputs", "Live preview for tuning, 16-bit millimetre PNGs (raw, colourised, rectified left) for everything else.", CYAN)
    c.footer()
    c.save("x_post_03_depth.png")


# ----------------------------------------------------------------------------- 04 esp32
def card04():
    c = Card(4, glow=AMBER)
    c.kicker("03 · ESP32 bring-up", AMBER)
    c.title(["The Wi-Fi chip shipped blank"], size=60)
    c.para(64, 198, 940, "The micro-USB port is a UART bridge straight to the ESP32. First open showed a boot loop — "
                         "no app in flash.", size=26)
    yb = c.code(64, 292, 952, [
        ("rst:0x10 (RTCWDT_RTC_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)", MUTED),
        ("flash read err, 1000", RED),
        ("ets_main.c 371", MUTED),
    ], size=20, label="serial 115200 · /dev/cu.usbserial-150")
    y = yb + 34
    steps = [
        ("01", "Toolchain", "ESP-IDF v4.4.8 + xtensa-esp32-elf. Brew cmake 4 breaks IDF 4.4 → pip cmake 3.31.6 + ninja."),
        ("02", "Project", "git clone luxonis/esp32-spi-message-demo (archived) with submodules: depthai-spi-api."),
        ("03", "Two-line patch", "-std=gnu++14 added to the depthai-spi-api and main components; IDF 4.4 defaults to gnu++11 and nop headers need C++14."),
        ("04", "WiFi + flash", "SSID/password in sdkconfig.defaults → idf.py -p /dev/cu.usbserial-150 flash."),
    ]
    for num, head, body in steps:
        c.t(64, y, num, 24, AMBER, weight="Bold", mono=True)
        c.t(122, y, head, 27, TEXT, weight="Bold")
        yy = c.para(122, y + 38, 890, body, size=23, color=MUTED)
        y = yy + 26
    yb2 = c.code(64, y - 4, 952, [
        ("Wrote 976560 bytes (573844 compressed) at 0x00010000 in 15.3 s", TEXT),
        ("Hash of data verified.", GREEN),
        ("Hard resetting via RTS pin...", TEXT),
    ], size=20, label="idf.py flash · output")
    c.para(64, yb2 + 22, 952, "Flash is 4 MB but the image header says 2 MB — harmless warning from the ESP32 bootloader.", size=22, color=FAINT)
    c.callout(1150, "After flash", "ESP32 boots on its own, joins Wi-Fi in ~8 s, prints its IP on the UART and starts the HTTP server.", AMBER)
    c.footer()
    c.save("x_post_04_esp32.png")


# ----------------------------------------------------------------------------- 05 wifi
def card05():
    c = Card(5, glow=GREEN)
    c.kicker("04 · Wi-Fi join", GREEN)
    c.title(["2.4 GHz only, WPA2, DHCP"], size=62)
    c.para(64, 198, 940, "Flashed firmware joins your router as a client station (not an AP) and prints its IP on the UART.", size=26)
    yb = c.code(64, 290, 952, [
        ("I (8403) wifi:connected with notUse, aid = 2, channel 4, 40U", TEXT),
        ("I (8403) wifi:security: WPA2-PSK, phy: bgn, rssi: -48", GREEN),
        ("I (9913) esp_netif_handlers: sta ip: 192.168.68.60, mask: 255.255.252.0", CYAN),
        ("I (9923) example_connect: - IPv4 address: 192.168.68.60", CYAN),
    ], size=20, label="serial monitor · example_connect")
    y = yb + 40
    cards = [("SSID", "notUse", "2.4 GHz · WPA2-PSK", GREEN),
             ("IPv4", "192.168.68.60", "DHCP · gw 192.168.68.1", CYAN),
             ("UART", "115200", "IP is logged on every reconnect", AMBER)]
    cw = (952 - 2 * 20) // 3
    for i, (lab, val, sub, col) in enumerate(cards):
        x = 64 + i * (cw + 20)
        c.d.rounded_rectangle([x * S, y * S, (x + cw) * S, (y + 196) * S], radius=18 * S, fill=(16, 23, 34, 255),
                              outline=(col[0], col[1], col[2], 70), width=S)
        c.t(x + 24, y + 22, lab, 16, FAINT, weight="Bold", mono=True)
        c.t(x + 24, y + 58, val, 38 if len(val) < 14 else 31, col, weight="Bold")
        c.t(x + 24, y + 132, sub, 19, (175, 187, 204))
    y += 236
    c.para(64, y, 952, "Reach it from the Mac:", size=23, color=MUTED)
    c.code(64, y + 40, 952, [
        ("$ curl -s http://192.168.68.60/ -o stream.mjpg", GREEN),
        ("HTTP/1.1 200 · multipart/x-mixed-replace; boundary=--jpgboundary", TEXT),
    ], size=20)
    c.para(64, y + 190, 952, "Caveats: the ESP32-WROOM-32D is 2.4 GHz only (a 5 GHz-only SSID won't associate), and the "
                             "DHCP lease can change — re-read the IP from the serial log at 115200.", size=24)
    c.callout(1140, "Why 2.4 GHz", "The ESP32-WROOM-32D radio is 802.11 b/g/n on 2.4 GHz only — 5 GHz networks are invisible to it.", GREEN)
    c.footer()
    c.save("x_post_05_wifi.png")


# ----------------------------------------------------------------------------- 06 end to end
def card06():
    c = Card(6, glow=CYAN)
    c.kicker("05 · End-to-end stream", CYAN)
    c.title(["Sensor → Myriad X → SPI → Wi-Fi → Safari"], size=47)
    c.para(64, 188, 940, "The host Python feeder runs the DepthAI pipeline over USB-C and pushes MJPEG frames to the ESP32 over SPI; "
                         "the ESP32 serves them on port 80.", size=25)
    # diagram
    y = 290
    c.d.rounded_rectangle([64 * S, y * S, 1016 * S, (y + 110) * S], radius=18 * S, fill=(14, 27, 38, 255),
                          outline=(56, 189, 248, 70), width=S)
    c.t(86, y + 16, "MAC · USB-C  ·  DepthAI 2.15.3 (x86_64 under Rosetta)  ·  main.py", 16, CYAN, weight="Bold", mono=True)
    c.box(86, y + 46, 260, 48, [("IMX378 1080p", "Bold", TEXT)], CYAN, 18)
    c.box(410, y + 46, 250, 48, [("VideoEncoder MJPEG", "Bold", TEXT)], CYAN, 18)
    c.box(724, y + 46, 270, 48, [("SPIOut bus 0", "Bold", TEXT)], CYAN, 18)
    c.arrow(350, y + 70, 406, y + 70, MUTED)
    c.arrow(664, y + 70, 720, y + 70, MUTED)
    y2 = y + 142
    c.box(64, y2, 260, 86, [("Myriad X", "Bold", TEXT), ("encodes 1920×1080 JPEG", "Regular", MUTED)], CYAN)
    c.box(440, y2, 230, 86, [("ESP32-WROOM-32D", "Bold", TEXT), ("Wi-Fi station + HTTP", "Regular", MUTED)], GREEN)
    c.box(778, y2, 238, 86, [("Safari", "Bold", TEXT), ("http://192.168.68.60/", "Regular", MUTED)], AMBER)
    c.arrow(328, y2 + 43, 436, y2 + 43, AMBER, "SPI/QSPI", 2)
    c.arrow(674, y2 + 43, 774, y2 + 43, GREEN, "2.4 GHz", 2)
    # numbers
    y3 = y2 + 126
    c.t(64, y3, "MEASURED ON THIS DESK", 15, FAINT, weight="Bold", mono=True)
    y3 += 32
    stats = [("1920×1080", "JPEG per frame"), ("278–318 KB", "per frame"), ("~1.5 fps", "11–15 frames / 10 s"), ("~400 KB/s", "over 2.4 GHz")]
    cw = (952 - 3 * 16) // 4
    for i, (val, sub) in enumerate(stats):
        x = 64 + i * (cw + 16)
        c.d.rounded_rectangle([x * S, y3 * S, (x + cw) * S, (y3 + 104) * S], radius=16 * S, fill=(16, 23, 34, 255),
                              outline=(33, 45, 62, 255), width=S)
        c.t(x + 18, y3 + 16, val, 27, TEXT, weight="Bold")
        c.t(x + 18, y3 + 58, sub, 17, (175, 187, 204))
    y4 = y3 + 128
    c.image(64, y4, 460, 300, f"{ASSETS}/dashboard.png", radius=18, mode="contain")
    c.t(64, y4 + 310, "LIVE DASHBOARD  ·  RGB (ESP32)  +  DEPTH (MAC)", 14, FAINT, mono=True)
    tx = 552
    c.t(tx, y4, "WHAT THE STREAM LOOKS LIKE", 15, FAINT, weight="Bold", mono=True)
    lines = [
        ("--jpgboundary\\r\\n", GREEN),
        ("Content-type: image/jpeg\\r\\n", MUTED),
        ("Content-length: 279410\\r\\n\\r\\n", MUTED),
        ("<JPEG 1920×1080, SOI … EOI>", AMBER),
        ("--jpgboundary\\r\\n", GREEN),
        ("Content-type: image/jpeg\\r\\n", MUTED),
        ("Content-length: 278463\\r\\n\\r\\n", MUTED),
        ("<next frame …>", AMBER),
    ]
    c.code(tx, y4 + 28, 464, lines, size=17, lh=1.55)
    c.para(tx, y4 + 302, 464, "SPI is the bottleneck: keep main.py running.", size=21, color=MUTED)
    c.footer()
    c.save("x_post_06_end_to_end.png")


# ----------------------------------------------------------------------------- 07 gotchas
def card07():
    c = Card(7, glow=ORANGE)
    c.kicker("06 · Gotchas", ORANGE)
    c.title(["Things that cost time"], size=64)
    items = [
        ("Version pin", AMBER,
         "The 2021 ESP32 SPI library was built against depthai 2.15.3; 2.17 and 2.34 produced garbled framing. 2.15.3 has no arm64 wheel → x86_64 Python 3.9 venv under Rosetta."),
        ("Frozen docs", ORANGE,
         "Luxonis archived esp32-spi-message-demo (community support only) and current docs no longer list the OAK-D WiFi — the old toolchain has to be pinned."),
        ("Restart order", RED,
         "Restarting the host feeder while the ESP32 keeps reading SPI misaligns the stream framing. Reset the ESP32 (pulse RTS) with the feeder already running."),
        ("USB power", VIOLET,
         "1280×720 RGB plus depth alignment crashed the Myriad X once (XLink lost, device rebooted). 640×360 RGB was stable; use a powered hub if it recurs."),
        ("Orientation", CYAN,
         "On the desk the colour camera first came out rotated 180°, rotated back in software for display. Mount it right way up, or rotate."),
        ("Harmless warning", GREEN,
         "The ESP32 bootloader logs “Detected size(4096k) larger than the size in the binary image header(2048k)” — the image fits in 2 MB and flashes fine."),
    ]
    # pre-wrap bodies to measure and evenly fill 214..1258
    f = F(23)
    blocks, total_lines = [], 0
    for head, col, body in items:
        lines, cur = [], ""
        for wd in body.split():
            cand = (cur + " " + wd).strip()
            if c.d.textlength(cand, font=f) / S <= 872 or not cur:
                cur = cand
            else:
                lines.append(cur); cur = wd
        lines.append(cur)
        blocks.append((head, col, lines))
        total_lines += len(lines)
    line_h = 23 * 1.42
    head_h, pad_top, pad_bot, gap = 44, 20, 22, 14
    avail = 1256 - 214
    fixed = len(blocks) * (pad_top + pad_bot + head_h) + (len(blocks) - 1) * gap
    extra = max(0.0, (avail - fixed - total_lines * line_h) / len(blocks))
    y = 214
    for head, col, lines in blocks:
        bh = pad_top + pad_bot + head_h + len(lines) * line_h + extra
        c.d.rounded_rectangle([64 * S, y * S, 1016 * S, (y + bh) * S], radius=18 * S, fill=(16, 23, 34, 255),
                              outline=(col[0], col[1], col[2], 60), width=S)
        c.d.rounded_rectangle([64 * S, (y + 18) * S, 70 * S, (y + bh - 18) * S], radius=3 * S, fill=col)
        c.t(94, y + pad_top, head, 28, TEXT, weight="Bold")
        yy = y + pad_top + head_h
        for i, ln in enumerate(lines):
            c.t(94, yy + i * line_h, ln, 23, MUTED)
        y += bh + gap
    c.footer()
    c.save("x_post_07_gotchas.png")


def self_len(c, s, size):
    return c.tw(s, size)


# ----------------------------------------------------------------------------- 08 runbook
def card08():
    c = Card(8, glow=CYAN)
    c.kicker("07 · Runbook", CYAN)
    c.title(["Reproduce it"], size=68)
    c.para(64, 202, 940, "Everything lives under ~/oak-depth on this Mac. Three commands bring the stack up.", size=26)
    y = c.code(64, 276, 952, [
        ("# 1 · depth preview (DepthAI 3.13 · Python 3.12)", FAINT),
        ("~/.venvs/depthai/bin/python ~/oak-depth/oak_depth_live.py --rgb", GREEN),
        ("", TEXT),
        ("# 2 · WiFi feeder (depthai 2.15.3 · x86_64 Python under Rosetta)", FAINT),
        ("cd ~/oak-depth/esp32-spi-message-demo/mjpeg_streaming_wifi", TEXT),
        ("arch -x86_64 ~/.venvs/depthai215x86/bin/python main.py", GREEN),
        ("", TEXT),
        ("# 3 · watch it in Safari (after ESP32 joins the 2.4 GHz AP)", FAINT),
        ("open http://192.168.68.60/", GREEN),
    ], size=20, label="run · macOS")
    y2 = c.code(64, y + 24, 952, [
        ("# re-flash ESP32 (ESP-IDF 4.4.8 · cmake 3 in ~/oak-depth/bin)", FAINT),
        ("bash ~/oak-depth/reflash_esp32.sh", GREEN),
        ("#   = env -i … idf_run.sh 'idf.py -p /dev/cu.usbserial-150 flash'", FAINT),
    ], size=20, label="re-flash")
    y = y2 + 26
    c.t(64, y, "FILES", 15, FAINT, weight="Bold", mono=True)
    yr = c.rows(64, y + 28, 952, [
        ("Notes", "~/oak-depth/README.txt — full setup log, versions, commands"),
        ("Depth", "oak_depth_live.py · oak_depth_snapshot.py · ~/oak-depth/snapshots/"),
        ("WiFi", "mjpeg_streaming_wifi/main.py (feeder) + ESP-IDF project"),
        ("Docs", "doc/assets/ (RGB + depth) · doc/cards/ (these PNGs)"),
    ], size=21, kw=110, gap=12)
    c.callout(1146, "Keep in mind", "Depth preview and the Wi-Fi feeder share the USB-C device — run one at a time.", CYAN, h=100)
    c.footer()
    c.save("x_post_08_runbook.png")


if __name__ == "__main__":
    card01(); card02(); card03(); card04(); card05(); card06(); card07(); card08()
