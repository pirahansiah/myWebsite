#!/usr/bin/env python3
"""OAK-D Object Inspector — single-file ROS 2 + PyQt6 app for a Luxonis OAK-D.

What it does
------------
* Shows the two OAK-D streams in one dark window: full-resolution RGB and the
  aligned depth image (16UC1, millimetres).
* Drag a rectangle (or single-click) on either view to select an object.
* Extracts measurement data from the selection:
    - robust depth statistics (median, MAD, trimmed mean, percentiles, valid
      pixel ratio) plus a depth-cluster filter that drops the background,
    - 3-D geometry from the depth intrinsics: centroid, Euclidean distance,
      real-world extents, oriented bounding box (PCA) and yaw,
    - colour: mean/median RGB, HSV, CIELAB, k-means dominant colours with
      names, saturation/value stats, hue diversity,
    - selection geometry in pixels and normalised coordinates.
  Results are shown in the side panel, appended to objects.jsonl and an
  annotated crop PNG is saved for every selection.
* The object is tracked continuously by a multi-cue tracker (depth + HSV colour +
  SIFT + NCC + Kalman, see object_tracker.py) and the live distance follows it.
* Recording: H.264 RGB (rgb.mp4) + lossless FFV1 16-bit depth (depth.mkv)
  written through ffmpeg pipes, with per-frame ROS timestamps (frames.jsonl)
  and a session.json summary.

Usage
-----
    source /opt/ros/lyrical/setup.bash
    /usr/bin/python3 oak_object_inspector.py

Keys / mouse
    drag on RGB or depth view = select object      single click = quick box
    right-click               = clear selection    R = start/stop recording
    Q / Esc                   = quit

Options: --out DIR   --res fullres|1080p   --no-driver   --selftest
"""

import argparse
import datetime as _dt
import json
import math
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time

import cv2
import numpy as np
from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt

import rclpy
from rclpy.node import Node
from rclpy.qos import (qos_profile_sensor_data, QoSProfile, ReliabilityPolicy,
                       HistoryPolicy, DurabilityPolicy)
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from object_tracker import MultiCueTracker   # noqa: E402  shared depth+HSV+SIFT+NCC+Kalman tracker
from oak_driver_params import (stereo_block, params_yaml, usb_present,  # noqa: E402
                               driver_running, start_driver, stop_driver,
                               detect_oak_model, model_cfg)
from ros_track_publisher import RosTrackPublisher   # noqa: E402  ROS 2 publishing of tracked results

# --------------------------------------------------------------------------- #
# constants
# --------------------------------------------------------------------------- #
APP_TITLE = 'OAK-D OBJECT INSPECTOR'
ACCENT = '#2ee6a6'
MUTED = '#8b93a7'
BG = '#0d1014'
PANEL = '#12161d'
LINE = '#1e2632'

D_MIN_MM = 80.0        # nearer than this is treated as invalid
D_MAX_MM = 20000.0     # farther than this is treated as invalid
DEPTH_VIS_LO, DEPTH_VIS_HI = 0.2, 8.0         # metres for the display colour map
NOMINAL_REC_FPS = 30.0                        # container fps; real stamps in frames.jsonl
WORK_MAX_W = 1280                             # tracker working-resolution width (px)

SEL_COLOR = QtGui.QColor(46, 230, 166)
SEL_COLOR_DIM = QtGui.QColor(46, 230, 166, 90)


def _iso_now():
    return _dt.datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]


def _stamp_str():
    return _dt.datetime.now().strftime('%Y%m%d_%H%M%S')


def _rm(v, nd=4):
    """Round nested numbers for JSON friendliness."""
    if isinstance(v, float):
        return round(v, nd)
    if isinstance(v, (np.floating,)):
        return round(float(v), nd)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, dict):
        return {k: _rm(x, nd) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_rm(x, nd) for x in v]
    if isinstance(v, np.ndarray):
        return _rm(v.tolist(), nd)
    return v


# --------------------------------------------------------------------------- #
# colour helpers
# --------------------------------------------------------------------------- #
def _hsv_name(h_deg, s, v):
    """Friendly colour name from HSV (h 0..360, s/v 0..1)."""
    if v < 0.15:
        return 'black'
    if s < 0.12:
        if v >= 0.88:
            return 'white'
        if v >= 0.62:
            return 'light gray'
        if v >= 0.32:
            return 'gray'
        return 'dark gray'
    h = h_deg % 360.0
    if s >= 0.40 and v < 0.52 and (h < 45 or h >= 335):
        return 'brown'
    if h < 12 or h >= 345:
        name = 'pink' if (s < 0.55 and v > 0.78) else 'red'
    elif h < 24:
        name = 'orange'
    elif h < 42:
        name = 'yellow'
    elif h < 70:
        name = 'yellow-green'
    elif h < 160:
        name = 'green'
    elif h < 195:
        name = 'cyan'
    elif h < 260:
        name = 'blue'
    elif h < 290:
        name = 'purple'
    elif h < 335:
        name = 'magenta' if s > 0.35 else 'pink'
    else:
        name = 'red'
    if v < 0.35 and name not in ('yellow',):
        name = 'dark ' + name
    return name


def _rgb_to_hsv_name(rgb):
    hsv = cv2.cvtColor(np.uint8([[rgb]]).astype(np.uint8), cv2.COLOR_RGB2HSV)[0, 0].astype(np.float32)
    return _hsv_name(hsv[0] * 2.0, hsv[1] / 255.0, hsv[2] / 255.0)


