#!/usr/bin/env python3
"""Dual Object Inspector — RealSense D415 + OAK-D depth in ONE window, with live object tracking.

What it does
------------
* One window, two columns:
    left  = Intel RealSense D415 (pyrealsense2, direct USB)
    right = Luxonis OAK-D         (ROS 2 topics /oak/rgb/image_raw + /oak/stereo/image_raw)
  Each column shows RGB (top) and the aligned, colourised DEPTH (bottom).
* Drag a rectangle (or single click) on ANY of the four views to select an object in that
  camera.  The object is then tracked live by the shared multi-cue tracker (viewer/object_tracker.py:
  depth + HSV colour + SIFT + NCC + Kalman); the box and the robust distance follow it.
  Right-click / `C` clears that camera's selection.  `Q` / `Esc` quits.
* Distance = robust median depth of the tracked object (3-frame median while stable), shown
  big under each camera, with the winning cue (`depth+color`, `depth`, `color`, `sift`, `ncc`,
  `hold`, `lost`).
* The OAK-D feed is read straight from the depthai ROS 2 driver topics (no cv_bridge needed).
  If no `/oak/*` images arrive and a Luxonis USB device (vendor 03e7) is present, the app starts
  `depthai_ros_driver` itself with the filtered parameter set from viewer/oak_driver_params.py
  (`--no-oak-driver` disables that).  The RealSense panel simply reports when the D415 is absent.

Run
---
    bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh
    bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh --selftest
    /home/farshid/.venv/bin/python viewer/dual_object_inspector.py --out DIR --no-oak-driver

The launcher sources /opt/ros/lyrical/setup.bash when present so rclpy is importable in the
venv (empy/pyyaml/lark are installed there for that).
"""
import argparse
import math
import os
import sys
import threading
import time

import cv2
import numpy as np
from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from object_tracker import MultiCueTracker          # noqa: E402
from oak_driver_params import (usb_present, driver_running, start_driver,  # noqa: E402
                               stop_driver, detect_oak_model, model_cfg)
from realsense_object_inspector import (            # noqa: E402
    ImageView, RealSenseGrabber, colorize_depth, ACCENT, MUTED, BG, PANEL, LINE)

APP_TITLE = 'DUAL OBJECT INSPECTOR — RealSense D415 · OAK-D'
CAM_NAMES = {'rs': 'REALSENSE D415', 'oak': 'OAK-D  (/oak/* ROS 2)'}
CAM_ACCENT = {'rs': '#2ee6a6', 'oak': '#ffb84d'}
DISPLAY_DEPTH_MAX_W = 960            # depth preview is downscaled to this width before colourising


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def robust_z_mm(depth_mm, sel):
    """Robust object distance (mm) on a normalised selection + valid-pixel %.

    Peak of the 25 mm depth histogram (background suppression), then the median of the
    +-5 % band around that peak.  Returns (None, valid_pct) when there is not enough depth.
    """
    H, W = depth_mm.shape[:2]
    x0, x1 = sorted((float(sel[0]), float(sel[2])))
    y0, y1 = sorted((float(sel[1]), float(sel[3])))
    px0, px1 = max(0, int(x0 * W)), min(W, int(math.ceil(x1 * W)))
    py0, py1 = max(0, int(y0 * H)), min(H, int(math.ceil(y1 * H)))
    if px1 - px0 < 4 or py1 - py0 < 4:
        return None, 0.0
    roi = depth_mm[py0:py1, px0:px1].astype(np.float32)
    valid = (roi > 80.0) & (roi < 20000.0)
    n_valid = int(valid.sum())
    valid_pct = 100.0 * n_valid / float(roi.size)
    if n_valid < 30:
        return None, valid_pct
    v = roi[valid]
    if v.size >= 200:
        bins = np.arange(80.0, 20025.0, 25.0)
        hist, edges = np.histogram(v, bins=bins)
        if hist.max() > 0:
            k = int(np.argmax(hist))
            peak = 0.5 * (edges[k] + edges[k + 1])
            band = v[np.abs(v - peak) <= max(0.05 * peak, 40.0)]
            if band.size >= 30:
                return float(np.median(band)), valid_pct
    return float(np.median(v)), valid_pct


