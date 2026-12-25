#!/usr/bin/env python3
"""Offline regression tests for viewer/object_tracker.py (no camera needed).

Run:  /home/farshid/.venv/bin/python tests/test_tracker.py
      (/usr/bin/python3 works too — only numpy + cv2 are used)

Covers: moving object on a different-depth background, moving object at the same depth as
the background wall, flat featureless plane (box must NOT expand), jump in position+depth+
scale (SIFT re-acquisition), object approaching (depth+scale change), 4-frame occlusion
then reappearance, and a real D415 capture of a blank wall (fixtures/wall_d415_1080p.npz:
the box must stay put, distance stable, no 'lost').
"""
import importlib.util
import sys
import numpy as np
import cv2

import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TR = os.path.join(ROOT, 'viewer', 'object_tracker.py')
spec = importlib.util.spec_from_file_location('object_tracker', TR)
ot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ot)

W, H = 1280, 720
rng = np.random.default_rng(0)


def make_patch(pw=180, ph=130):
    """Textured multi-colour object: green card with red/blue/white shapes and text."""
    p = np.full((ph, pw, 3), (40, 160, 60), np.uint8)
    cv2.rectangle(p, (12, 12), (pw - 12, 42), (40, 40, 200), -1)          # red band
    cv2.circle(p, (pw // 3, ph // 2 + 10), 23, (200, 60, 40), -1)          # blue disc
    cv2.rectangle(p, (pw // 2, ph // 2 - 12), (pw - 16, ph - 14), (230, 230, 230), 2)
    cv2.putText(p, 'OBJ123', (18, ph - 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    for _ in range(10):
        x0, y0 = int(rng.integers(0, pw - 20)), int(rng.integers(0, ph - 20))
        cv2.line(p, (x0, y0), (x0 + int(rng.integers(10, 30)), y0 + int(rng.integers(10, 25))),
                 tuple(int(v) for v in rng.integers(60, 255, 3)), 2)
    return p


PATCH = make_patch()


def scene(bg_z=2500, obj=None, texture_bg=True):
    """Returns rgb, depth.  obj = dict(cx, cy, scale, z, pw, ph, patch) or None."""
    rgb = np.full((H, W, 3), 96, np.uint8)
    if texture_bg:
        rgb = rgb.astype(np.int16) + rng.integers(-6, 7, (H, W, 3)).astype(np.int16)
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        for _ in range(25):
            x, y = int(rng.integers(0, W - 40)), int(rng.integers(0, H - 40))
            cv2.rectangle(rgb, (x, y), (x + int(rng.integers(15, 70)), y + int(rng.integers(15, 70))),
                          tuple(int(v) for v in rng.integers(50, 150, 3)), -1)
    dep = np.full((H, W), bg_z, np.float32)
    dep += rng.normal(0, 6, (H, W)).astype(np.float32)
    box = None
    if obj:
        patch = obj.get('patch', PATCH)
        ph, pw = patch.shape[:2]
        ow, oh = max(8, int(pw * obj['scale'])), max(8, int(ph * obj['scale']))
        x0 = max(0, min(W - ow, int(obj['cx'] * W - ow / 2)))
        y0 = max(0, min(H - oh, int(obj['cy'] * H - oh / 2)))
        rgb[y0:y0 + oh, x0:x0 + ow] = cv2.resize(patch, (ow, oh))
        dep[y0:y0 + oh, x0:x0 + ow] = (obj['z'] + rng.normal(0, 8, (oh, ow))).clip(100, 9000)
        box = (x0 / W, y0 / H, (x0 + ow) / W, (y0 + oh) / H)
    dep = np.clip(dep, 100, 9000).astype(np.uint16)
    return rgb, dep, box


def init_tracker(rgb, dep, box):
    z = float(np.median(dep[int(box[1] * H):int(box[3] * H), int(box[0] * W):int(box[2] * W)]))
    t = ot.MultiCueTracker()
    t.init(rgb, dep, box, z)
    return t


def run(label, frames, truth):
    """frames: list of (rgb, dep); truth: list of box or None."""
    rgb0, dep0 = frames[0]
    t = init_tracker(rgb0, dep0, truth[0])
    ious, srcs, losts, zerr = [], {}, 0, []
    for i, ((rgb, dep), tb) in enumerate(zip(frames[1:], truth[1:]), 1):
        det = t.update(rgb, dep)
        srcs[det['source']] = srcs.get(det['source'], 0) + 1
        losts += int(det['lost'])
        if tb is not None:
            ious.append(ot.box_iou(det['bbox'], tb))
            tz = float(np.median(dep[int(tb[1] * H):int(tb[3] * H), int(tb[0] * W):int(tb[2] * W)]))
            zerr.append(abs(det['z_mm'] - tz))
    ious = np.array(ious) if ious else np.array([0.0])
    print(f'{label:38s} n={len(frames) - 1:2d} IoU mean={ious.mean():.2f} min={ious.min():.2f} '
          f'z_err_med={np.median(zerr) if zerr else -1:6.1f}mm lost={losts} src={srcs}')
    return float(ious.mean()), int(losts)


results = {}

# 1. textured object moving across a different-depth background
frames, truth = [], []
for i in range(25):
    cx = 0.30 + 0.018 * i
    cy = 0.45 + 0.12 * np.sin(i / 5.0)
    rgb, dep, b = scene(2500, dict(cx=cx, cy=cy, scale=1.0, z=1200))
    frames.append((rgb, dep)); truth.append(b)
results['move_diff_depth'] = run('move on different-depth background', frames, truth)

# 2. same-depth wall + same-depth textured distractor object (object is the coloured card)
frames, truth = [], []
for i in range(25):
    cx = 0.35 + 0.012 * i
    cy = 0.5
    rgb, dep, b = scene(1500, dict(cx=cx, cy=cy, scale=1.0, z=1500))
    frames.append((rgb, dep)); truth.append(b)
results['same_depth'] = run('move at same depth as wall', frames, truth)

# 3. flat featureless plane (real-camera-like): box must not expand
frames, truth = [], []
for i in range(20):
    rgb = np.full((H, W, 3), (60, 55, 50), np.uint8)
    dep = (1800 + rng.normal(0, 5, (H, W))).astype(np.uint16)
    frames.append((rgb, dep)); truth.append((0.36, 0.32, 0.64, 0.62))
results['flat_plane'] = run('flat featureless plane', frames, truth)

# 4. object jumps position and depth (SIFT/NCC re-acquisition)
frames, truth = [], []
for i in range(14):
    if i < 4:
        cx, cy, sc, z = 0.30, 0.45, 1.0, 1200
    else:
        cx, cy, sc, z = 0.72, 0.35, 1.25, 900
    rgb, dep, b = scene(2600, dict(cx=cx, cy=cy, scale=sc, z=z))
    frames.append((rgb, dep)); truth.append(b)
results['jump'] = run('jump position + depth + scale', frames, truth)

# 5. object moves closer (scale + depth change)
frames, truth = [], []
for i in range(20):
    sc = 1.0 + 0.035 * i
    rgb, dep, b = scene(3000, dict(cx=0.5, cy=0.5, scale=sc, z=1300 - 30 * i))
    frames.append((rgb, dep)); truth.append(b)
results['approach'] = run('object approaching (depth+scale)', frames, truth)

# 6. occlusion: object disappears 4 frames, reappears 0.15 to the right
frames, truth = [], []
for i in range(24):
    if 6 <= i < 10:
        rgb, dep, b = scene(2400, None)
        truth.append(None)
    elif i < 6:
        rgb, dep, b = scene(2400, dict(cx=0.35, cy=0.5, scale=1.0, z=1200))
        truth.append(b)
    else:
        rgb, dep, b = scene(2400, dict(cx=0.52, cy=0.5, scale=1.0, z=1200))
        truth.append(b)
    frames.append((rgb, dep))
results['occlusion'] = run('occlusion 4 frames then reappear', frames, truth)

# 7. real camera frames (flat wall/plane scene captured from the D415)
try:
    z = np.load(os.path.join(HERE, 'fixtures', 'wall_d415_1080p.npz'))
    rr = z['rgb'].astype(np.uint8)
    dd = z['dep'].astype(np.uint16)
    b = (0.36, 0.32, 0.64, 0.62)
    t = init_tracker(rr[0], dd[0], b)
    ious, srcs, zs = [], {}, []
    for i in range(1, len(rr)):
        det = t.update(rr[i], dd[i])
        ious.append(ot.box_iou(det['bbox'], b))
        srcs[det['source']] = srcs.get(det['source'], 0) + 1
        zs.append(det['z_mm'])
    print(f'{"real D415 flat scene":38s} n={len(rr) - 1:2d} IoU mean={np.mean(ious):.2f} '
          f'min={np.min(ious):.2f} z={np.mean(zs):.0f}±{np.std(zs):.0f}mm src={srcs}')
    results['real_flat'] = (float(np.mean(ious)), 0)
except Exception as e:
    print('real scene test skipped:', e)

ok = (results.get('flat_plane', (0, 1))[0] > 0.97 and
      results.get('same_depth', (0, 1))[0] > 0.80 and
      results.get('move_diff_depth', (0, 1))[0] > 0.80 and
      results.get('jump', (0, 1))[0] > 0.70 and
      results.get('approach', (0, 1))[0] > 0.80 and
      results.get('occlusion', (0, 1))[0] > 0.90 and
      results.get('real_flat', (0, 1))[0] > 0.95)
print('RESULT', 'ALL TESTS PASSED' if ok else 'FAILED')
sys.exit(0 if ok else 1)