def _dominant_colors(rgb_vals, k=3, max_samples=15000):
    """k-means dominant colours of an (N,3) float RGB pixel array."""
    n = rgb_vals.shape[0]
    if n < 30:
        return []
    sample = rgb_vals
    if n > max_samples:
        idx = np.random.default_rng(7).choice(n, max_samples, replace=False)
        sample = rgb_vals[idx]
    data = sample.astype(np.float32)
    kk = int(min(k, max(1, n // 30)))
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 24, 1.0)
    try:
        _, labels, centers = cv2.kmeans(data, kk, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    except cv2.error:
        return []
    counts = np.bincount(labels.ravel(), minlength=kk).astype(np.float64)
    ratios = counts / counts.sum()
    out = []
    for j in np.argsort(-ratios):
        c = np.clip(centers[j], 0, 255)
        rgb = [int(round(float(x))) for x in c]
        hsv = cv2.cvtColor(np.uint8([[rgb]]), cv2.COLOR_RGB2HSV)[0, 0].astype(np.float32)
        out.append({
            'rgb': rgb,
            'hex': '#%02x%02x%02x' % tuple(rgb),
            'name': _hsv_name(hsv[0] * 2.0, hsv[1] / 255.0, hsv[2] / 255.0),
            'pct': float(round(ratios[j] * 100.0, 1)),
        })
    return out


def colorize_depth(depth_mm, lo_m=DEPTH_VIS_LO, hi_m=DEPTH_VIS_HI):
    """uint16 mm depth -> BGR colour image (TURBO, invalid = black)."""
    d = depth_mm.astype(np.float32) / 1000.0
    invalid = (depth_mm == 0) | (depth_mm >= D_MAX_MM)
    s = np.clip((d - lo_m) / (hi_m - lo_m), 0.0, 1.0)
    img = cv2.applyColorMap((s * 255.0).astype(np.uint8), cv2.COLORMAP_TURBO)
    img[invalid] = (0, 0, 0)
    return img


# --------------------------------------------------------------------------- #
# measurement engine
# --------------------------------------------------------------------------- #
def analyze(rgb_bgr, depth_mm, Kd, rect_norm, meta=None, priormask=None):
    """Measure everything about the selected object.

    rgb_bgr   HxWx3 uint8 BGR image
    depth_mm  H'xW' uint16 depth, millimetres, aligned to the RGB frame
    Kd        dict(fx, fy, cx, cy) intrinsics in DEPTH pixel units
    rect_norm (x0, y0, x1, y1) normalized (0..1) on the RGB frame
    priormask optional bool H'xW' mask (e.g. the tracker's depth-band mask) that restricts the
              pixels considered valid — keeps the statistics on the tracked object even when the
              rectangle contains background at other depths.
    """
    meta = dict(meta or {})
    Hr, Wr = rgb_bgr.shape[:2]
    Hd, Wd = depth_mm.shape[:2]
    x0n, x1n = sorted((float(rect_norm[0]), float(rect_norm[2])))
    y0n, y1n = sorted((float(rect_norm[1]), float(rect_norm[3])))
    x0n, x1n = max(0.0, x0n), min(1.0, x1n)
    y0n, y1n = max(0.0, y0n), min(1.0, y1n)
    rx0, rx1 = int(round(x0n * Wr)), int(round(x1n * Wr))
    ry0, ry1 = int(round(y0n * Hr)), int(round(y1n * Hr))
    if rx1 - rx0 < 8 or ry1 - ry0 < 8:
        raise ValueError('selection too small')
    dx0, dx1 = max(0, int(math.floor(x0n * Wd))), min(Wd, int(math.ceil(x1n * Wd)))
    dy0, dy1 = max(0, int(math.floor(y0n * Hd))), min(Hd, int(math.ceil(y1n * Hd)))
    fx, fy, cx, cy = float(Kd['fx']), float(Kd['fy']), float(Kd['cx']), float(Kd['cy'])

    d_roi = depth_mm[dy0:dy1, dx0:dx1]
    d_f = d_roi.astype(np.float32)
    valid = (d_f > D_MIN_MM) & (d_f < D_MAX_MM)
    if priormask is not None:
        try:
            pm = priormask[dy0:dy1, dx0:dx1]
            if pm.shape == valid.shape:
                vp = valid & pm
                if int(vp.sum()) >= 30:          # keep the prior only if it still has data
                    valid = vp
        except Exception:
            pass
    n_total = int(d_roi.size)
    n_valid = int(valid.sum())
    if n_valid < 30:
        raise ValueError('not enough valid depth pixels in the selection')
    vals = d_f[valid]

    # robust stats over the whole selection
    p1, p5, p25, p50, p75, p95, p99 = (float(np.percentile(vals, q)) for q in (1, 5, 25, 50, 75, 95, 99))

    # background suppression: peak of the depth histogram, then a 4 % band.
    # While tracking, a z hint steers the peak search near the previous distance so
    # the cluster cannot hop to a background plane between frames.
    if vals.size >= 200:
        bins = np.arange(D_MIN_MM, D_MAX_MM + 25.0, 25.0)
        hist, edges = np.histogram(vals, bins=bins)
        k = int(np.argmax(hist))
        hint = meta.get('z_hint_mm')
        if hint:
            centers = 0.5 * (edges[:-1] + edges[1:])
            band = max(0.40 * float(hint), 200.0)
            near = np.abs(centers - float(hint)) <= band
            if bool(near.any()) and float(hist[near].max()) > 0:
                idx = np.where(near)[0]
                k = int(idx[int(np.argmax(hist[near]))])
        peak = 0.5 * float(edges[k] + edges[k + 1])
    else:
        peak = p50
    tol = max(30.0, 0.05 * peak)
    m1 = valid & (np.abs(d_f - peak) <= tol)
    if int(m1.sum()) >= 50:
        z_med0 = float(np.median(d_f[m1]))
        tol = max(30.0, 0.04 * z_med0)
        obj = valid & (np.abs(d_f - z_med0) <= tol)
    else:
        obj = valid
    ov = d_f[obj].astype(np.float64) / 1000.0      # metres
    o1, o5, o25, o75, o95, o99 = (float(np.percentile(ov, q)) for q in (1, 5, 25, 75, 95, 99))
    z_med = float(np.median(ov))
    mad = float(np.median(np.abs(ov - z_med)))
    sigma_robust = 1.4826 * mad
    z_mean = float(ov.mean())
    z_trim = float(ov[(ov >= o5) & (ov <= o95)].mean())
    z_iqr = o75 - o25

    # 3-D back-projection of the object cluster
    ys, xs = np.nonzero(obj)
    step = max(1, int(math.sqrt(xs.size / 250000.0)))
    xs, ys = xs[::step], ys[::step]
    Z = d_f[ys, xs].astype(np.float64) / 1000.0
    U = xs.astype(np.float64) + dx0
    V = ys.astype(np.float64) + dy0
    X = (U - cx) * Z / max(fx, 1e-6)
    Y = (V - cy) * Z / max(fy, 1e-6)

    # robust (2–98 %) inlier mask applied to X and Y jointly, so centroid and PCA
    # use the same set of points
    x_lo, x_hi = np.percentile(X, [2, 98])
    y_lo, y_hi = np.percentile(Y, [2, 98])
    inl = (X >= x_lo) & (X <= x_hi) & (Y >= y_lo) & (Y <= y_hi)
    Xp, Yp = X[inl], Y[inl]
    cX = float(Xp.mean()) if Xp.size else 0.0
    cY = float(Yp.mean()) if Yp.size else 0.0
    cZ = z_med
    dist3 = float(math.sqrt(cX * cX + cY * cY + cZ * cZ))
    width_m = float(x_hi - x_lo)
    height_m = float(y_hi - y_lo)
    thick_m = float(np.percentile(Z, 98) - np.percentile(Z, 2))
    obb_w = obb_h = yaw = None
    if Xp.size >= 30:
        pts = np.stack([Xp - Xp.mean(), Yp - Yp.mean()], axis=1)
        cov = np.cov(pts.T)
        evals, evecs = np.linalg.eigh(cov)
        evec = evecs[:, int(np.argsort(evals)[::-1][0])]
        yaw_raw = float(math.degrees(math.atan2(evec[1], evec[0])))
        yaw = ((yaw_raw + 90.0) % 180.0) - 90.0        # principal axis is sign-ambiguous → (-90, 90]
        major = evec[0] * pts[:, 0] + evec[1] * pts[:, 1]
        minor = -evec[1] * pts[:, 0] + evec[0] * pts[:, 1]
        obb_w = float(np.percentile(major, 98) - np.percentile(major, 2))
        obb_h = float(np.percentile(minor, 98) - np.percentile(minor, 2))

    # ---------------- colour analysis on the object pixels ----------------
    rgb_roi = rgb_bgr[ry0:ry1, rx0:rx1]
    try:
        m = cv2.resize(obj.astype(np.uint8), (rx1 - rx0, ry1 - ry0),
                       interpolation=cv2.INTER_NEAREST).astype(bool)
    except cv2.error:
        m = np.ones((ry1 - ry0, rx1 - rx0), dtype=bool)
    if int(m.sum()) < 50:
        m = np.ones_like(m)
    px_bgr = rgb_roi[m]
    n_px = px_bgr.shape[0]
    if n_px > 400000:
        idx = np.random.default_rng(3).choice(n_px, 400000, replace=False)
        px_bgr = px_bgr[idx]
    px_rgb = px_bgr[:, ::-1].astype(np.float32)
    mean_rgb = px_rgb.mean(axis=0)
    med_rgb = np.median(px_rgb, axis=0)
    px_u8 = px_bgr.reshape(-1, 1, 3).astype(np.uint8)
    hsv = cv2.cvtColor(px_u8, cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32)
    h_deg = hsv[:, 0] * 2.0
    s = hsv[:, 1] / 255.0
    v = hsv[:, 2] / 255.0
    wgt = s * v + 1e-3
    ang = np.deg2rad(h_deg)
    mean_h = float(np.rad2deg(np.arctan2((np.sin(ang) * wgt).sum(),
                                         (np.cos(ang) * wgt).sum())) % 360.0)
    mean_s, mean_v = float(s.mean()), float(v.mean())
    std_s, std_v = float(s.std()), float(v.std())
    hhist = np.histogram(h_deg, bins=36, range=(0, 360), weights=wgt)[0]
    ph = hhist / max(float(hhist.sum()), 1e-9)
    nz = ph[ph > 0]
    hue_entropy = float(-(nz * np.log2(nz)).sum() / math.log2(36)) if nz.size else 0.0
    lab8 = cv2.cvtColor(px_u8, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32).mean(axis=0)
    lab = [float(lab8[0] * 100.0 / 255.0), float(lab8[1] - 128.0), float(lab8[2] - 128.0)]
    name = _hsv_name(mean_h, mean_s, mean_v)
    dominant = _dominant_colors(px_rgb)

    bbox_w, bbox_h = rx1 - rx0, ry1 - ry0
    area_px = bbox_w * bbox_h
    cx_n, cy_n = (rx0 + rx1) / 2.0 / Wr, (ry0 + ry1) / 2.0 / Hr

    res = {
        'selection': {
            'bbox_rgb_px': [rx0, ry0, rx1, ry1],
            'bbox_depth_px': [dx0, dy0, dx1, dy1],
            'size_px': [bbox_w, bbox_h],
            'center_px': [int(round((rx0 + rx1) / 2.0)), int(round((ry0 + ry1) / 2.0))],
            'center_norm': [cx_n, cy_n],
            'area_px': area_px,
            'area_pct': 100.0 * area_px / float(Wr * Hr),
        },
        'depth': {
            'median_m': z_med,
            'mean_trimmed_m': z_trim,
            'mean_m': z_mean,
            'std_m': float(ov.std()),
            'mad_m': mad,
            'sigma_robust_m': sigma_robust,
            'iqr_m': z_iqr,
            'p1_m': o1, 'p5_m': o5, 'p25_m': o25, 'p75_m': o75, 'p95_m': o95, 'p99_m': o99,
            'min_m': float(ov.min()), 'max_m': float(ov.max()),
            'roi_median_mm': p50, 'roi_p5_mm': p5, 'roi_p95_mm': p95,
            'roi_min_mm': p1, 'roi_max_mm': p99, 'roi_p25_mm': p25, 'roi_p75_mm': p75,
            'valid_px': n_valid, 'valid_pct': 100.0 * n_valid / max(n_total, 1),
            'object_px': int(obj.sum()),
            'object_pct_of_valid': 100.0 * int(obj.sum()) / max(n_valid, 1),
            'cluster_tolerance_mm': tol,
            'cluster_band_mm': [z_med * 1000.0 - tol, z_med * 1000.0 + tol],
            'histogram_peak_mm': peak,
        },
        'geometry3d': {
            'centroid_xyz_m': [cX, cY, cZ],
            'euclidean_dist_m': dist3,
            'depth_median_m': cZ,
            'width_m': width_m,
            'height_m': height_m,
            'thickness_m': thick_m,
            'obb_major_m': obb_w,
            'obb_minor_m': obb_h,
            'yaw_deg': yaw,
            'dist_nearest_m': float(np.percentile(Z, 2)),
            'dist_farthest_m': float(np.percentile(Z, 98)),
            'points_used': int(Xp.size),
            'size_from_bbox_m': [bbox_w / max(fx, 1e-6) * cZ, bbox_h / max(fy, 1e-6) * cZ],
        },
        'color': {
            'name': name,
            'mean_rgb': [float(x) for x in mean_rgb],
            'median_rgb': [float(x) for x in med_rgb],
            'mean_hex': '#%02x%02x%02x' % tuple(int(round(x)) for x in np.clip(mean_rgb, 0, 255)),
            'mean_hsv': [mean_h, mean_s, mean_v],
            'std_s': std_s, 'std_v': std_v,
            'lab_mean': lab,
            'hue_entropy': hue_entropy,
            'dominant': dominant,
            'pixels_analyzed': int(px_rgb.shape[0]),
        },
        'meta': {
            'stamp_sec': meta.get('stamp_sec'),
            'wall_iso': meta.get('wall_iso', _iso_now()),
            'rgb_size': [Wr, Hr],
            'depth_size': [Wd, Hd],
            'K_depth': {'fx': fx, 'fy': fy, 'cx': cx, 'cy': cy},
            'depth_aligned_to_rgb': bool(Wd == Wr and Hd == Hr),
        },
    }
    return _rm(res)


# --------------------------------------------------------------------------- #
# ROS bridge
# --------------------------------------------------------------------------- #
class RosBridge(Node):
    def __init__(self):
        super().__init__('oak_object_inspector')
        self.bridge = CvBridge()
        self.lock = threading.Lock()
        self.rgb = None
        self.depth = None
        self.rgb_stamp = 0.0
        self.depth_stamp = 0.0
        self.rgb_count = 0
        self.depth_count = 0
        self.rgb_times = []
        self.depth_times = []
        self.rgb_info = None       # (K dict, width, height)
        self.depth_info = None
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                         history=HistoryPolicy.KEEP_LAST, durability=DurabilityPolicy.VOLATILE)
        self.create_subscription(Image, '/oak/rgb/image_raw', self._on_rgb, qos)
        self.create_subscription(Image, '/oak/stereo/image_raw', self._on_depth, qos)
        self.create_subscription(CameraInfo, '/oak/rgb/camera_info', self._on_rgb_info, qos)
        self.create_subscription(CameraInfo, '/oak/stereo/camera_info', self._on_depth_info, qos)

    @staticmethod
    def _k_of(msg):
        k = list(msg.k)
        return {'fx': k[0], 'fy': k[4], 'cx': k[2], 'cy': k[5]}, msg.width, msg.height

    def _on_rgb_info(self, msg):
        self.rgb_info = self._k_of(msg)

    def _on_depth_info(self, msg):
        self.depth_info = self._k_of(msg)

    def _on_rgb(self, msg):
        try:
            img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as exc:  # pragma: no cover
            self.get_logger().warn(f'rgb conversion failed: {exc}')
            return
        now = time.time()
        with self.lock:
            self.rgb = img
            self.rgb_stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            self.rgb_count += 1
            self.rgb_times = (self.rgb_times + [now])[-40:]

    def _on_depth(self, msg):
        try:
            img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        except Exception as exc:  # pragma: no cover
            self.get_logger().warn(f'depth conversion failed: {exc}')
            return
        if img.ndim == 3:
            img = img[..., 0]
        now = time.time()
        with self.lock:
            self.depth = img
            self.depth_stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            self.depth_count += 1
            self.depth_times = (self.depth_times + [now])[-40:]

    @staticmethod
    def _rate(times):
        if len(times) < 2:
            return 0.0
        dt = times[-1] - times[0]
        return (len(times) - 1) / dt if dt > 0 else 0.0

    def rgb_fps(self):
        return self._rate(self.rgb_times)

    def depth_fps(self):
        return self._rate(self.depth_times)

    def k_depth(self):
        """Intrinsics in DEPTH pixel units."""
        with self.lock:
            depth = self.depth
            info = self.depth_info or self.rgb_info
        if info is None or depth is None:
            return None
        K, w, h = info
        Hd, Wd = depth.shape[:2]
        sx, sy = Wd / float(w), Hd / float(h)
        return {'fx': K['fx'] * sx, 'fy': K['fy'] * sy, 'cx': K['cx'] * sx, 'cy': K['cy'] * sy}


# --------------------------------------------------------------------------- #
# recording
# --------------------------------------------------------------------------- #
class Recorder(threading.Thread):
    """FFmpeg-pipe recorder: H.264 RGB + lossless FFV1 16-bit depth."""

    def __init__(self, out_dir, rgb_wh, depth_wh, nominal_fps=NOMINAL_REC_FPS):
        super().__init__(daemon=True, name='oak-recorder')
        self.out_dir = out_dir
        self.rgb_wh = rgb_wh
        self.depth_wh = depth_wh
        self.nominal_fps = float(nominal_fps)
        self.q = queue.Queue(maxsize=6)
        self.frames_written = 0
        self.dropped = 0
        self.error = None
        self.t0 = time.time()
        self.t_stop = None
        self._stop_evt = threading.Event()
        self.rgb_path = os.path.join(out_dir, 'rgb.mp4')
        self.depth_path = os.path.join(out_dir, 'depth.mkv')
        self.frames_log = os.path.join(out_dir, 'frames.jsonl')
        self.stamps = []

    def add(self, rgb_bgr, depth_mm, stamp_sec):
        item = (rgb_bgr, depth_mm, float(stamp_sec))
        try:
            self.q.put_nowait(item)
        except queue.Full:
            try:
                self.q.get_nowait()
                self.dropped += 1
            except queue.Empty:
                pass
            try:
                self.q.put_nowait(item)
            except queue.Full:
                self.dropped += 1

    def _cmd(self, pix_fmt, wh, rate, enc_args, out_path):
        w, h = wh
        return ['ffmpeg', '-y', '-loglevel', 'error', '-nostdin',
                '-f', 'rawvideo', '-pix_fmt', pix_fmt, '-s', f'{w}x{h}', '-r', f'{rate:.3f}', '-i', '-',
                *enc_args, out_path]

    def run(self):
        os.makedirs(self.out_dir, exist_ok=True)
        cmd_rgb = self._cmd('bgr24', self.rgb_wh, self.nominal_fps,
                            ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                             '-pix_fmt', 'yuv420p', '-movflags', '+faststart'], self.rgb_path)
        cmd_dep = self._cmd('gray16le', self.depth_wh, self.nominal_fps,
                            ['-c:v', 'ffv1', '-level', '3', '-g', '1', '-slices', '4',
                             '-threads', '8'], self.depth_path)
        p_rgb = p_dep = None
        try:
            p_rgb = subprocess.Popen(cmd_rgb, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE)
            p_dep = subprocess.Popen(cmd_dep, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE)
            with open(self.frames_log, 'w') as log:
                i = 0
                while True:
                    item = self.q.get()
                    if item is None:
                        break
                    rgb, dep, stamp = item
                    try:
                        p_rgb.stdin.write(np.ascontiguousarray(rgb).tobytes())
                        p_dep.stdin.write(np.ascontiguousarray(dep).tobytes())
                    except (BrokenPipeError, ValueError, OSError) as exc:
                        self.error = f'ffmpeg pipe: {exc}'
                        break
                    log.write(json.dumps({'i': i, 't_rgb': round(stamp, 6),
                                          't_wall': round(time.time(), 3)}) + '\n')
                    self.stamps.append(stamp)
                    i += 1
                    self.frames_written = i
        except Exception as exc:  # pragma: no cover
            self.error = f'recorder: {exc}'
        finally:
            for p in (p_rgb, p_dep):
                if p is None:
                    continue
                try:
                    p.stdin.close()
                except Exception:
                    pass
            for name, p in (('rgb', p_rgb), ('depth', p_dep)):
                if p is None:
                    continue
                try:
                    err = p.stderr.read().decode('utf-8', 'replace').strip()
                    rc = p.wait(timeout=20)
                except Exception:
                    err, rc = '', -1
                if rc not in (0, None) and err:
                    self.error = (self.error or '') + f' [{name}] {err}'
            self.t_stop = time.time()

    def stop(self):
        self.q.put(None)
        self.join(timeout=30)


# --------------------------------------------------------------------------- #
# widgets
# --------------------------------------------------------------------------- #
class ImageView(QtWidgets.QWidget):
    """Aspect-fit image view with rectangle selection."""

    selectionMade = QtCore.pyqtSignal(object)   # (x0n, y0n, x1n, y1n) on the image

    def __init__(self, title, placeholder, parent=None):
        super().__init__(parent)
        self.title = title
        self.placeholder = placeholder
        self._np = None
        self._pix = None
        self._pix_size = None
        self._sel = None            # committed selection, normalized (x0,y0,x1,y1)
        self._label = ''
        self._drag = None
        self._drag_start = None
        self._hint = ''
        self.setMinimumSize(420, 300)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)

    # ---- data API ----
    def set_frame(self, bgr):
        self._np = bgr
        self._pix = None
        self.update()

    def set_selection(self, sel_norm, label=''):
        self._sel = tuple(sel_norm) if sel_norm is not None else None
        self._label = label or ''
        self.update()

    def clear_selection(self):
        self._sel = None
        self._label = ''
        self.update()

    def set_hint(self, text):
        self._hint = text or ''
        self.update()

    # ---- geometry ----
    def _fit(self):
        if self._np is None:
            return QtCore.QRect(0, 0, self.width(), self.height())
        H, W = self._np.shape[:2]
        w, h = self.width(), self.height()
        s = min(w / float(W), h / float(H))
        dw, dh = max(1, int(W * s)), max(1, int(H * s))
        return QtCore.QRect((w - dw) // 2, (h - dh) // 2, dw, dh)

    def _ensure_pix(self, r):
        if self._np is None:
            return
        if self._pix is not None and self._pix_size == (r.width(), r.height()):
            return
        img = self._np
        interp = cv2.INTER_AREA if img.shape[1] > r.width() * 1.15 else cv2.INTER_LINEAR
        small = cv2.resize(img, (r.width(), r.height()), interpolation=interp)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        rgb = np.ascontiguousarray(rgb)
        qi = QtGui.QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.strides[0],
                          QtGui.QImage.Format.Format_RGB888)
        self._pix = QtGui.QPixmap.fromImage(qi)
        self._pix_size = (r.width(), r.height())

    def _to_norm(self, pt):
        r = self._fit()
        nx = (pt.x() - r.x()) / max(1.0, r.width())
        ny = (pt.y() - r.y()) / max(1.0, r.height())
        return min(max(nx, 0.0), 1.0), min(max(ny, 0.0), 1.0)

    # ---- painting ----
    def _chip(self, p, x, y, text, color=SEL_COLOR, bg=(11, 16, 24, 220), pt=10):
        f = QtGui.QFont('DejaVu Sans Mono', pt)
        f.setBold(True)
        p.setFont(f)
        fm = p.fontMetrics()
        rc = fm.boundingRect(text)
        w = rc.width() + 16
        h = fm.height() + 8
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor(*bg))
        p.drawRoundedRect(QtCore.QRectF(x, y, w, h), 6, 6)
        p.setPen(color)
        p.drawText(QtCore.QRectF(x + 8, y + 3, w, h), QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter, text)
        return h

    def paintEvent(self, _ev):
        p = QtGui.QPainter(self)
        p.fillRect(self.rect(), QtGui.QColor('#090c10'))
        if self._np is None:
            p.setPen(QtGui.QColor('#404a5c'))
            f = QtGui.QFont('DejaVu Sans', 12)
            p.setFont(f)
            p.drawText(self.rect(), QtCore.Qt.AlignmentFlag.AlignCenter, self.placeholder)
            if self._hint:
                p.setPen(QtGui.QColor('#2b3444'))
                p.setFont(QtGui.QFont('DejaVu Sans', 9))
                p.drawText(self.rect().adjusted(0, 60, 0, 0), QtCore.Qt.AlignmentFlag.AlignCenter, self._hint)
            p.end()
            return

        r = self._fit()
        self._ensure_pix(r)
        p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawPixmap(r, self._pix)

        # header chip
        self._chip(p, 10, 8, self.title)

        sel = self._sel
        if sel is not None:
            # dim everything outside the selection
            sr = QtCore.QRectF(r.x() + sel[0] * r.width(), r.y() + sel[1] * r.height(),
                               (sel[2] - sel[0]) * r.width(), (sel[3] - sel[1]) * r.height())
            veil = QtGui.QPainterPath()
            veil.addRect(QtCore.QRectF(r))
            hole = QtGui.QPainterPath()
            hole.addRect(sr)
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor(0, 0, 0, 95))
            p.drawPath(veil.subtracted(hole))
            pen = QtGui.QPen(SEL_COLOR, 2.0)
            p.setPen(pen)
            p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            p.drawRect(sr)
            # corner brackets
            p.setPen(QtGui.QPen(SEL_COLOR, 4.0))
            L = min(18.0, sr.width() * 0.2, sr.height() * 0.2)
            for cx0, cy0, dx, dy in ((sr.left(), sr.top(), 1, 1), (sr.right(), sr.top(), -1, 1),
                                     (sr.left(), sr.bottom(), 1, -1), (sr.right(), sr.bottom(), -1, -1)):
                p.drawLine(QtCore.QPointF(cx0, cy0), QtCore.QPointF(cx0 + dx * L, cy0))
                p.drawLine(QtCore.QPointF(cx0, cy0), QtCore.QPointF(cx0, cy0 + dy * L))
            if self._label:
                lx = min(max(r.x() + 8, sr.left()), r.x() + r.width() - 260)
                ly = sr.top() - 30 if sr.top() - 30 > r.y() + 4 else sr.bottom() + 6
                self._chip(p, lx, ly, self._label, color=QtGui.QColor(SEL_COLOR), bg=(10, 15, 22, 235))

        if self._drag is not None:
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 220), 1.5, QtCore.Qt.PenStyle.DashLine))
            p.setBrush(QtGui.QColor(255, 255, 255, 22))
            p.drawRect(self._drag)

        if self._hint:
            self._chip(p, 10, self.height() - 34, self._hint, color=QtGui.QColor('#9fb0c7'),
                       bg=(11, 16, 24, 200), pt=9)
        p.end()

    # ---- mouse ----
    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and self._np is not None:
            self._drag_start = ev.position()
            self._drag = QtCore.QRectF(ev.position(), ev.position())
            self.update()
        elif ev.button() == Qt.MouseButton.RightButton:
            self.clear_selection()

    def mouseMoveEvent(self, ev):
        if self._drag_start is not None:
            self._drag = QtCore.QRectF(self._drag_start, ev.position()).normalized()
            self.update()

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and self._drag_start is not None:
            r = self._drag or QtCore.QRectF(self._drag_start, ev.position())
            x0, y0 = self._to_norm(r.topLeft())
            x1, y1 = self._to_norm(r.bottomRight())
            self._drag_start = None
            self._drag = None
            if (x1 - x0) < 0.012 or (y1 - y0) < 0.012:
                # quick click box around the point
                cxn, cyn = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                H, W = self._np.shape[:2]
                half_x, half_y = 0.045, 0.045 * (W / float(H)) if W and H else 0.045
                half_y = min(half_y, 0.12)
                x0, x1 = max(0.0, cxn - half_x), min(1.0, cxn + half_x)
                y0, y1 = max(0.0, cyn - half_y), min(1.0, cyn + half_y)
            self.selectionMade.emit((x0, y0, x1, y1))


