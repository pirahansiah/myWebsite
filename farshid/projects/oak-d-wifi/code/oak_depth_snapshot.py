#!/usr/bin/env python3
"""Grab a depth snapshot (+ colour + rectified left view) from the OAK-D WIFI."""
import argparse, os, time
import numpy as np
import cv2
import depthai as dai

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.expanduser("~/oak-depth/snapshots"))
ap.add_argument("--preset", default="HIGH_DETAIL")
ap.add_argument("--size", default="640x400")
ap.add_argument("--frames", type=int, default=90, help="frames to stream for auto-exposure warm-up")
ap.add_argument("--rgb", action="store_true", help="also stream CAM_A colour + align depth (heavier; can crash on weak USB power)")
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

rgbOut = None
if args.rgb:
    camA = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
    rgbOut = camA.requestOutput((1280, 720), dai.ImgFrame.Type.BGR888p)
    stereo.setDepthAlign(dai.CameraBoardSocket.CAM_A)

q_depth = stereo.depth.createOutputQueue(maxSize=4, blocking=True)
q_left = stereo.rectifiedLeft.createOutputQueue(maxSize=4, blocking=True)
q_rgb = rgbOut.createOutputQueue(maxSize=4, blocking=True) if rgbOut is not None else None

pipeline.start()
try:
    depth = left = rgb = None
    t0 = time.time()
    for i in range(args.frames):
        depth = q_depth.get().getCvFrame().copy()
        left = q_left.get().getCvFrame().copy()
        if q_rgb is not None:
            rgb = q_rgb.get().getCvFrame().copy()
    fps = args.frames / (time.time() - t0)
    print(f"streamed {args.frames} frames in {time.time()-t0:.1f}s (~{fps:.1f} fps)")
    print("frame shapes: depth", depth.shape, "left", left.shape, "rgb", None if rgb is None else rgb.shape)

    valid = depth[depth > 0]
    print(f"depth: valid={valid.size}/{depth.size} ({100*valid.size/depth.size:.1f}%) dtype={depth.dtype}")
    if valid.size:
        print(f"depth mm: min={valid.min()} p5={np.percentile(valid,5):.0f} median={np.median(valid):.0f} p95={np.percentile(valid,95):.0f} max={valid.max()}")
    h, w = depth.shape
    print(f"center depth: {int(depth[h//2, w//2])} mm")

    ts = time.strftime("%Y%m%d-%H%M%S")
    raw_path = os.path.join(args.out, f"depth_raw_{ts}.png")
    cv2.imwrite(raw_path, depth)  # 16-bit millimetres

    lo, hi = 300.0, 5000.0
    norm = np.clip((depth.astype(np.float32) - lo) / (hi - lo), 0, 1)
    vis = cv2.applyColorMap((norm * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
    vis[depth == 0] = (0, 0, 0)
    cd = int(depth[h // 2, w // 2])
    cv2.drawMarker(vis, (w // 2, h // 2), (255, 255, 255), cv2.MARKER_CROSS, 18, 1)
    cv2.putText(vis, f"center {cd} mm", (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.putText(vis, f"window {int(lo)}-{int(hi)} mm", (12, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    vis_path = os.path.join(args.out, f"depth_vis_{ts}.png")
    cv2.imwrite(vis_path, vis)

    left_path = os.path.join(args.out, f"left_rect_{ts}.png")
    cv2.imwrite(left_path, left)
    saved = [raw_path, vis_path, left_path]
    if rgb is not None:
        rgb_path = os.path.join(args.out, f"rgb_{ts}.png")
        cv2.imwrite(rgb_path, rgb)
        saved.append(rgb_path)
        hh = rgb.shape[0]
        vis2 = cv2.resize(vis, (int(vis.shape[1] * hh / vis.shape[0]), hh))
        combo_path = os.path.join(args.out, f"rgb_depth_{ts}.png")
        cv2.imwrite(combo_path, np.hstack([rgb, vis2]))
        saved.append(combo_path)
    for p in saved:
        print("saved:", p)
finally:
    pipeline.stop()
