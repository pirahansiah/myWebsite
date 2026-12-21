#!/usr/bin/env python3
"""Combined OAK-D WiFi feeder + depth web stream.

Pipeline (depthai 2.15.3 legacy API, must run under the x86_64 Rosetta venv):
  IMX378 -> VideoEncoder MJPEG -> SPIOut      (served by the ESP32 at http://192.168.68.60/)
  CAM_B/CAM_C (LEFT/RIGHT) -> StereoDepth -> XLinkOut      (colourised depth MJPEG served by this Mac on :8080)

URLs on the Mac (LAN):  http://<mac-ip>:8080/  dashboard (RGB + depth)
                        http://<mac-ip>:8080/depth  depth MJPEG
                        http://<mac-ip>:8080/snapshot.jpg
"""
import argparse, io, json, os, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

import cv2
import numpy as np
import depthai as dai

AP = argparse.ArgumentParser()
AP.add_argument("--port", type=int, default=8080)
AP.add_argument("--rgb-url", default="http://192.168.68.60/")
AP.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270])
AP.add_argument("--lo", type=float, default=300.0)
AP.add_argument("--hi", type=float, default=5000.0)
AP.add_argument("--spi", action="store_true", default=True)
AP.add_argument("--no-spi", dest="spi", action="store_false", help="depth server only (do not feed the ESP32)")
AP.add_argument("--snapdir", default=os.path.expanduser("~/oak-depth/snapshots"))
ARGS = AP.parse_args()

VENC_W, VENC_H = 1920, 1080
DEPTH_W, DEPTH_H = 640, 400

FRAME = {"jpeg": None, "seq": 0, "ts": 0.0, "center": 0, "fps": 0.0, "temp_c": None}
LOCK = threading.Lock()


def rot(img):
    if ARGS.rotate == 90:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    if ARGS.rotate == 180:
        return cv2.rotate(img, cv2.ROTATE_180)
    if ARGS.rotate == 270:
        return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return img