# --------------------------------------------------------------------------- #
# analyzer thread
# --------------------------------------------------------------------------- #
class Analyzer(QtCore.QThread):
    """Worker thread: one-shot measurement, then continuous depth-blob tracking + live measurement."""

    done = QtCore.pyqtSignal(object, object)       # (job_id, result dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.q = queue.Queue()
        self._alive = True
        self.tracker = None          # MultiCueTracker (depth + HSV colour + SIFT + NCC + Kalman)
        self._track_rect = None      # last normalised bbox (x0, y0, x1, y1)
        self._live = False
        self._z_hist = []            # recent distance readings for temporal smoothing

    def submit(self, job):
        self.q.put(job)

    # ---- worker loop -----------------------------------------------------
    def run(self):
        while self._alive:
            job = self.q.get()
            if job is None:
                break
            kind = job[0]
            if kind == 'stop':
                self.tracker = None
                self._live = False
                self._track_rect = None
                self._z_hist = []
                continue
            jid = job[1] if len(job) > 1 else 0
            try:
                if kind == 'init':
                    _, jid, rgb, depth, K, sel, meta = job
                    self._live = True
                    res = analyze(rgb, depth, K, sel, meta)
                    self._track_rect = tuple(sel)
                    self._z_hist = [res['depth']['median_m']]
                    res['depth']['smoothed_m'] = res['depth']['median_m']
                    # multi-cue tracker starts at the measured object depth, on the selection
                    try:
                        self.tracker = MultiCueTracker()
                        self.tracker.init(rgb, depth, self._track_rect,
                                          float(res['depth']['median_m']) * 1000.0)
                    except Exception:
                        self.tracker = None
                    res['tracking'] = {'live': False, 'lost': False,
                                       'bbox_norm': list(self._track_rect),
                                       'tracker': MultiCueTracker.NAME}
                    self.done.emit(jid, res)
                elif kind == 'live':
                    _, jid, rgb, depth, K, meta = job
                    if not self._live or self._track_rect is None:
                        continue
                    det = self.tracker.update(rgb, depth) if self.tracker is not None else None
                    lost = det is None or bool(det.get('lost'))
                    rect = self._track_rect if det is None else tuple(det['bbox'])
                    self._track_rect = rect
                    meta = dict(meta or {})
                    z_meas = bool(det is not None and det.get('z_measured'))
                    if z_meas:
                        meta['z_hint_mm'] = float(det['z_mm'])
                    res = analyze(rgb, depth, K, rect, meta,
                                  priormask=(det.get('mask') if z_meas else None))
                    z = res['depth']['median_m']
                    self._z_hist = (self._z_hist + [z])[-5:]
                    recent = self._z_hist[-3:]
                    if max(recent) - min(recent) > 0.15 * max(float(np.median(recent)), 1e-6):
                        smoothed = z            # object really moving: show the raw value
                    else:
                        smoothed = float(np.median(recent))   # static: median of 3 smooths noise
                    res['depth']['smoothed_m'] = smoothed
                    trk = {'live': True, 'lost': lost, 'bbox_norm': list(rect),
                           'tracker': MultiCueTracker.NAME}
                    if det is not None:
                        trk['source'] = det.get('source')
                        trk['cues'] = det.get('cues')
                        trk['held'] = bool(det.get('held'))
                        trk['misses'] = int(det.get('misses', 0))
                        trk['z_measured'] = bool(det.get('z_measured'))
                    res['tracking'] = trk
                    self.done.emit(jid, res)
            except Exception as exc:
                self.done.emit(jid, {'error': str(exc)})

    def stop(self):
        self._alive = False
        self.q.put(None)
        self.wait(3000)


