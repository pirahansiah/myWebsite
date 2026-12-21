#!/usr/bin/env python3
"""Capture clean RGB + depth assets for the X post (DepthAI 3.13)."""
import os, time
import numpy as np
import cv2
import depthai as dai

OUT = os.path.expanduser("~/oak-depth/doc/assets")
os.makedirs(OUT, exist_ok=True)

pipeline = dai.Pipeline()
stereo = pipeline.create(dai.node.StereoDepth).build(
    autoCreateCameras=True,
    presetMode=dai.node.StereoDepth.PresetMode.HIGH_DETAIL,
    size=(640, 400),
    fps=30,
)
stereo.setLeftRightCheck(True)
stereo.setSubpixel(True)
camA = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
rgbOut = camA.requestOutput((640, 360), dai.ImgFrame.Type.BGR888p)

q_depth = stereo.depth.createOutputQueue(maxSize=4, blocking=True)
q_left = stereo.rectifiedLeft.createOutputQueue(maxSize=4, blocking=True)
q_rgb = rgbOut.createOutputQueue(maxSize=4, blocking=True)

pipeline.start()
try:
    for _ in range(80):
        d = q_depth.get().getCvFrame()
        l = q_left.get().getCvFrame()
        r = q_rgb.get().getCvFrame()
    t0 = time.time()
    for _ in range(30):
        d = q_depth.get().getCvFrame()
        l = q_left.get().getCvFrame()
        r = q_rgb.get().getCvFrame()
    fps = 30 / (time.time() - t0)
    raw = q_depth.tryGet()
    depth = q_depth.get().getCvFrame().copy()
    left = q_left.get().getCvFrame().copy()
    rgb = q_rgb.get().getCvFrame().copy()
finally:
    pipeline.stop()

rot = lambda im: cv2.rotate(im, cv2.ROTATE_180)
rgb = rot(rgb); left = rot(left); depth = rot(depth)

valid = depth[depth > 0]
stats = dict(fps=round(float(fps), 1), depth_shape=list(depth.shape),
             valid_pct=round(100 * valid.size / depth.size, 1),
             median_mm=int(np.median(valid)) if valid.size else 0,
             w=int(640), h=int(400))
print(stats)

cv2.imwrite(f"{OUT}/rgb.png", rgb)
cv2.imwrite(f"{OUT}/left.png", left)
lo, hi = 300.0, 5000.0
norm = np.clip((depth.astype(np.float32) - lo) / (hi - lo), 0, 1)
vis = cv2.applyColorMap((norm * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
vis[depth == 0] = (0, 0, 0)
cv2.imwrite(f"{OUT}/depth_vis_raw.png", vis)
cv2.imwrite(f"{OUT}/depth16.png", depth)
# combined: rgb on top, depth below (same width)
depth_big = cv2.resize(vis, (rgb.shape[1], int(vis.shape[0] * rgb.shape[1] / vis.shape[1])), interpolation=cv2.INTER_NEAREST)
combo = np.vstack([rgb, depth_big])
cv2.imwrite(f"{OUT}/combo.png", combo)
print("saved to", OUT)