def _small_depth(depth_mm, max_w=DISPLAY_DEPTH_MAX_W):
    """Downscale a depth map for display (nearest neighbour keeps the mm values exact)."""
    h, w = depth_mm.shape[:2]
    if w <= max_w:
        return depth_mm
    nh = max(1, int(round(h * max_w / float(w))))
    return cv2.resize(depth_mm, (max_w, nh), interpolation=cv2.INTER_NEAREST)


# --------------------------------------------------------------------------- #
# OAK-D ROS 2 bridge (no cv_bridge: the image is decoded straight from msg.data)
# --------------------------------------------------------------------------- #
def make_oak_bridge():
    """Returns (node, error).  node is None when rclpy / ROS 2 is unavailable."""
    try:
        import rclpy
        from rclpy.node import Node
        from rclpy.qos import (QoSProfile, ReliabilityPolicy, HistoryPolicy,
                               DurabilityPolicy)
        from sensor_msgs.msg import Image
    except Exception as exc:                       # ROS not sourced
        return None, f'{type(exc).__name__}: {exc}'

    class OakBridge(Node):
        """Subscribes to the depthai driver image topics and keeps the latest pair."""

        def __init__(self):
            super().__init__('dual_object_inspector_oak')
            self.lock = threading.Lock()
            self.rgb = None
            self.depth = None
            self.rgb_count = 0
            self.depth_count = 0
            self.rgb_times = []
            self.depth_times = []
            self.spin_once = lambda: rclpy.spin_once(self, timeout_sec=0.0)
            qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                             history=HistoryPolicy.KEEP_LAST,
                             durability=DurabilityPolicy.VOLATILE)
            self.create_subscription(Image, '/oak/rgb/image_raw', self._on_rgb, qos)
            self.create_subscription(Image, '/oak/stereo/image_raw', self._on_depth, qos)

        def _on_rgb(self, msg):
            try:
                enc = (msg.encoding or '').lower()
                h, w, step = int(msg.height), int(msg.width), int(msg.step)
                if h <= 0 or w <= 0:
                    return
                if enc in ('bgr8', 'rgb8'):
                    rows = np.frombuffer(msg.data, np.uint8).reshape(h, step)
                    img = rows[:, :w * 3].reshape(h, w, 3).copy()
                    if enc == 'rgb8':
                        img = img[:, :, ::-1].copy()
                elif enc == 'mono8':
                    rows = np.frombuffer(msg.data, np.uint8).reshape(h, step)
                    img = cv2.cvtColor(rows[:, :w].copy(), cv2.COLOR_GRAY2BGR)
                else:
                    return
            except Exception:
                return
            now = time.time()
            with self.lock:
                self.rgb = img
                self.rgb_count += 1
                self.rgb_times = (self.rgb_times + [now])[-40:]

        def _on_depth(self, msg):
            try:
                enc = (msg.encoding or '').lower()
                h, w, step = int(msg.height), int(msg.width), int(msg.step)
                if h <= 0 or w <= 0:
                    return
                if enc in ('16uc1', 'mono16'):
                    rows = np.frombuffer(msg.data, np.uint16).reshape(h, step // 2)
                    img = rows[:, :w].copy()
                elif enc == '32fc1':
                    rows = np.frombuffer(msg.data, np.float32).reshape(h, step // 4)
                    f = np.nan_to_num(rows[:, :w], copy=True) * 1000.0
                    img = np.clip(f, 0, 65535).astype(np.uint16)
                else:
                    return
            except Exception:
                return
            now = time.time()
            with self.lock:
                self.depth = img
                self.depth_count += 1
                self.depth_times = (self.depth_times + [now])[-40:]

        @staticmethod
        def _rate(ts):
            if len(ts) < 2:
                return 0.0
            dt = ts[-1] - ts[0]
            return (len(ts) - 1) / dt if dt > 0 else 0.0

        def rgb_fps(self):
            with self.lock:
                return self._rate(self.rgb_times)

        def depth_fps(self):
            with self.lock:
                return self._rate(self.depth_times)

        def snapshot(self):
            with self.lock:
                return (self.rgb, self.depth, self.rgb_count, self.depth_count)

    try:
        node = OakBridge()
        return node, None
    except Exception as exc:
        return None, f'{type(exc).__name__}: {exc}'


# --------------------------------------------------------------------------- #
# tracking worker (one per camera, keeps only the newest frame -> no lag)
# --------------------------------------------------------------------------- #
class TrackWorker(QtCore.QThread):
    """Runs the MultiCueTracker for one camera; emits dicts on `result`."""

    result = QtCore.pyqtSignal(str, object)

    def __init__(self, key):
        super().__init__()
        self.key = key
        self._pending = None
        self._lock = threading.Lock()
        self._ev = threading.Event()
        self._stop = False
        self.tracker = None
        self._z_hist = []

    # -- jobs (called from the GUI thread) --------------------------------
    def start_tracking(self, rgb, depth, sel):
        with self._lock:
            self._pending = ('init', rgb, depth, tuple(sel))
        self._ev.set()

    def submit(self, rgb, depth):
        with self._lock:
            if self._pending is not None and self._pending[0] == 'init':
                return                       # wait until the initial selection is set up
            self._pending = ('live', rgb, depth, None)
        self._ev.set()

    def clear(self):
        with self._lock:
            self._pending = ('clear', None, None, None)
        self._ev.set()

    def stop(self):
        self._stop = True
        self._ev.set()

    # -- worker loop -------------------------------------------------------
    def run(self):
        while not self._stop:
            self._ev.wait(0.08)
            self._ev.clear()
            with self._lock:
                job = self._pending
                self._pending = None
            if job is None:
                continue
            kind, rgb, depth, sel = job
            try:
                if kind == 'clear':
                    self.tracker = None
                    self._z_hist = []
                    self.result.emit(self.key, {'kind': 'cleared'})
                elif kind == 'init':
                    z0, valid_pct = robust_z_mm(depth, sel)
                    if z0 is None:
                        self.result.emit(self.key, {'kind': 'error',
                                                    'error': 'not enough valid depth in the selection'})
                        continue
                    self.tracker = MultiCueTracker()
                    self.tracker.init(rgb, depth, sel, z0)
                    self._z_hist = [z0 / 1000.0]
                    self.result.emit(self.key, {
                        'kind': 'track', 'live': False, 'bbox': list(sel), 'z_m': z0 / 1000.0,
                        'source': 'init', 'lost': False, 'held': False, 'valid_pct': valid_pct})
                elif kind == 'live':
                    if self.tracker is None:
                        continue
                    det = self.tracker.update(rgb, depth)
                    if det is None:
                        continue
                    z_m = self._smooth(det)
                    self.result.emit(self.key, {
                        'kind': 'track', 'live': True, 'bbox': list(det['bbox']),
                        'z_m': z_m, 'source': det['source'], 'lost': bool(det['lost']),
                        'held': bool(det['held']), 'z_measured': bool(det.get('z_measured'))})
            except Exception as exc:
                self.result.emit(self.key, {'kind': 'error',
                                            'error': f'{type(exc).__name__}: {exc}'})

    def _smooth(self, det):
        """3-frame median distance while stable; follow raw while really moving."""
        if det.get('z_measured'):
            z = float(det['z_mm']) / 1000.0
            self._z_hist = (self._z_hist + [z])[-3:]
            if max(self._z_hist) - min(self._z_hist) > 0.12 * float(np.median(self._z_hist)):
                return z
            return float(np.median(self._z_hist))
        return float(det['z_mm']) / 1000.0


class SelectView(ImageView):
    """ImageView + a signal when the user right-clicks (clear selection)."""

    cleared = QtCore.pyqtSignal()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.RightButton:
            self.cleared.emit()
        super().mousePressEvent(ev)


# --------------------------------------------------------------------------- #
# main window
# --------------------------------------------------------------------------- #
class DualWindow(QtWidgets.QMainWindow):
    def __init__(self, args):
        super().__init__()
        self.args = args
        here = os.path.dirname(os.path.abspath(__file__))
        base = os.path.abspath(args.out) if args.out else os.path.dirname(here)
        self.meas_dir = os.path.join(base, 'measurements')
        os.makedirs(self.meas_dir, exist_ok=True)
        self.setWindowTitle(APP_TITLE)
        self.resize(1700, 1050)
        self.setStyleSheet(f'QMainWindow {{ background: {BG}; }}'
                           f'QWidget {{ color: #d8e0ee; font-size: 10pt; }}')

        # ---- state per camera ----
        self.views = {}
        self.lbl_dist = {}
        self.lbl_info = {}
        self.lbl_head = {}
        self.sel = {k: {'active': False, 'rect': None, 'live_count': 0, 'last': None,
                        'status': ''} for k in ('rs', 'oak')}
        self._last_depth = {'rs': None, 'oak': None}
        self._last_shapes = {'rs': None, 'oak': None}
        self.rs_grabber = None
        self.rs_hw = ''
        self.rs_status = ''
        self.oak_node = None
        self.oak_error = ''
        self.oak_status = ''
        self.oak_model = None            # detected board model (e.g. OAK-D-LITE)
        self._oak_driver_proc = None
        self._oak_driver_tried = False
        self._t0 = time.time()
        self._rs_last_rc = -1
        self._oak_last_rc = -1
        self._rs_last_dc = -1
        self._oak_last_dc = -1
        self._rs_last_rgb = None

        # ---- UI ----
        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        v = QtWidgets.QVBoxLayout(root)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(6)

        top = QtWidgets.QHBoxLayout()
        ttl = QtWidgets.QLabel('DUAL OBJECT INSPECTOR')
        ttl.setStyleSheet(f'color:{ACCENT}; font-weight:700; font-size:12pt; letter-spacing:1px;')
        top.addWidget(ttl)
        top.addStretch(1)
        self.lbl_ros = QtWidgets.QLabel('')
        self.lbl_ros.setStyleSheet(f'color:{MUTED}; font-size:9pt;')
        top.addWidget(self.lbl_ros)
        v.addLayout(top)

        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        for c, key in enumerate(('rs', 'oak')):
            grid.setColumnStretch(c, 1)
            head = QtWidgets.QLabel(CAM_NAMES[key])
            head.setStyleSheet(f'color:{CAM_ACCENT[key]}; font-weight:700; font-size:11pt;')
            self.lbl_head[key] = head
            grid.addWidget(head, 0, c)
            rgb_view = SelectView(f'{CAM_NAMES[key].split()[0]} · RGB',
                                  'waiting for frames …')
            rgb_view.setMinimumSize(460, 280)
            dep_view = SelectView(f'{CAM_NAMES[key].split()[0]} · DEPTH  (0.2–8 m, aligned)',
                                  'waiting for depth …')
            dep_view.setMinimumSize(460, 280)
            self.views[key] = {'rgb': rgb_view, 'depth': dep_view}
            grid.addWidget(rgb_view, 1, c)
            grid.addWidget(dep_view, 2, c)
            dist = QtWidgets.QLabel('— m')
            dist.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            dist.setStyleSheet(f'color:{CAM_ACCENT[key]}; font-size:22pt; font-weight:700;'
                               f' padding:2px 4px;')
            self.lbl_dist[key] = dist
            grid.addWidget(dist, 3, c)
            info = QtWidgets.QLabel('no selection — drag on a view to select an object')
            info.setStyleSheet(f'color:{MUTED}; font-size:9.5pt;')
            self.lbl_info[key] = info
            grid.addWidget(info, 4, c)
            rgb_view.selectionMade.connect(lambda s, k=key: self._on_selection(k, s))
            dep_view.selectionMade.connect(lambda s, k=key: self._on_selection(k, s))
            rgb_view.cleared.connect(lambda k=key: self._clear(k))
            dep_view.cleared.connect(lambda k=key: self._clear(k))
        v.addLayout(grid, 1)

        self.lbl_status = QtWidgets.QLabel(
            'drag on any RGB or depth view = select & track an object · single click = quick box · '
            'right-click / C = clear · Q / Esc = quit')
        self.lbl_status.setStyleSheet(f'color:{MUTED}; font-size:9pt;')
        v.addWidget(self.lbl_status)

        # ---- workers ----
        self.workers = {}
        for key in ('rs', 'oak'):
            w = TrackWorker(key)
            w.result.connect(self._on_track_result)
            w.start()
            self.workers[key] = w

        # ---- cameras ----
        self._start_realsense()
        self._start_oak()

        # ---- timers ----
        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)
        self._slow = QtCore.QTimer(self)
        self._slow.timeout.connect(self._slow_tick)
        self._slow.start(500)
        if args.selftest:
            self._run_selftest()

    # ------------------------------------------------------------ cameras
    def _start_realsense(self):
        try:
            import pyrealsense2 as rs
            devs = list(rs.context().devices)
        except Exception as exc:
            self.rs_status = f'RealSense unavailable: {exc}'
            self._show_placeholder('rs', self.rs_status)
            return
        if not devs:
            self.rs_status = 'no RealSense device — plug the D415 (USB3) and restart'
            self._show_placeholder('rs', self.rs_status)
            return
        try:
            self.rs_hw = (f"{devs[0].get_info(rs.camera_info.name)} · USB "
                          f"{devs[0].get_info(rs.camera_info.usb_type_descriptor)} · fw "
                          f"{devs[0].get_info(rs.camera_info.firmware_version)}")
        except Exception:
            self.rs_hw = 'RealSense'
        self.rs_status = 'starting RealSense …'
        self.rs_grabber = RealSenseGrabber(color_wh=(1920, 1080), depth_wh=(1280, 720), fps=30)
        self.rs_grabber.start()

    def _start_oak(self):
        node, err = make_oak_bridge()
        if node is None:
            self.oak_error = err or 'rclpy unavailable'
            self.oak_status = ('ROS 2 unavailable (' + self.oak_error + ') — '
                               'start with start_dual_inspector.sh')
            self._show_placeholder('oak', self.oak_status)
            return
        self.oak_node = node
        self.oak_status = 'waiting for /oak/rgb/image_raw …'
        self._show_placeholder('oak', 'waiting for /oak/rgb/image_raw + /oak/stereo/image_raw …')

    def _show_placeholder(self, key, text):
        for v in self.views[key].values():
            if text:
                v.placeholder = text
            v.set_hint('')

    # ------------------------------------------------------------ frames
    def _tick(self):
        # RealSense
        g = self.rs_grabber
        if g is not None:
            with g.lock:
                rc, dc = g.rgb_count, g.depth_count
                rgb, depth = g.rgb, g.depth
            if g.error and rc == 0:
                if self.rs_status != ('RealSense: ' + g.error):
                    self.rs_status = 'RealSense: ' + g.error
                    self._show_placeholder('rs', self.rs_status)
            if rc != self._rs_last_rc and rgb is not None:
                self._rs_last_rc = rc
                self._feed('rs', rgb, depth)
        # OAK (spin rclpy once per tick)
        node = self.oak_node
        if node is not None:
            try:
                node.spin_once()
            except Exception:
                pass
            rgb, depth, rc, dc = node.snapshot()
            if rc != self._oak_last_rc and rgb is not None:
                self._oak_last_rc = rc
                self._feed('oak', rgb, depth)

    def _feed(self, key, rgb, depth):
        views = self.views[key]
        views['rgb'].set_frame(rgb)
        self._last_shapes[key] = rgb.shape[:2]
        if depth is not None:
            self._last_depth[key] = depth
            views['depth'].set_frame(colorize_depth(_small_depth(depth)))
        if self.sel[key]['active'] and depth is not None:
            work = self.workers[key]
            try:
                work.submit(rgb.copy(), depth.copy())
            except Exception:
                pass

    # ------------------------------------------------------------ selection
    def _on_selection(self, key, sel):
        if key == 'rs':
            g = self.rs_grabber
            if g is None:
                return
            with g.lock:
                rgb, depth = g.rgb, g.depth
            if rgb is None or depth is None:
                self.lbl_info[key].setText('no frames yet')
                return
        else:
            node = self.oak_node
            if node is None:
                self.lbl_info[key].setText('ROS 2 / OAK-D not available')
                return
            rgb, depth, _, _ = node.snapshot()
            if rgb is None or depth is None:
                self.lbl_info[key].setText('no OAK frames yet')
                return
        sel = tuple(float(v) for v in sel)
        self.sel[key].update({'active': True, 'rect': sel, 'live_count': 0, 'last': None})
        for v in self.views[key].values():
            v.set_selection(sel, 'measuring …')
        self.lbl_dist[key].setText('… m')
        self.lbl_info[key].setText('initialising tracker …')
        print(f'SELECT {key} {[round(v, 4) for v in sel]}', flush=True)
        self.workers[key].start_tracking(rgb.copy(), depth.copy(), sel)

    def _clear(self, key):
        self.sel[key].update({'active': False, 'rect': None, 'live_count': 0, 'last': None})
        self.workers[key].clear()
        for v in self.views[key].values():
            v.clear_selection()
        self.lbl_dist[key].setText('— m')
        self.lbl_info[key].setText('no selection — drag on a view to select an object')

    def _on_track_result(self, key, res):
        kind = res.get('kind')
        if kind == 'cleared':
            return
        if kind == 'error':
            print(f'TRACK ERROR {key}: {res.get("error")}', flush=True)
            if self.sel[key].get('last') is None:
                # failed before tracking ever started -> drop the selection
                self.sel[key].update({'active': False, 'rect': None})
                for v in self.views[key].values():
                    v.clear_selection()
                self.lbl_dist[key].setText('— m')
            self.lbl_info[key].setText('selection failed: ' + str(res.get('error')))
            return
        if kind != 'track':
            return
        st = self.sel[key]
        st['last'] = res
        if res.get('live'):
            st['live_count'] += 1
        bbox = res['bbox']
        z = float(res['z_m'])
        src = res.get('source') or ''
        lost = bool(res.get('lost'))
        if src == 'init':
            label = f'{z:.2f} m  ·  tracking…'
        elif lost:
            label = f'{z:.2f} m  ·  LOST'
        elif src == 'hold':
            label = f'{z:.2f} m  ·  hold'
        else:
            label = f'{z:.2f} m  ·  {src}'
        self.views[key]['rgb'].set_selection(bbox, label)
        self.views[key]['depth'].set_selection(bbox, f'{z:.2f} m')
        self.lbl_dist[key].setText(f'{z:.2f} m')
        state = ('LOST' if lost else ('hold' if src == 'hold' else
                                      ('tracking' if src != 'init' else 'measuring')))
        self.lbl_info[key].setText(
            f'{state} · cue {src} · {st["live_count"]} updates'
            + ('' if res.get('z_measured', True) else ' · depth not measured (holding)'))

    # ------------------------------------------------------------ periodic
    def _slow_tick(self):
        now = time.time()
        # RealSense info
        if self.rs_grabber is not None:
            with self.rs_grabber.lock:
                rts = self.rs_grabber.rgb_count
                dcc = self.rs_grabber.depth_count
                pc = list(self.rs_grabber.rgb_times[-20:])
                pd = list(self.rs_grabber.depth_times[-20:])
            rf = _rate(pc)
            df = _rate(pd)
            if rts > 0:
                shape = self._last_shapes['rs']
                dref = self._last_depth['rs']
                vp = _valid_pct(dref)
                self.lbl_head['rs'].setText(f'REALSENSE D415   ·   {rf:4.1f} fps  ·  depth {vp:.0f}% valid')
                self.lbl_head['rs'].setToolTip(self.rs_hw)
                self._show_placeholder('rs', '')    # clear hint once frames flow
            else:
                self.lbl_head['rs'].setText('REALSENSE D415   ·   ' + self.rs_status)
        else:
            self.lbl_head['rs'].setText('REALSENSE D415   ·   ' + self.rs_status)
        # OAK info
        if self.oak_node is not None:
            rgb, depth, rc, dc = self.oak_node.snapshot()
            if rc > 0:
                rf = self.oak_node.rgb_fps()
                df = self.oak_node.depth_fps()
                vp = _valid_pct(depth)
                self.lbl_head['oak'].setText(
                    f'{self.oak_model or "OAK-D"}   ·   {rf:4.1f} fps  ·  depth {vp:.0f}% valid  ·  {df:4.1f} depth fps')
                self._show_placeholder('oak', '')
            else:
                self._maybe_start_oak_driver(now)
                self.lbl_head['oak'].setText(f'{self.oak_model or "OAK-D"}   ·   ' + self.oak_status)
        # ROS status line
        self.lbl_ros.setText(
            f'RealSense: {"live" if (self.rs_grabber is not None and self._rs_last_rc >= 0) else "–"}   ·   '
            f'OAK ROS 2: {"live" if self._oak_last_rc >= 0 else self.oak_status}')

    def _maybe_start_oak_driver(self, now):
        if self.args.no_oak_driver or self._oak_driver_tried:
            return
        if now - self._t0 < 4.0:
            return
        self._oak_driver_tried = True
        if driver_running():
            self.oak_status = 'depthai_ros_driver is running — waiting for images'
            return
        if not usb_present():
            self.oak_status = ('OAK-D not found on USB (lsusb | grep 03e7) — plug the camera, '
                               'or start the driver yourself')
            return
        self.oak_status = 'detecting OAK board model …'
        self.oak_model = detect_oak_model(force=True)
        cfg = model_cfg(self.oak_model)
        for v in self.views['oak'].values():      # title chips show the detected board
            v.title = v.title.replace('OAK-D', cfg['model'], 1)
        proc = start_driver('1080p', model=self.oak_model)
        self._oak_driver_proc = proc
        self.oak_status = (f'starting depthai_ros_driver ({cfg["model"]}, filtered stereo config)…'
                           if proc is not None else 'could not start depthai_ros_driver')

    # ------------------------------------------------------------ events
    def keyPressEvent(self, ev):
        if ev.key() in (Qt.Key.Key_Q, Qt.Key.Key_Escape):
            self.close()
        elif ev.key() == Qt.Key.Key_C:
            for key in ('rs', 'oak'):
                if self.sel[key]['active']:
                    self._clear(key)

    def closeEvent(self, ev):
        try:
            self._timer.stop()
            self._slow.stop()
            for w in self.workers.values():
                w.stop()
                w.wait(1500)
        except Exception:
            pass
        if self.rs_grabber is not None:
            try:
                self.rs_grabber.stop()
                self.rs_grabber.join(timeout=2)
            except Exception:
                pass
        if self.oak_node is not None:
            try:
                self.oak_node.destroy_node()
            except Exception:
                pass
        if self._oak_driver_proc is not None:
            stop_driver(self._oak_driver_proc)
            self._oak_driver_proc = None
        ev.accept()

    # ------------------------------------------------------------ selftest
    def _run_selftest(self):
        self._st_stage = 0
        self._st_t0 = time.time()
        self._st_first_ready = None
        self._st_timer = QtCore.QTimer(self)
        self._st_timer.timeout.connect(self._selftest_tick)
        self._st_timer.start(500)

    def _selftest_tick(self):
        now = time.time()
        st = self._st_stage
        if st == 0:
            ready = {}
            possible = {}
            if self.rs_grabber is not None:
                possible['rs'] = True
                with self.rs_grabber.lock:
                    ready['rs'] = (self._rs_last_rc >= 0 and self.rs_grabber.rgb is not None
                                   and self.rs_grabber.depth is not None)
            if self.oak_node is not None:
                possible['oak'] = True
                rgb, depth, rc, _ = self.oak_node.snapshot()
                ready['oak'] = bool(rc > 0 and rgb is not None and depth is not None)
            if not any(ready.values()):
                if now - self._st_t0 > (25 if possible else 3):
                    print('DUAL_SELFTEST_FAIL no camera frames', flush=True)
                    self.close()
                return
            if self._st_first_ready is None:
                self._st_first_ready = now
            # give every camera that is present time to deliver its first frame; the OAK-D
            # driver auto-start + device boot takes ~8-10 s, so allow 14 s for the OAK
            grace = 24.0 if ('oak' in possible and not ready.get('oak')) else 4.0
            if not all(ready.get(k, True) for k in possible) and now - self._st_first_ready < grace:
                return
            print('DUAL_SELFTEST stage 1: frames received ' +
                  str({k: bool(v) for k, v in ready.items()}), flush=True)
            for key, ok in ready.items():
                if not ok:
                    continue
                v = self.views[key]['rgb']
                r = v._fit()
                p0 = QtCore.QPointF(r.x() + r.width() * 0.36, r.y() + r.height() * 0.32)
                p1 = QtCore.QPointF(r.x() + r.width() * 0.64, r.y() + r.height() * 0.62)
                for typ, pt in ((QtCore.QEvent.Type.MouseButtonPress, p0),
                                (QtCore.QEvent.Type.MouseMove, p1),
                                (QtCore.QEvent.Type.MouseButtonRelease, p1)):
                    gpt = QtCore.QPointF(v.mapToGlobal(pt.toPoint()))
                    ev = QtGui.QMouseEvent(typ, pt, gpt, Qt.MouseButton.LeftButton,
                                           Qt.MouseButton.LeftButton,
                                           Qt.KeyboardModifier.NoModifier)
                    if typ == QtCore.QEvent.Type.MouseButtonPress:
                        v.mousePressEvent(ev)
                    elif typ == QtCore.QEvent.Type.MouseMove:
                        v.mouseMoveEvent(ev)
                    else:
                        v.mouseReleaseEvent(ev)
            print('DUAL_SELFTEST stage 2: synthetic drag emitted', flush=True)
            self._st_stage = 1
            self._st_at = now + 5.0
        elif st == 1 and now >= self._st_at:
            for key in ('rs', 'oak'):
                stt = self.sel[key]
                last = stt.get('last') or {}
                print(f'DUAL_SELFTEST {key} live_updates={stt["live_count"]} '
                      f'dist={last.get("z_m")} bbox={last.get("bbox")} '
                      f'source={last.get("source")} lost={last.get("lost")}', flush=True)
            shot = os.path.join(self.meas_dir, 'dual_selftest_ui.png')
            self.grab().save(shot)
            print('DUAL_SELFTEST_OK shot=' + shot, flush=True)
            self._st_timer.stop()
            self.close()


def _rate(times):
    if len(times) < 2:
        return 0.0
    dt = times[-1] - times[0]
    return (len(times) - 1) / dt if dt > 0 else 0.0


def _valid_pct(depth):
    if depth is None:
        return 0.0
    try:
        d = depth
        step = max(1, d.shape[1] // 320)
        ds = d[::step, ::step]
        v = (ds > 80) & (ds < 20000)
        return 100.0 * float(v.mean())
    except Exception:
        return 0.0


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description='Dual Object Inspector — RealSense D415 + OAK-D depth + tracking')
    ap.add_argument('--out', default=None,
                    help='base directory for measurements/ (default: folder of this script)')
    ap.add_argument('--no-oak-driver', action='store_true',
                    help='never auto-start depthai_ros_driver when /oak/* topics are silent')
    ap.add_argument('--selftest', action='store_true', help='automated UI self-test, then exit')
    args = ap.parse_args()

    # rclpy must be initialised in the main thread before the OAK bridge node is created
    try:
        import rclpy
        if not rclpy.ok():
            try:
                rclpy.init(signal_handlers=False)
            except TypeError:
                rclpy.init()
    except Exception:
        pass

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName('Dual Object Inspector')
    win = DualWindow(args)
    win.show()
    rc = app.exec()
    sys.exit(rc)


if __name__ == '__main__':
    main()