# --------------------------------------------------------------------------- #
# main window
# --------------------------------------------------------------------------- #
class InspectorWindow(QtWidgets.QMainWindow):
    def __init__(self, args):
        super().__init__()
        self.args = args
        here = os.path.dirname(os.path.abspath(__file__))
        if args.out:
            self.base_dir = os.path.abspath(args.out)
        elif os.path.basename(here) == 'viewer':
            self.base_dir = os.path.dirname(here)      # .../ros2/{viewer,...} -> .../ros2
        else:
            self.base_dir = here
        self.meas_dir = os.path.join(self.base_dir, 'measurements')
        self.sel_dir = os.path.join(self.meas_dir, 'selections')
        os.makedirs(self.sel_dir, exist_ok=True)

        self.node = None
        self.analyzer = Analyzer(self)
        self.analyzer.done.connect(self._on_analyzed)
        self.analyzer.start()
        self.ros_pub = RosTrackPublisher(node_name='oak_object_inspector',
                                         frame_id='oak_rgb_camera_optical_frame')
        self.ros_pub.start()

        self._last_rgb_count = -1
        self._last_depth_count = -1
        self._last_rgb_ts = 0.0
        self._last_depth_ts = 0.0
        self._rec = None
        self._rec_dir = None
        self._rec_wall0 = 0.0
        self._rec_frames_logged = 0
        self._rec_depth_counter_used = -1
        self._job_id = 0
        self._sel_norm = None
        self._result = None
        self._live_enabled = False
        self._live_pending = False
        self._live_count = 0
        self._last_png = None
        self._driver_proc = None
        self._driver_spawned = False
        self._driver_checked = False
        self._oak_model = None          # detected board model, e.g. 'OAK-D-LITE'
        self._user_closed = False

        self._build_ui()
        self._start_ros()

        self.tick_timer = QtCore.QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.tick_timer.start(8)

        self.slow_timer = QtCore.QTimer(self)
        self.slow_timer.timeout.connect(self._slow_tick)
        self.slow_timer.start(500)

        QtCore.QTimer.singleShot(2500, self._ensure_driver)
        if args.selftest:
            self._run_selftest()
        self.showMaximized()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.setWindowTitle(APP_TITLE)
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # top bar
        top = QtWidgets.QFrame()
        top.setObjectName('TopBar')
        top.setFixedHeight(56)
        tl = QtWidgets.QHBoxLayout(top)
        tl.setContentsMargins(18, 8, 18, 8)
        tl.setSpacing(10)
        title = QtWidgets.QLabel(APP_TITLE)
        title.setObjectName('Title')
        tl.addWidget(title)
        self.pill_rgb = self._pill('RGB —')
        self.pill_dep = self._pill('DEPTH —')
        tl.addWidget(self.pill_rgb)
        tl.addWidget(self.pill_dep)
        self.pill_rec = self._pill('● REC')
        self.pill_rec.setVisible(False)
        tl.addWidget(self.pill_rec)
        self.pill_trk = self._pill('◎ TRACKING')
        self.pill_trk.setVisible(False)
        tl.addWidget(self.pill_trk)
        tl.addStretch(1)
        self.btn_rec = QtWidgets.QPushButton('●  REC  (R)')
        self.btn_rec.setObjectName('RecBtn')
        self.btn_rec.setCheckable(True)
        self.btn_rec.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_rec.clicked.connect(self._toggle_record)
        tl.addWidget(self.btn_rec)
        self.btn_copy = QtWidgets.QPushButton('COPY JSON')
        self.btn_copy.setObjectName('GhostBtn')
        self.btn_copy.clicked.connect(self._copy_json)
        tl.addWidget(self.btn_copy)
        self.btn_clear = QtWidgets.QPushButton('CLEAR (C)')
        self.btn_clear.setObjectName('GhostBtn')
        self.btn_clear.clicked.connect(self._clear_all)
        tl.addWidget(self.btn_clear)
        root.addWidget(top)

        # body
        body = QtWidgets.QWidget()
        body_l = QtWidgets.QHBoxLayout(body)
        body_l.setContentsMargins(10, 10, 10, 10)
        body_l.setSpacing(10)

        self.rgb_view = ImageView('RGB · full resolution',
                                  'waiting for /oak/rgb/image_raw …',
                                  )
        body_l.addWidget(self.rgb_view, 3)

        right = QtWidgets.QWidget()
        rl = QtWidgets.QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(10)

        self.depth_view = ImageView('DEPTH · aligned to RGB · 0.2–8 m TURBO',
                                    'waiting for /oak/stereo/image_raw …')
        self.depth_view.setMinimumHeight(260)
        rl.addWidget(self.depth_view, 2)

        self.info = QtWidgets.QTextBrowser()
        self.info.setObjectName('InfoPanel')
        self.info.setOpenExternalLinks(False)
        self.info.setHtml(self._intro_html())
        rl.addWidget(self.info, 3)
        body_l.addWidget(right, 2)
        root.addWidget(body, 1)

        # status bar
        status_wrap = QtWidgets.QFrame()
        status_wrap.setObjectName('StatusBar')
        sl = QtWidgets.QHBoxLayout(status_wrap)
        sl.setContentsMargins(18, 6, 18, 6)
        hint = QtWidgets.QLabel('Drag on RGB or depth to select an object  ·  click = quick box  ·  right-click = clear  ·  R = record  ·  Q = quit')
        hint.setObjectName('Hint')
        sl.addWidget(hint)
        sl.addStretch(1)
        self.lbl_status = QtWidgets.QLabel('')
        self.lbl_status.setObjectName('Hint')
        sl.addWidget(self.lbl_status)
        root.addWidget(status_wrap)

        self.rgb_view.selectionMade.connect(self._on_selection)
        self.depth_view.selectionMade.connect(self._on_selection)

        self.setStyleSheet(f"""
            * {{ font-family: 'DejaVu Sans', 'Inter', sans-serif; font-size: 10pt; color: #dfe5ee; }}
            QMainWindow, QWidget {{ background: {BG}; }}
            #TopBar {{ background: {PANEL}; border-bottom: 1px solid {LINE}; }}
            #Title {{ font-family: 'DejaVu Sans Mono', monospace; font-weight: 700;
                      font-size: 11.5pt; letter-spacing: 1.5px; color: {ACCENT}; }}
            #Pill {{ background: #19212c; border: 1px solid #293546; border-radius: 11px;
                     padding: 4px 12px; color: #b9c4d6; font-family: 'DejaVu Sans Mono', monospace;
                     font-size: 9pt; }}
            #PillRec {{ background: #3a1216; border: 1px solid #ff4d5a; border-radius: 11px;
                        padding: 4px 12px; color: #ff8a93; font-family: 'DejaVu Sans Mono', monospace;
                        font-size: 9pt; font-weight: 700; }}
            QPushButton#RecBtn {{ background: #19212c; border: 1px solid #2a3648; border-radius: 9px;
                                  padding: 6px 14px; color: #c7d1df; }}
            QPushButton#RecBtn:hover {{ background: #202a37; }}
            QPushButton#RecBtn:checked {{ background: #3a1216; border: 1px solid #ff4d5a; color: #ff8a93; }}
            QPushButton#GhostBtn {{ background: transparent; border: 1px solid #263243; border-radius: 9px;
                                    padding: 6px 12px; color: #91a0b5; }}
            QPushButton#GhostBtn:hover {{ background: #1a2330; color: #dfe5ee; }}
            QTextBrowser#InfoPanel {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px;
                                      padding: 4px; }}
            #StatusBar {{ background: {PANEL}; border-top: 1px solid {LINE}; }}
            #Hint {{ color: #74839a; font-size: 9pt; font-family: 'DejaVu Sans Mono', monospace; }}
            QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
            QScrollBar::handle:vertical {{ background: #2b3748; border-radius: 5px; min-height: 24px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
        """)

    @staticmethod
    def _pill(text):
        lbl = QtWidgets.QLabel(text)
        lbl.setObjectName('Pill')
        return lbl

    # -------------------------------------------------------------- ROS
    def _start_ros(self):
        try:
            rclpy.init()
            self.node = RosBridge()
        except Exception as exc:  # pragma: no cover
            QtWidgets.QMessageBox.critical(self, APP_TITLE,
                                           f'ROS 2 initialisation failed:\n{exc}\n\n'
                                           'Start with: source /opt/ros/lyrical/setup.bash')
            sys.exit(1)

    @staticmethod
    def _driver_running():
        try:
            out = subprocess.run(['pgrep', '-f', 'ros2 launch depthai_ros_driver'],
                                 capture_output=True, text=True)
            return out.returncode == 0
        except Exception:
            return False

    def _stereo_block(self):
        """YAML for the stereo node — see viewer/oak_driver_params.py (shared with the dual app)."""
        return stereo_block(self._oak_model)

    def _params_yaml(self):
        return params_yaml(self.args.res, self._oak_model)

    def _ensure_driver(self):
        """Start depthai_ros_driver (shared helpers in oak_driver_params.py) when needed."""
        if self._driver_checked or self.args.no_driver:
            return
        self._driver_checked = True
        if self.node is not None and self.node.rgb_count > 0:
            return
        if driver_running():
            self._set_status('depthai_ros_driver is running — waiting for images')
            return
        if not usb_present():
            self._set_status('OAK-D not found on USB (lsusb | grep 03e7) — plug the camera and restart')
            return
        self._set_status('detecting OAK board model …')
        self._oak_model = detect_oak_model(force=True)
        cfg = model_cfg(self._oak_model)
        try:
            self.setWindowTitle(f'{APP_TITLE} — {cfg["model"]}')
        except Exception:
            pass
        self._driver_proc = start_driver(self.args.res, model=self._oak_model)
        if self._driver_proc is not None:
            self._driver_spawned = True
            self._set_status(f'started depthai_ros_driver ({cfg["model"]} · {self.args.res}) — waiting for images')
        else:
            self._set_status('could not start depthai_ros_driver')

    def _stop_driver_if_spawned(self):
        if self._driver_spawned and self._driver_proc is not None:
            stop_driver(self._driver_proc)
            self._driver_spawned = False

    def _set_status(self, text):
        try:
            self.lbl_status.setText(text)
        except Exception:
            pass

    # ------------------------------------------------------------ ticking
    def _tick(self):
        if self.node is None:
            return
        rclpy.spin_once(self.node, timeout_sec=0.0)
        with self.node.lock:
            rc, dc = self.node.rgb_count, self.node.depth_count
            rgb, depth = self.node.rgb, self.node.depth
            rts, dts = self.node.rgb_stamp, self.node.depth_stamp
        if rc != self._last_rgb_count and rgb is not None:
            self._last_rgb_count = rc
            self._last_rgb_ts = rts
            self.rgb_view.set_frame(rgb)
            # depth view refresh on new depth below; recording pair here
            if self._rec is not None and depth is not None and dc != self._rec_depth_counter_used:
                self._rec_depth_counter_used = dc
                self._rec.add(rgb, depth, rts)
                self._rec_frames_logged = self._rec.frames_written
            # live tracking: one measurement per new RGB frame (only when idle)
            if self._live_enabled and not self._live_pending and depth is not None:
                K = self.node.k_depth()
                if K is not None:
                    self._live_pending = True
                    self.analyzer.submit(('live', self._job_id, rgb, depth, K,
                                          {'stamp_sec': rts, 'wall_iso': _iso_now()}))
        if dc != self._last_depth_count and depth is not None:
            self._last_depth_count = dc
            self._last_depth_ts = dts
            small = depth
            if depth.shape[1] > 1200:
                h, w = depth.shape[:2]
                nw = 900
                nh = int(round(h * nw / float(w)))
                small = cv2.resize(depth, (nw, nh), interpolation=cv2.INTER_NEAREST)
            self.depth_view.set_frame(colorize_depth(small))

    def _slow_tick(self):
        if self.node is None:
            return
        rf, df = self.node.rgb_fps(), self.node.depth_fps()
        rgb = self.node.rgb
        depth = self.node.depth
        if rgb is not None:
            H, W = rgb.shape[:2]
            self.pill_rgb.setText(f'● RGB {W}×{H} · {rf:4.1f} fps')
            self.rgb_view.title = f'RGB · {W}×{H}'
        if depth is not None:
            H, W = depth.shape[:2]
            self.pill_dep.setText(f'● DEPTH {W}×{H} · 16UC1 mm · {df:4.1f} fps')
            self.depth_view.title = f'DEPTH · {W}×{H} · aligned · 0.2–8 m'
        # recording status
        if self._rec is not None:
            el = time.time() - self._rec_wall0
            n = self._rec.frames_written
            size_mb = self._dir_size(self._rec_dir) / 1e6 if self._rec_dir else 0.0
            self.pill_rec.setText(f'● REC {int(el)//60:02d}:{int(el)%60:02d} · {n} fr · {size_mb:5.1f} MB')
            self.pill_rec.setObjectName('PillRec')
            self.pill_rec.style().unpolish(self.pill_rec)
            self.pill_rec.style().polish(self.pill_rec)

    @staticmethod
    def _dir_size(path):
        total = 0
        try:
            for root, _dirs, files in os.walk(path):
                for f in files:
                    try:
                        total += os.path.getsize(os.path.join(root, f))
                    except OSError:
                        pass
        except OSError:
            pass
        return total

    # --------------------------------------------------------- selection
    def _on_selection(self, sel):
        if self.node is None:
            return
        with self.node.lock:
            rgb, depth = self.node.rgb, self.node.depth
            rts = self.node.rgb_stamp
        if rgb is None or depth is None:
            self._set_status('no frames yet')
            return
        K = self.node.k_depth()
        if K is None:
            self._set_status('no camera_info yet')
            return
        self._sel_norm = tuple(sel)
        self._job_id += 1
        jid = self._job_id
        self._live_enabled = True
        self._live_pending = True
        self._set_status('measuring …')
        meta = {'stamp_sec': rts, 'wall_iso': _iso_now()}
        self.analyzer.submit(('init', jid, rgb, depth, K, self._sel_norm, meta))
        self.rgb_view.set_selection(self._sel_norm)
        self.depth_view.set_selection(self._sel_norm)
        self.pill_trk.setVisible(True)

    def _on_analyzed(self, jid, res):
        if jid != self._job_id:
            return
        self._live_pending = False
        if 'error' in res:
            self._set_status(f'selection failed: {res["error"]}')
            self.info.setHtml(self._error_html(res['error']))
            return
        trk = res.get('tracking') or {}
        live = bool(trk.get('live'))
        if trk.get('bbox_norm'):
            self._sel_norm = tuple(trk['bbox_norm'])
        self._result = res
        try:
            self.ros_pub.publish(res)
        except Exception:
            pass
        dist = res['depth'].get('smoothed_m', res['depth']['median_m'])
        label = f'{dist:.2f} m  ·  {res["color"]["name"]}'
        if trk.get('lost'):
            label += '  · LOST'
        self.rgb_view.set_selection(self._sel_norm, label)
        self.depth_view.set_selection(self._sel_norm, f'{dist:.2f} m')
        bar = self.info.verticalScrollBar()
        pos = bar.value()
        self.info.setHtml(self._render_html(res))
        bar.setValue(pos)
        if not live:
            self._persist(res)
            self._set_status('tracking object — move it to see live distance · R = record')
        else:
            self._live_count += 1
            self._live_log(res)
            src_cue = trk.get('source')
            self._set_status(f'tracking · {dist:.3f} m · {res["geometry3d"]["width_m"]:.2f} × '
                             f'{res["geometry3d"]["height_m"]:.2f} m · {res["color"]["name"]}'
                             + (f' · {src_cue}' if src_cue else '')
                             + ('  · tracker lost' if trk.get('lost') else ''))

    def _live_log(self, res):
        """While recording, append one line per tracked frame to track.jsonl."""
        if self._rec is None or not self._rec_dir:
            return
        trk = res.get('tracking') or {}
        line = {
            't': res['meta'].get('stamp_sec'),
            'wall': _iso_now(),
            'distance_m': res['depth']['median_m'],
            'valid_pct': round(res['depth']['valid_pct'], 1),
            'object_px': res['depth']['object_px'],
            'size_wh_m': [res['geometry3d']['width_m'], res['geometry3d']['height_m']],
            'color': res['color']['name'],
            'bbox_norm': trk.get('bbox_norm'),
            'lost': bool(trk.get('lost')),
        }
        try:
            with open(os.path.join(self._rec_dir, 'track.jsonl'), 'a') as fh:
                fh.write(json.dumps(line) + '\n')
        except OSError:
            pass

    def _persist(self, res):
        """Append the result to objects.jsonl and save an annotated crop PNG."""
        sess = self._rec_dir if (self._rec is not None and self._rec_dir) else None
        target_dir = sess if sess else self.meas_dir
        ts = _stamp_str()
        record = {'type': 'selection', 'time': _iso_now(), 'session': os.path.basename(sess) if sess else None, **res}
        try:
            with open(os.path.join(target_dir, 'objects.jsonl'), 'a') as fh:
                fh.write(json.dumps(record) + '\n')
        except OSError as exc:
            self._set_status(f'could not log selection: {exc}')
        try:
            png = os.path.join(sess or self.sel_dir, f'sel_{ts}.png')
            self._save_selection_png(png, res)
            self._last_png = png
        except Exception as exc:
            self._set_status(f'crop save failed: {exc}')

    def _save_selection_png(self, path, res):
        with self.node.lock:
            rgb, depth = self.node.rgb, self.node.depth
        if rgb is None or depth is None:
            return
        rx0, ry0, rx1, ry1 = res['selection']['bbox_rgb_px']
        Hr, Wr = rgb.shape[:2]
        pad = max(16, int(0.04 * max(rx1 - rx0, ry1 - ry0)))
        cx0, cy0 = max(0, rx0 - pad), max(0, ry0 - pad)
        cx1, cy1 = min(Wr, rx1 + pad), min(Hr, ry1 + pad)
        crop = rgb[cy0:cy1, cx0:cx1].copy()
        # annotation
        dist = res['depth']['median_m']
        g3 = res['geometry3d']
        col = res['color']
        lines = [
            f"distance {dist:.3f} m  (median, n={res['depth']['object_px']} px)",
            f"size {g3['width_m']:.2f} x {g3['height_m']:.2f} m   yaw {('%+.0f' % g3['yaw_deg']) if g3['yaw_deg'] is not None else 'n/a'} deg",
            f"color {col['name']}  rgb({int(col['mean_rgb'][0])},{int(col['mean_rgb'][1])},{int(col['mean_rgb'][2])})",
        ]
        # downscale crop for a digestible file size
        max_w = 1600
        scale = min(1.0, max_w / float(crop.shape[1]))
        if scale < 1.0:
            crop = cv2.resize(crop, (int(crop.shape[1] * scale), int(crop.shape[0] * scale)),
                              interpolation=cv2.INTER_AREA)
        bx0, by0 = int((rx0 - cx0) * scale), int((ry0 - cy0) * scale)
        bx1, by1 = int((rx1 - cx0) * scale), int((ry1 - cy0) * scale)
        cv2.rectangle(crop, (bx0, by0), (bx1, by1), (166, 230, 46), 2)
        fs, th = 0.8, 2
        sizes = [cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, fs, th)[0] for t in lines]
        box_w = max(s[0] for s in sizes) + 20
        line_h = 34
        y0 = 8
        cv2.rectangle(crop, (6, y0 - 4), (6 + box_w, y0 + line_h * len(lines) + 6), (18, 18, 18), -1)
        for t, (tw_, _th) in zip(lines, sizes):
            y = y0 + 24
            cv2.putText(crop, t, (14, y), cv2.FONT_HERSHEY_SIMPLEX, fs, (170, 240, 60), th, cv2.LINE_AA)
            y0 += line_h
        # depth crop (depth pixel coords scaled to rgb crop)
        Hd, Wd = depth.shape[:2]
        sx, sy = Wd / float(Wr), Hd / float(Hr)
        dx0, dy0 = int(cx0 * sx), int(cy0 * sy)
        dx1, dy1 = int(cx1 * sx), int(cy1 * sy)
        dcrop = colorize_depth(depth[dy0:dy1, dx0:dx1])
        dcrop = cv2.resize(dcrop, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_NEAREST)
        cv2.rectangle(dcrop, (bx0, by0), (bx1, by1), (166, 230, 46), 2)
        gap = np.zeros((10, crop.shape[1], 3), dtype=np.uint8)
        out = np.vstack([crop, gap, dcrop])
        cv2.imwrite(path, out)

    # ------------------------------------------------------------- HTML
    @staticmethod
    def _intro_html():
        return (
            f"<div style='padding:14px; color:#cfd7e3'>"
            f"<div style='font-size:15pt; font-weight:700; color:{ACCENT}'>Select an object</div>"
            f"<div style='color:{MUTED}; margin-top:6px'>Drag a box (or single-click) on the RGB or depth view. "
            f"The inspector extracts robust depth, 3-D geometry and colour data from the selection:</div>"
            f"<ul style='color:#b8c3d4; margin-top:8px'>"
            f"<li>depth: median / MAD / trimmed mean / percentiles, valid-pixel ratio, background-suppressed cluster</li>"
            f"<li>3-D: centroid, Euclidean distance, real-world extents, oriented bounding box + yaw</li>"
            f"<li>colour: mean &amp; median RGB/HSV, CIELAB, k-means dominant colours, hue entropy</li>"
            f"</ul>"
            f"<div style='color:{MUTED}; margin-top:8px'>Press <b>R</b> to record RGB (H.264 MP4) + depth (lossless 16-bit FFV1 MKV).</div>"
            f"</div>"
        )

    @staticmethod
    def _error_html(msg):
        return (f"<div style='padding:14px'><font color='#ff8a93'><b>Cannot measure this selection</b></font><br>"
                f"<font color='{MUTED}'>{msg}</font></div>")

    @staticmethod
    def _sw(rgb, n=2):
        hx = '%02x%02x%02x' % tuple(int(max(0, min(255, round(x)))) for x in rgb)
        return f"<font color='#{hx}'>{'██' * n}</font>"

    def _render_html(self, r):
        d, g, c, s, m = r['depth'], r['geometry3d'], r['color'], r['selection'], r['meta']
        A, MU = ACCENT, MUTED
        rows = []

        def sec(title):
            rows.append(f"<tr><td colspan=2 style='padding-top:14px'><font color='{A}'><b>{title}</b></font></td></tr>")

        def kv(k, v):
            rows.append(f"<tr><td width='46%'><font color='{MU}'>{k}</font></td><td><b>{v}</b></td></tr>")

        # hero
        yaw = g['yaw_deg']
        hero_m = d.get('smoothed_m', d['median_m'])
        hero = (
            f"<div style='padding:12px 14px 2px 14px'>"
            f"<span style='font-size:24pt; font-weight:700; color:{A}'>{hero_m:.3f} m</span><br>"
            f"<font color='{MU}'>live distance · 3-frame median · raw {d['median_m']:.3f} m · "
            f"{d['object_px']} px ({d['valid_pct']:.0f}% valid)</font><br>"
            f"<span style='font-size:11pt'><b>{c['name']}</b> {self._sw(c['mean_rgb'], 2)} "
            f"<font color='{MU}'>{c['mean_hex']}</font></span>"
            f"</div>"
        )

        sec('DISTANCE · depth cluster (background suppressed)')
        kv('median (robust)', f"{d['median_m']:.3f} m")
        kv('smoothed (3-frame median)', f"{d.get('smoothed_m', d['median_m']):.3f} m")
        kv('trimmed mean (p5–p95)', f"{d['mean_trimmed_m']:.3f} m")
        kv('mean / std', f"{d['mean_m']:.3f} ± {d['std_m']:.3f} m")
        kv('MAD (σ robust)', f"{d['mad_m']:.3f} m  (σ ≈ {d['sigma_robust_m']:.3f})")
        kv('percentiles p5 / p25 / p75 / p95', f"{d['p5_m']:.3f} / {d['p25_m']:.3f} / {d['p75_m']:.3f} / {d['p95_m']:.3f} m")
        kv('range p1 – p99', f"{d['p1_m']:.3f} – {d['p99_m']:.3f} m")
        kv('cluster band', f"±{d['cluster_tolerance_mm']:.0f} mm around {d['median_m']*1000:.0f} mm")
        kv('valid pixels', f"{d['valid_px']} / {int(round(d['valid_px']*100.0/max(d['valid_pct'], 1e-9)))}  ({d['valid_pct']:.1f}%)")
        kv('object pixels', f"{d['object_px']}  ({d['object_pct_of_valid']:.1f}% of valid)")
        kv('raw ROI p5 / p50 / p95', f"{d['roi_p5_mm']/1000:.3f} / {d['roi_median_mm']/1000:.3f} / {d['roi_p95_mm']/1000:.3f} m")

        sec('3-D GEOMETRY · back-projected with depth intrinsics')
        cx3, cy3, cz3 = g['centroid_xyz_m']
        kv('centroid X, Y, Z', f"({cx3:+.3f}, {cy3:+.3f}, {cz3:.3f}) m")
        kv('euclidean distance', f"{g['euclidean_dist_m']:.3f} m")
        kv('real-world size W × H × T', f"{g['width_m']:.3f} × {g['height_m']:.3f} × {g['thickness_m']:.3f} m")
        if g['obb_major_m'] is not None:
            kv('oriented bbox major × minor', f"{g['obb_major_m']:.3f} × {g['obb_minor_m']:.3f} m")
            kv('yaw (image-plane orientation)', f"{yaw:+.1f}°")
        kv('nearest / farthest (p2 / p98)', f"{g['dist_nearest_m']:.3f} / {g['dist_farthest_m']:.3f} m")
        kv('size from bbox × fx', f"{g['size_from_bbox_m'][0]:.3f} × {g['size_from_bbox_m'][1]:.3f} m")
        kv('3-D points used', f"{g['points_used']}")

        sec('COLOUR · object pixels only')
        mr, md = c['mean_rgb'], c['median_rgb']
        kv('mean RGB', f"{self._sw(mr, 2)}  ({mr[0]:.0f}, {mr[1]:.0f}, {mr[2]:.0f})  <font color='{MU}'>{c['mean_hex']}</font>")
        kv('median RGB', f"{self._sw(md, 2)}  ({md[0]:.0f}, {md[1]:.0f}, {md[2]:.0f})")
        kv('mean HSV', f"H {c['mean_hsv'][0]:.0f}°  S {c['mean_hsv'][1]*100:.0f}%  V {c['mean_hsv'][2]*100:.0f}%")
        kv('std S / V', f"{c['std_s']*100:.0f}% / {c['std_v']*100:.0f}%")
        kv('CIELAB mean', f"L* {c['lab_mean'][0]:.1f}  a* {c['lab_mean'][1]:+.1f}  b* {c['lab_mean'][2]:+.1f}")
        kv('hue diversity (entropy 0–1)', f"{c['hue_entropy']:.3f}")
        kv('colour name', f"<b>{c['name']}</b>")
        for dc in c['dominant']:
            kv(f"dominant {dc['pct']:.0f}% · {dc['name']}", f"{self._sw(dc['rgb'], 2)}  ({dc['rgb'][0]}, {dc['rgb'][1]}, {dc['rgb'][2]})  <font color='{MU}'>{dc['hex']}</font>")

        sec('SELECTION')
        kv('bbox RGB px (x0,y0)–(x1,y1)', f"({s['bbox_rgb_px'][0]},{s['bbox_rgb_px'][1]}) – ({s['bbox_rgb_px'][2]},{s['bbox_rgb_px'][3]})")
        kv('bbox depth px', f"({s['bbox_depth_px'][0]},{s['bbox_depth_px'][1]}) – ({s['bbox_depth_px'][2]},{s['bbox_depth_px'][3]})")
        kv('size / center px', f"{s['size_px'][0]} × {s['size_px'][1]}  @ ({s['center_px'][0]}, {s['center_px'][1]})")
        kv('center normalised', f"({s['center_norm'][0]:.3f}, {s['center_norm'][1]:.3f})")
        kv('area', f"{s['area_px']} px²  ({s['area_pct']:.2f}% of frame)")

        sec('META')
        kv('RGB · depth size', f"{m['rgb_size'][0]}×{m['rgb_size'][1]} · {m['depth_size'][0]}×{m['depth_size'][1]}  (aligned: {m['depth_aligned_to_rgb']})")
        kv('depth intrinsics fx, fy, cx, cy', f"{m['K_depth']['fx']:.1f}, {m['K_depth']['fy']:.1f}, {m['K_depth']['cx']:.1f}, {m['K_depth']['cy']:.1f}")
        kv('ROS stamp', f"{m['stamp_sec']}")
        kv('wall time', f"{m['wall_iso']}")
        if getattr(self, '_last_png', None):
            rows.append(f"<tr><td colspan=2 style='padding-top:10px'><font color='{MU}' size='-1'>saved {os.path.basename(self._last_png)}</font></td></tr>")

        table = ("<table width='100%' cellspacing='0' cellpadding='2' border='0'>" + ''.join(rows) + "</table>")
        return (f"<div style='font-size:9.5pt'>" + hero + table + "</div>")

    # -------------------------------------------------------- recording
    def _toggle_record(self):
        if self._rec is not None:
            self._stop_record()
        else:
            self._start_record()

    def _start_record(self):
        if self.node is None:
            return
        with self.node.lock:
            rgb, depth = self.node.rgb, self.node.depth
        if rgb is None or depth is None:
            self.btn_rec.setChecked(False)
            self._set_status('cannot record: no frames yet')
            return
        rec_root = os.path.join(self.base_dir, 'recordings')
        os.makedirs(rec_root, exist_ok=True)
        rec_dir = os.path.join(rec_root, 'rec_' + _stamp_str())
        os.makedirs(os.path.join(rec_dir, 'selections'), exist_ok=True)
        self._rec_dir = rec_dir
        self._rec_wall0 = time.time()
        self._rec_frames_logged = 0
        self._rec_depth_counter_used = -1
        rec = Recorder(rec_dir, (rgb.shape[1], rgb.shape[0]), (depth.shape[1], depth.shape[0]))
        rec.start()
        self._rec = rec
        self.btn_rec.setChecked(True)
        self.btn_rec.setText('■  STOP  (R)')
        self.pill_rec.setVisible(True)
        K = self.node.k_depth()
        info = {
            'app': APP_TITLE, 'started': _iso_now(), 'nominal_container_fps': NOMINAL_REC_FPS,
            'rgb': {'width': int(rgb.shape[1]), 'height': int(rgb.shape[0]),
                    'file': 'rgb.mp4', 'codec': 'h264 (libx264, crf 18, veryfast, yuv420p)'},
            'depth': {'width': int(depth.shape[1]), 'height': int(depth.shape[0]),
                      'file': 'depth.mkv', 'codec': 'ffv1 lossless, 16-bit gray, millimetres',
                      'invalid': '0 and >=20000'},
            'K_depth': K, 'note': 'real per-frame ROS stamps are in frames.jsonl (stamp t_rgb)',
            'baseline_m': 0.07, 'canonical': 'depth aligned to RGB frame',
        }
        with open(os.path.join(rec_dir, 'session.json'), 'w') as fh:
            json.dump(info, fh, indent=2)
        self._session_info = info
        self._set_status(f'recording → {rec_dir}')

    def _stop_record(self):
        rec = self._rec
        if rec is None:
            return
        rec.stop()
        self._rec = None
        self.btn_rec.setChecked(False)
        self.btn_rec.setText('●  REC  (R)')
        self.pill_rec.setVisible(False)
        dur = (rec.t_stop or time.time()) - rec.t0
        info = getattr(self, '_session_info', {})
        info.update({
            'stopped': _iso_now(), 'frames': rec.frames_written, 'dropped': rec.dropped,
            'duration_s': round(dur, 2),
            'effective_fps': round(rec.frames_written / dur, 2) if dur > 0 else None,
            'error': rec.error,
            'files': {f: (os.path.getsize(os.path.join(self._rec_dir, f))
                          if os.path.exists(os.path.join(self._rec_dir, f)) else 0)
                      for f in ('rgb.mp4', 'depth.mkv', 'frames.jsonl')},
        })
        try:
            with open(os.path.join(self._rec_dir, 'session.json'), 'w') as fh:
                json.dump(info, fh, indent=2)
        except OSError:
            pass
        self._set_status(f'recording saved → {self._rec_dir}  ({rec.frames_written} frames, {dur:.1f} s)')
        self._rec_dir = None

    # ------------------------------------------------------------ misc
    def _clear_all(self):
        self.rgb_view.clear_selection()
        self.depth_view.clear_selection()
        self._sel_norm = None
        self._result = None
        self._live_enabled = False
        self._live_pending = False
        self.pill_trk.setVisible(False)
        self.analyzer.submit(('stop',))
        self.info.setHtml(self._intro_html())
        self._set_status('selection cleared')

    def _copy_json(self):
        if self._result:
            QtWidgets.QApplication.clipboard().setText(json.dumps(self._result, indent=2))
            self._set_status('measurement JSON copied to clipboard')

    def keyPressEvent(self, ev):
        k = ev.key()
        if k in (QtCore.Qt.Key.Key_Q, QtCore.Qt.Key.Key_Escape):
            self.close()
        elif k == QtCore.Qt.Key.Key_R:
            self._toggle_record()
        elif k == QtCore.Qt.Key.Key_C:
            self._clear_all()

    def closeEvent(self, ev):
        try:
            self.ros_pub.stop()
        except Exception:
            pass
        if not getattr(self, '_user_closed', False):
            self._user_closed = True
        for tname in ('tick_timer', 'slow_timer', '_st_wait'):
            t = getattr(self, tname, None)
            if t is not None:
                try:
                    t.stop()
                except Exception:
                    pass
        if self._rec is not None:
            self._stop_record()
        try:
            self.analyzer.stop()
        except Exception:
            pass
        try:
            if self.node is not None:
                self.node.destroy_node()
                rclpy.shutdown()
        except Exception:
            pass
        self._stop_driver_if_spawned()
        ev.accept()

    # -------------------------------------------------------- selftest
    def _run_selftest(self):
        """Drive the real UI: synthetic drag, wait for the measurement, record 4 s, screenshot."""
        self._st_stage = 0
        self._st_t0 = time.time()
        self._st_wait = QtCore.QTimer(self)
        self._st_wait.timeout.connect(self._selftest_tick)
        self._st_wait.start(500)

    def _selftest_tick(self):
        now = time.time()
        st = self._st_stage
        if st == 0:
            if self.node is None or self.node.rgb is None or self.node.depth is None:
                if now - self._st_t0 > 45:
                    print('SELFTEST_FAIL no frames', flush=True)
                    self.close()
                return
            self._st_t0 = now
            self._st_stage = 1
            self._st_at = now + 1.0
            print('SELFTEST stage 1: frames received', flush=True)
        elif st == 1 and now >= self._st_at:
            v = self.rgb_view
            r = v._fit()
            p0 = QtCore.QPointF(r.x() + r.width() * 0.36, r.y() + r.height() * 0.32)
            p1 = QtCore.QPointF(r.x() + r.width() * 0.64, r.y() + r.height() * 0.62)
            for typ, pt in ((QtCore.QEvent.Type.MouseButtonPress, p0),
                            (QtCore.QEvent.Type.MouseMove, p1),
                            (QtCore.QEvent.Type.MouseButtonRelease, p1)):
                gpt = QtCore.QPointF(v.mapToGlobal(pt.toPoint()))
                ev = QtGui.QMouseEvent(typ, pt, gpt, QtCore.Qt.MouseButton.LeftButton,
                                       QtCore.Qt.MouseButton.LeftButton,
                                       QtCore.Qt.KeyboardModifier.NoModifier)
                if typ == QtCore.QEvent.Type.MouseButtonPress:
                    v.mousePressEvent(ev)
                elif typ == QtCore.QEvent.Type.MouseMove:
                    v.mouseMoveEvent(ev)
                else:
                    v.mouseReleaseEvent(ev)
            print('SELFTEST stage 2: synthetic drag emitted', flush=True)
            self._st_stage = 2
            self._st_at = now + 2.5
        elif st == 2 and now >= self._st_at:
            if self._result is None:
                print('SELFTEST_WAIT measurement pending', flush=True)
                self._st_at = now + 1.0
                if now - self._st_t0 > 25:
                    print('SELFTEST_FAIL no measurement', flush=True)
                    self.close()
                return
            print('SELFTEST stage 3: result=' + json.dumps(self._result), flush=True)
            self._start_record()
            self._st_rec_dir = self._rec_dir
            self._st_stage = 3
            self._st_at = now + 5.0
        elif st == 3 and now >= self._st_at:
            trk = (self._result or {}).get('tracking') or {}
            print(f'SELFTEST_LIVE live_updates={self._live_count} '
                  f'dist={((self._result or {}).get("depth") or {}).get("median_m")} '
                  f'bbox={trk.get("bbox_norm")} tracker={trk.get("tracker")} lost={trk.get("lost")}',
                  flush=True)
            self._stop_record()
            print(f'SELFTEST stage 4: recording stopped dir={self._st_rec_dir}', flush=True)
            self._st_stage = 4
            self._st_at = now + 2.5
        elif st == 4 and now >= self._st_at:
            os.makedirs(self.meas_dir, exist_ok=True)
            shot = os.path.join(self.meas_dir, 'selftest_ui.png')
            self.grab().save(shot)
            rec_dir = self._st_rec_dir
            info = {}
            try:
                with open(os.path.join(rec_dir, 'session.json')) as fh:
                    info = json.load(fh)
            except Exception:
                pass
            print('SELFTEST_OK shot=' + shot + ' rec_dir=' + str(rec_dir), flush=True)
            print('SELFTEST_SESSION ' + json.dumps(info), flush=True)
            self._st_wait.stop()
            self.close()


class _NullCtx:
    def __enter__(self):
        return None

    def __exit__(self, *a):
        return False


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description='OAK-D Object Inspector (ROS 2 + PyQt6, single file)')
    ap.add_argument('--out', default=None,
                    help='base directory for recordings/ and measurements/ (default: folder of this script)')
    ap.add_argument('--res', choices=('fullres', '1080p'), default='1080p',
                    help='driver resolution to use when the app auto-starts the driver '
                         '(1080p = 1920x1080 RGB + filtered aligned depth @~22 fps, default and '
                         'recommended; fullres = 4000x3000 RGB + upscaled depth @~5 fps, stresses '
                         'the device: stereo alignment errors and firmware crashes were observed)')
    ap.add_argument('--no-driver', action='store_true', help='never auto-start the OAK driver')
    ap.add_argument('--selftest', action='store_true', help='automated UI self-test, then exit')
    args = ap.parse_args()

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    win = InspectorWindow(args)
    rc = app.exec()
    sys.exit(rc)


if __name__ == '__main__':
    main()
