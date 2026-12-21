#!/usr/bin/env python3
"""Live depth preview for the OAK-D WIFI (DepthAI 3.x).

Keys in the window: q / Esc = quit, s = save snapshot, r = cycle colour range.
"""
import argparse, os, time
import numpy as np
import cv2
import depthai as dai

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.expanduser("~/oak-depth/snapshots"))
ap.add_argument("--preset", default="HIGH_DETAIL")
ap.add_argument("--size", default="640x400")
ap.add_argument("--rgb", action="store_true", help="also stream CAM_A colour (heavier on USB power)")
ap.add_argument("--max-frames", type=int, default=0, help="auto-quit after N frames (0 = run until q)")
ap.add_argument("--rotate", type=int, default=180, choices=[0, 90, 180, 270], help="rotate display 180 when the board sits upside-down on the desk")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
W, H = (int(v) for v in args.size.lower().split("x"))

pipeline = dai.Pipeline()
stereo = pipeline.create(dai.node.StereoDepth).build(
    autoCreateCameras=True,
    presetMode=getattr(dai.node.StereoDepth.PresetMode, args.preset),
    size=(W, H),
    fps=30,
)
stereo.setLeftRightCheck(True)
stereo.setSubpixel(True)

q_depth = stereo.depth.createOutputQueue(maxSize=4, blocking=True)
q_left = stereo.rectifiedLeft.createOutputQueue(maxSize=4, blocking=True)
q_rgb = None
if args.rgb:
    camA = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
    rgbOut = camA.requestOutput((640, 360), dai.ImgFrame.Type.BGR888p)
    q_rgb = rgbOut.createOutputQueue(maxSize=4, blocking=True)

RANGES = [(300, 5000), (300, 2500), (300, 10000), (100, 2000)]
rng_i = 0
windows_ready = False
ts = time.time()
frames = 0
total = 0
fps = 0.0

def rot(img):
    if args.rotate == 180:
        return cv2.rotate(img, cv2.ROTATE_180)
    if args.rotate == 90:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    if args.rotate == 270:
        return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return img


pipeline.start()
try:
    while True:
        depth_img = q_depth.get()
        depth = rot(depth_img.getCvFrame())
        left = rot(q_left.get().getCvFrame())
        rgb = rot(q_rgb.get().getCvFrame()) if q_rgb is not None else None
        frames += 1
        total += 1
        if time.time() - ts >= 1.0:
            fps, frames, ts = frames / (time.time() - ts), 0, time.time()

        lo, hi = RANGES[rng_i]
        norm = np.clip((depth.astype(np.float32) - lo) / (hi - lo), 0, 1)
        vis = cv2.applyColorMap((norm * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
        vis[depth == 0] = (0, 0, 0)
        h, w = depth.shape
        cd = int(depth[h // 2, w // 2])
        cv2.drawMarker(vis, (w // 2, h // 2), (255, 255, 255), cv2.MARKER_CROSS, 18, 1)
        cv2.putText(vis, f"center {cd} mm  {int(lo)}-{int(hi)} mm  {fps:.1f} fps", (10, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        if not windows_ready:
            cv2.namedWindow("OAK depth (mm, Turbo)", cv2.WINDOW_AUTOSIZE)
            cv2.namedWindow("OAK left rectified", cv2.WINDOW_AUTOSIZE)
            if rgb is not None:
                cv2.namedWindow("OAK RGB", cv2.WINDOW_AUTOSIZE)
            cv2.moveWindow("OAK RGB", 40, 80)
            cv2.moveWindow("OAK depth (mm, Turbo)", 720, 80)
            cv2.moveWindow("OAK left rectified", 720, 500)
            for _n in ("OAK depth (mm, Turbo)", "OAK left rectified", "OAK RGB"):
                try:
                    cv2.setWindowProperty(_n, cv2.WND_PROP_TOPMOST, 1)
                except Exception:
                    pass
            windows_ready = True
        cv2.imshow("OAK depth (mm, Turbo)", vis)
        cv2.imshow("OAK left rectified", left)
        if rgb is not None:
            cv2.imshow("OAK RGB", rgb)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("r"):
            rng_i = (rng_i + 1) % len(RANGES)
        if key == ord("s"):
            now = time.strftime("%Y%m%d-%H%M%S")
            cv2.imwrite(os.path.join(args.out, f"depth_raw_{now}.png"), depth)
            cv2.imwrite(os.path.join(args.out, f"depth_vis_{now}.png"), vis)
            print("snapshot saved", now)
        if args.max_frames and total >= args.max_frames:
            break
finally:
    cv2.destroyAllWindows()
    pipeline.stop()