def colorize(depth16):
    d = depth16.astype(np.float32)
    norm = np.clip((d - ARGS.lo) / (ARGS.hi - ARGS.lo), 0, 1)
    vis = cv2.applyColorMap((norm * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
    vis[depth16 == 0] = (0, 0, 0)
    h, w = vis.shape[:2]
    c = int(depth16[h // 2, w // 2])
    cv2.drawMarker(vis, (w // 2, h // 2), (255, 255, 255), cv2.MARKER_CROSS, 18, 1)
    valid = int(np.count_nonzero(depth16))
    cv2.putText(vis, f"center {c} mm   valid {100.0 * valid / depth16.size:.0f}%", (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    return rot(vis), c


def build_pipeline(with_spi=True):
    p = dai.Pipeline()
    if with_spi:
        cam = p.createColorCamera()
        cam.setPreviewSize(300, 300)
        cam.setResolution(dai.ColorCameraProperties.SensorResolution.THE_1080_P)
        cam.setInterleaved(False)
        cam.setColorOrder(dai.ColorCameraProperties.ColorOrder.BGR)
        enc = p.createVideoEncoder()
        enc.setDefaultProfilePreset(VENC_W, VENC_H, 30, dai.VideoEncoderProperties.Profile.MJPEG)
        spi = p.createSPIOut()
        spi.setStreamName("spipreview")
        spi.setBusId(0)
        cam.video.link(enc.input)
        enc.bitstream.link(spi.input)
        spi.input.setBlocking(False)
        spi.input.setQueueSize(1)

    ml = p.createMonoCamera()
    ml.setBoardSocket(dai.CameraBoardSocket.LEFT)
    ml.setResolution(dai.MonoCameraProperties.SensorResolution.THE_400_P)
    ml.setFps(30)
    mr = p.createMonoCamera()
    mr.setBoardSocket(dai.CameraBoardSocket.RIGHT)
    mr.setResolution(dai.MonoCameraProperties.SensorResolution.THE_400_P)
    mr.setFps(30)
    st = p.createStereoDepth()
    st.setDefaultProfilePreset(dai.node.StereoDepth.PresetMode.HIGH_ACCURACY)
    st.setLeftRightCheck(True)
    st.setSubpixel(True)
    st.setOutputDepth(True)
    ml.out.link(st.left)
    mr.out.link(st.right)
    xo = p.createXLinkOut()
    xo.setStreamName("depth")
    st.depth.link(xo.input)
    return p


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>OAK-D WiFi · RGB + Depth</title>
<style>
 body{margin:0;background:#0a0d12;color:#e8eef7;font:14px -apple-system,Helvetica,Arial,sans-serif}
 header{padding:14px 20px;border-bottom:1px solid #1f2a3a;display:flex;justify-content:space-between}
 h1{font-size:18px;margin:0;font-weight:600} .m{color:#8fa0b5;font-family:Menlo,monospace;font-size:12px;padding-top:3px}
 .grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:14px}
 .card{background:#101721;border:1px solid #1f2a3a;border-radius:10px;overflow:hidden}
 .card h2{margin:0;padding:8px 12px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#7fd4f5;font-family:Menlo,monospace;font-weight:600}
 .card img{width:100%;display:block;background:#000}
 .card small{display:block;padding:8px 12px;color:#8fa0b5;font-family:Menlo,monospace}
</style></head><body>
<header><h1>OAK-D WiFi · RGB + Depth</h1><div class="m">ESP32 :80 MJPEG&nbsp;&nbsp;|&nbsp;&nbsp;Mac :8080 depth</div></header>
<div class="grid">
 <div class="card"><h2>RGB · ESP32 Wi-Fi MJPEG 1920×1080</h2><img src="__RGB__" alt="OAK-D WiFi RGB MJPEG"><small>served by the ESP32-WROOM-32D at __RGB__</small></div>
 <div class="card"><h2>Depth · colourised 640×400 (300–5000 mm, Turbo)</h2><img src="/depth" alt="OAK-D stereo depth MJPEG"><small>stereo depth over USB, served by the Mac on :8080</small></div>
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            body = PAGE.replace("__RGB__", ARGS.rgb_url).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/snapshot.jpg":
            with LOCK:
                jpg = FRAME["jpeg"]
            if jpg is None:
                self.send_response(503); self.send_header("Content-Length", "0"); self.end_headers(); return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(jpg)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(jpg)
            return
        if path == "/depth":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=--jpgboundary")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            last = -1
            try:
                while True:
                    with LOCK:
                        jpg, seq = FRAME["jpeg"], FRAME["seq"]
                    if jpg is not None and seq != last:
                        last = seq
                        hdr = (f"--jpgboundary\r\nContent-type: image/jpeg\r\nContent-length: {len(jpg)}\r\n\r\n").encode()
                        self.wfile.write(hdr + jpg + b"\r\n")
                        self.wfile.flush()
                    else:
                        time.sleep(0.008)
            except (BrokenPipeError, ConnectionResetError, OSError):
                return
        if path == "/stats":
            with LOCK:
                body = json.dumps({k: v for k, v in FRAME.items() if k != "jpeg"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers()


def main():
    srv = ThreadingHTTPServer(("0.0.0.0", ARGS.port), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"HTTP dashboard on http://0.0.0.0:{ARGS.port}/  (depth at /depth)", flush=True)

    pipeline = build_pipeline(ARGS.spi)
    print("starting pipeline (SPI feeder=%s)" % ARGS.spi, flush=True)
    with dai.Device(pipeline) as dev:
        q = dev.getOutputQueue("depth", maxSize=4, blocking=True)
        t0, n = time.time(), 0
        count = 0
        while True:
            frame = q.get()
            h, w = frame.getHeight(), frame.getWidth()
            arr = frame.getFrame()
            if isinstance(arr, np.ndarray) and arr.ndim == 1:
                arr = arr.reshape(h, w)
            depth16 = np.array(arr, dtype=np.uint16)
            vis, center = colorize(depth16)
            ok, buf = cv2.imencode(".jpg", vis, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
            if not ok:
                continue
            n += 1
            count += 1
            if time.time() - t0 >= 1.0:
                FRAME["fps"] = round(n / (time.time() - t0), 1)
                t0, n = time.time(), 0
            with LOCK:
                FRAME.update(jpeg=buf.tobytes(), seq=count, ts=time.time(), center=center)
            if count % 30 == 0:
                try:
                    FRAME["temp_c"] = round(float(dev.getChipTemperature().average), 1)
                except Exception:
                    pass
                print(f"depth frames {count}  fps {FRAME['fps']}  center {center} mm  temp {FRAME['temp_c']} C", flush=True)


if __name__ == "__main__":
    main()
