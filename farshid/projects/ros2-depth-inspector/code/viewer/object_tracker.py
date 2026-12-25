#!/usr/bin/env python3
"""Multi-cue object tracker shared by the OAK-D and RealSense object inspectors.

One object is selected once (box + distance). Every new frame the tracker answers
"where is that object now and how far is it" by fusing four cues plus a Kalman filter:

  depth   depth band around the object distance inside the predicted box; connected
          components are scored by overlap with the prediction, and a component much
          larger than the predicted box (a same-depth wall/plane flooding the window)
          is rejected instead of letting the box grow to the whole frame
  HSV     back-projection of the object's hue x saturation histogram — the histogram
          keeps every dominant colour of the selection (multi-colour), so striped /
          logos / several coloured parts still match; fused with the depth band it
          gives the "depth+color" mask, which separates objects that share their
          depth plane with the background
  SIFT    keypoint matching against a template crop -> RANSAC similarity transform
          (position + scale); validates the box and re-acquires after jumps/occlusion
  NCC     cv2.matchTemplate(TM_CCOEFF_NORMED) of the grey template at 3 scales around
          the predicted size — works on textured objects even with few SIFT keypoints
  Kalman  constant-velocity filter on the normalised box (cx, cy, w, h): predicts the
          search window each frame and smooths the fused measurement

Decision per frame (first plausible candidate wins, the others only corroborate):
  depth+color > depth > color > SIFT > NCC > hold (Kalman prediction, velocity decays)
A candidate is plausible only when its area is 0.35..2.5x the predicted box, its
aspect ratio is 0.5..2.2x, and its centre is within 0.22 (normalised) of the
prediction. After > max_lost held frames the object is reported lost (box held).

Only numpy + OpenCV are required (works with the venv cv2 5.x and the ROS system
cv2 4.10 alike).
"""
import math

import cv2
import numpy as np

D_MIN_MM = 80.0
D_MAX_MM = 20000.0


def _clip_box(b):
    x0, x1 = sorted((float(b[0]), float(b[2])))
    y0, y1 = sorted((float(b[1]), float(b[3])))
    return (min(max(x0, 0.0), 1.0), min(max(y0, 0.0), 1.0),
            min(max(x1, 0.0), 1.0), min(max(y1, 0.0), 1.0))


def expand_box(b, frac):
    x0, y0, x1, y1 = b
    dx, dy = (x1 - x0) * frac, (y1 - y0) * frac
    return _clip_box((x0 - dx, y0 - dy, x1 + dx, y1 + dy))


def box_iou(a, b):
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 1e-9 else 0.0


class BoxKalman:
    """Constant-velocity Kalman filter on the normalised box (cx, cy, w, h).

    State (8): cx, cy, w, h, vcx, vcy, vw, vh     Measurement (4): cx, cy, w, h
    """

    def __init__(self, bbox):
        x0, y0, x1, y1 = _clip_box(bbox)
        kf = cv2.KalmanFilter(8, 4)
        F = np.eye(8, dtype=np.float32)
        for i in range(4):
            F[i, i + 4] = 1.0
        H = np.zeros((4, 8), dtype=np.float32)
        for i in range(4):
            H[i, i] = 1.0
        kf.transitionMatrix = F
        kf.measurementMatrix = H
        # position follows measurements quickly; width/height adapt slowly (large measurement
        # noise on w/h) so noisy/sparse depth cannot ratchet the box down onto a speck
        kf.processNoiseCov = np.diag([1.5e-4, 1.5e-4, 5.0e-5, 5.0e-5,
                                      2.0e-5, 2.0e-5, 5.0e-6, 5.0e-6]).astype(np.float32)
        kf.measurementNoiseCov = np.diag([2.0e-4, 2.0e-4, 2.0e-2, 2.0e-2]).astype(np.float32)
        kf.errorCovPost = np.diag([1e-3, 1e-3, 2e-3, 2e-3,
                                   1e-4, 1e-4, 1e-4, 1e-4]).astype(np.float32)
        kf.statePost = np.array([[0.5 * (x0 + x1)], [0.5 * (y0 + y1)],
                                 [max(x1 - x0, 0.02)], [max(y1 - y0, 0.02)],
                                 [0.0], [0.0], [0.0], [0.0]], dtype=np.float32)
        self.kf = kf

    @staticmethod
    def _to_box(s):
        s = np.asarray(s, dtype=np.float64).reshape(-1)
        cx, cy, w, h = float(s[0]), float(s[1]), max(float(s[2]), 0.015), max(float(s[3]), 0.015)
        return _clip_box((cx - 0.5 * w, cy - 0.5 * h, cx + 0.5 * w, cy + 0.5 * h))

    def predict(self):
        return self._to_box(self.kf.predict())

    def update(self, bbox):
        x0, y0, x1, y1 = _clip_box(bbox)
        z = np.array([[0.5 * (x0 + x1)], [0.5 * (y0 + y1)],
                      [max(x1 - x0, 0.02)], [max(y1 - y0, 0.02)]], dtype=np.float32)
        return self._to_box(self.kf.correct(z))

    def reset(self, bbox):
        """Snap to a box and clear the velocity (used after a genuine jump)."""
        x0, y0, x1, y1 = _clip_box(bbox)
        self.kf.statePost = np.array([[0.5 * (x0 + x1)], [0.5 * (y0 + y1)],
                                      [max(x1 - x0, 0.02)], [max(y1 - y0, 0.02)],
                                      [0.0], [0.0], [0.0], [0.0]], dtype=np.float32)
        self.kf.errorCovPost = np.diag([1e-3, 1e-3, 2e-3, 2e-3,
                                        1e-4, 1e-4, 1e-4, 1e-4]).astype(np.float32)

    def decay(self, factor):
        """Scale the velocity down while coasting (hold mode)."""
        s = np.asarray(self.kf.statePost).reshape(-1).copy()
        s[4:] *= float(factor)
        self.kf.statePost = s.reshape(-1, 1).astype(np.float32)


class MultiCueTracker:
    """Depth + HSV colour + SIFT + NCC + Kalman object tracker (see module docstring)."""

    NAME = 'depth+color+sift+ncc+kalman'

    def __init__(self, max_lost=45):
        self.max_lost = int(max_lost)
        self.bbox = None
        self.z_mm = None
        self.kf = None
        self.hist = None              # HSV histogram (30 x 16: hue x saturation)
        self.sift = cv2.SIFT_create(nfeatures=800)
        self.matcher = cv2.BFMatcher(cv2.NORM_L2)
        self.tpl_des = None
        self.tpl_xy = None
        self.tpl_sel = None           # selection box in template-crop pixels
        self.tpl_gray = None          # object interior (NCC template)
        self._tpl_wh = None
        self._tpl_grad = 0.0          # mean |Sobel| of the template (texture gate for NCC)
        self._tpl_std = 0.0
        self._frame = 0
        self._miss = 0
        self._evid_miss = 0
        self._z_hist = []

    # ------------------------------------------------------------------ init
    def init(self, rgb_bgr, depth_mm, bbox_norm, z_mm):
        self.bbox = _clip_box(bbox_norm)
        self.z_mm = float(z_mm)
        self.kf = BoxKalman(self.bbox)
        self._frame = 0
        self._miss = 0
        self._evid_miss = 0
        self._z_hist = [self.z_mm]
        self._refresh_models(rgb_bgr, depth_mm, self.bbox, self.z_mm)

    # --------------------------------------------------------------- models
    @staticmethod
    def _band(depth_mm, z_mm, mult=0.04):
        d = depth_mm.astype(np.float32)
        return (np.abs(d - z_mm) <= max(mult * z_mm, 40.0)) & (d > D_MIN_MM) & (d < D_MAX_MM)

    def _refresh_models(self, rgb_bgr, depth_mm, bbox, z_mm, hist_only=False):
        """(Re)build the HSV histogram, the SIFT template and the NCC template."""
        H, W = rgb_bgr.shape[:2]
        x0, y0, x1, y1 = _clip_box(bbox)
        px0, py0 = max(0, int(x0 * W)), max(0, int(y0 * H))
        px1, py1 = min(W, int(x1 * W)), min(H, int(y1 * H))
        if px1 - px0 < 8 or py1 - py0 < 8:
            return
        Hd, Wd = depth_mm.shape[:2]
        dx0, dy0 = max(0, int(x0 * Wd)), max(0, int(y0 * Hd))
        dx1, dy1 = min(Wd, int(x1 * Wd)), min(Hd, int(y1 * Hd))
        dd = depth_mm[dy0:dy1, dx0:dx1].astype(np.float32)
        band = (np.abs(dd - z_mm) <= max(0.05 * z_mm, 50.0)) & (dd > D_MIN_MM) & (dd < D_MAX_MM)
        if int(band.sum()) < 50:
            band = (dd > D_MIN_MM) & (dd < D_MAX_MM)
        if int(band.sum()) < 50:
            band = np.ones(dd.shape, dtype=bool)
        hsv = cv2.cvtColor(rgb_bgr[py0:py1, px0:px1], cv2.COLOR_BGR2HSV)
        try:
            m = cv2.resize(band.astype(np.uint8), (px1 - px0, py1 - py0),
                           interpolation=cv2.INTER_NEAREST).astype(bool)
        except cv2.error:
            m = np.ones((py1 - py0, px1 - px0), dtype=bool)
        if int(m.sum()) < 50:
            m = np.ones((py1 - py0, px1 - px0), dtype=bool)
        pix = hsv[m]
        if pix.shape[0] > 120000:
            idx = np.random.default_rng(5).choice(pix.shape[0], 120000, replace=False)
            pix = pix[idx]
        hist = cv2.calcHist([pix.reshape(-1, 1, 3).astype(np.uint8)], [0, 1], None,
                            [30, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist, 0, 255, cv2.NORM_MINMAX)
        self.hist = hist.astype(np.float32)
        if hist_only:
            return
        # SIFT template: selection + 25 % padding
        pad_x, pad_y = 0.25 * (x1 - x0), 0.25 * (y1 - y0)
        gx0, gy0 = max(0, int((x0 - pad_x) * W)), max(0, int((y0 - pad_y) * H))
        gx1, gy1 = min(W, int((x1 + pad_x) * W)), min(H, int((y1 + pad_y) * H))
        self.tpl_des = self.tpl_xy = self.tpl_sel = self.tpl_gray = None
        self._tpl_wh = None
        self._tpl_grad = 0.0
        self._tpl_std = 0.0
        if gx1 - gx0 < 16 or gy1 - gy0 < 16:
            return
        gray = cv2.cvtColor(rgb_bgr[gy0:gy1, gx0:gx1], cv2.COLOR_BGR2GRAY)
        if float(gray.std()) > 6.0:                     # only textured templates are useful
            kp, des = self.sift.detectAndCompute(gray, None)
            if des is not None and kp and len(kp) >= 6:
                self.tpl_des = des
                self.tpl_xy = np.array([k.pt for k in kp], dtype=np.float32)
                self.tpl_sel = (x0 * W - gx0, y0 * H - gy0, x1 * W - gx0, y1 * H - gy0)
        # NCC template: the object interior, used only if it has real texture.  A blank
        # wall / smooth surface has std ~2 and mean |Sobel| ~2.5 (measured on the D415) and
        # template matching on it finds fake 0.9+ matches everywhere, so it is gated out.
        crop = cv2.cvtColor(rgb_bgr[py0:py1, px0:px1], cv2.COLOR_BGR2GRAY)
        if crop.size:
            gxs = cv2.Sobel(crop, cv2.CV_32F, 1, 0, ksize=3)
            gys = cv2.Sobel(crop, cv2.CV_32F, 0, 1, ksize=3)
            grad = float(np.hypot(gxs, gys).mean())
            std = float(crop.std())
            self._tpl_grad, self._tpl_std = grad, std
            if grad >= 6.0 and std >= 8.0:
                self.tpl_gray = crop
                self._tpl_wh = (px1 - px0, py1 - py0)

    # --------------------------------------------------------------- helpers
    @staticmethod
    def _roi_px(box, frac, W, H):
        x0, y0, x1, y1 = expand_box(box, frac)
        return (max(0, int(x0 * W)), max(0, int(y0 * H)),
                min(W, int(math.ceil(x1 * W))), min(H, int(math.ceil(y1 * H))))

    @staticmethod
    def _plausible(cand, pred, area_lo=0.30, area_hi=1.7, max_shift=0.22):
        wa, ha = max(cand[2] - cand[0], 1e-6), max(cand[3] - cand[1], 1e-6)
        wp, hp = max(pred[2] - pred[0], 1e-6), max(pred[3] - pred[1], 1e-6)
        ratio = (wa * ha) / (wp * hp)
        if not (area_lo <= ratio <= area_hi):
            return False
        ar = (wa / ha) / (wp / hp)
        if not (0.45 <= ar <= 2.2):
            return False
        cx, cy = 0.5 * (cand[0] + cand[2]), 0.5 * (cand[1] + cand[3])
        pcx, pcy = 0.5 * (pred[0] + pred[2]), 0.5 * (pred[1] + pred[3])
        return math.hypot(cx - pcx, cy - pcy) <= max_shift

    @staticmethod
    def _pick_cc(mask, pred, roi, W, H, min_area):
        """Connected component of `mask` (ROI coords) with the best overlap/proximity
        to the predicted box -> (component mask, (x0, y0, x1, y1, area)) or None."""
        if int(mask.sum()) < min_area:
            return None
        n, lab, stats, _cent = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
        if n <= 1:
            return None
        rx0, ry0 = roi[0], roi[1]
        px0, py0 = pred[0] * W, pred[1] * H
        px1, py1 = pred[2] * W, pred[3] * H
        pcx, pcy = 0.5 * (px0 + px1), 0.5 * (py0 + py1)
        diag = max(math.hypot(W, H), 1.0)
        pred_area = max(1.0, (px1 - px0) * (py1 - py0))
        best_i, best_score = -1, -1.0
        for i in range(1, n):
            x, y, w, h, a = (int(v) for v in stats[i])
            if a < min_area:
                continue
            ix0, iy0 = max(x + rx0, px0), max(y + ry0, py0)
            ix1, iy1 = min(x + rx0 + w, px1), min(y + ry0 + h, py1)
            inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
            # IoU-like overlap between the component and the predicted box: a small blob that
            # only sits *inside* the box (noise fragment) scores low, the real object high
            union = float(w * h) + pred_area - inter
            iou_pred = inter / union if union > 0 else 0.0
            ccx, ccy = x + rx0 + 0.5 * w, y + ry0 + 0.5 * h
            dist = math.hypot(ccx - pcx, ccy - pcy) / diag
            score = iou_pred + max(0.0, 0.10 - dist) * 0.4
            if score > best_score:
                best_i, best_score = i, score
        if best_i < 0:
            return None
        return lab == best_i, (int(stats[best_i][0]) + rx0, int(stats[best_i][1]) + ry0,
                               int(stats[best_i][0] + stats[best_i][2]) + rx0,
                               int(stats[best_i][1] + stats[best_i][3]) + ry0,
                               int(stats[best_i][4]))

    def _cc_candidate(self, mask, pred, roi, W, H, min_area, name):
        r = self._pick_cc(mask, pred, roi, W, H, min_area)
        if r is None:
            return None
        comp, (x0, y0, x1, y1, a) = r
        box = (x0 / float(W), y0 / float(H), x1 / float(W), y1 / float(H))
        if not self._plausible(box, pred):
            return {'bbox': None, 'area_px': int(a), 'rejected': name}
        ys, xs = np.nonzero(comp)
        rx0, ry0 = roi[0], roi[1]
        bx0, bx1 = np.percentile(xs, [2, 98]) + rx0
        by0, by1 = np.percentile(ys, [2, 98]) + ry0
        box = (float(bx0) / W, float(by0) / H, float(bx1) / W, float(by1) / H)
        if not self._plausible(box, pred):
            return {'bbox': None, 'area_px': int(a), 'rejected': name}
        return {'bbox': box, 'area_px': int(a), 'rejected': None}

    # ----------------------------------------------------------------- cues
    def _region_cues(self, rgb_bgr, depth_mm, pred):
        """Depth band, HSV colour back-projection and their fusion inside the ROI."""
        H, W = depth_mm.shape[:2]
        rx0, ry0, rx1, ry1 = self._roi_px(pred, 0.45, W, H)
        if rx1 - rx0 < 16 or ry1 - ry0 < 16:
            return None
        roi = (rx0, ry0, rx1, ry1)
        dd = depth_mm[ry0:ry1, rx0:rx1].astype(np.float32)
        valid = (dd > D_MIN_MM) & (dd < D_MAX_MM)
        if int(valid.sum()) < 50:
            return None
        z = self.z_mm
        band = valid & (np.abs(dd - z) <= max(0.08 * z, 50.0))
        if int(band.sum()) < 0.004 * band.size:
            band = valid & (np.abs(dd - z) <= max(0.16 * z, 100.0))
        if int(band.sum()) < 0.004 * band.size:
            band = valid & (np.abs(dd - z) <= max(0.28 * z, 160.0))
        min_px = max(40, int(0.02 * (rx1 - rx0) * (ry1 - ry0)))
        out = {'depth': self._cc_candidate(band, pred, roi, W, H, min_px, 'depth')}

        if self.hist is not None:
            hsv = cv2.cvtColor(rgb_bgr[ry0:ry1, rx0:rx1], cv2.COLOR_BGR2HSV)
            prob = cv2.calcBackProject([hsv], [0, 1], self.hist, [0, 180, 0, 256], 1)
            prob = cv2.GaussianBlur(prob, (0, 0), 3.0)
            # Is colour able to separate the object from its surroundings here?  Compare the
            # median back-projection inside the predicted box with a ring of valid pixels
            # around it.  On a (blue-ish, shaded) wall the histogram saturates both inside
            # and outside (pin ~254, pout ~254) -> contrast ~0 -> colour is switched off
            # instead of producing noise blobs that drag the box around.  A coloured object
            # on a different-coloured wall scores high inside and low outside.
            ix0 = min(max(0, int(pred[0] * W) - rx0), rx1 - rx0)
            ix1 = min(max(0, int(pred[2] * W) - rx0), rx1 - rx0)
            iy0 = min(max(0, int(pred[1] * H) - ry0), ry1 - ry0)
            iy1 = min(max(0, int(pred[3] * H) - ry0), ry1 - ry0)
            colour_ok = True
            if ix1 - ix0 >= 4 and iy1 - iy0 >= 4:
                vin = valid[iy0:iy1, ix0:ix1]
                ring = valid.copy()
                ring[iy0:iy1, ix0:ix1] = False
                if int(vin.sum()) >= 100 and int(ring.sum()) >= 100:
                    pin = float(np.median(prob[iy0:iy1, ix0:ix1][vin]))
                    pout = float(np.median(prob[ring]))
                    colour_ok = (pin - pout) >= 40.0
            has_band = int(band.sum()) >= 60
            if has_band:
                thr = max(24.0, 0.50 * float(np.percentile(prob[band], 85)))
                cmask = band & (prob >= thr)
            else:
                thr = max(30.0, 0.60 * float(np.percentile(prob, 99.0)))
                cmask = prob >= thr
            cmask = cv2.morphologyEx(cmask.astype(np.uint8), cv2.MORPH_OPEN,
                                     np.ones((3, 3), np.uint8)).astype(bool)
            if not colour_ok:
                cmask[:] = False
            # "depth+color" needs both cues: cmask is already band-gated when a band exists
            out['fused'] = self._cc_candidate(cmask, pred, roi, W, H, max(min_px, 60),
                                              'depth+color') if (has_band and colour_ok) else None
            out['color'] = self._cc_candidate(cmask, pred, roi, W, H, max(min_px, 60), 'color') \
                if colour_ok else None
        return out

    def _sift_cue(self, rgb_bgr, box):
        """Match the SIFT template inside box; returns dict(box, inliers, scale) or None."""
        if self.tpl_des is None or self.tpl_xy is None or self.tpl_sel is None or len(self.tpl_xy) < 6:
            return None
        H, W = rgb_bgr.shape[:2]
        x0, y0, x1, y1 = box
        rx0, ry0 = max(0, int(x0 * W)), max(0, int(y0 * H))
        rx1, ry1 = min(W, int(x1 * W)), min(H, int(y1 * H))
        if rx1 - rx0 < 32 or ry1 - ry0 < 32:
            return None
        gray = cv2.cvtColor(rgb_bgr[ry0:ry1, rx0:rx1], cv2.COLOR_BGR2GRAY)
        sc = 1.0
        if gray.shape[1] > 1100:
            sc = 1100.0 / gray.shape[1]
            gray = cv2.resize(gray, (int(gray.shape[1] * sc), int(gray.shape[0] * sc)),
                              interpolation=cv2.INTER_AREA)
        kp, des = self.sift.detectAndCompute(gray, None)
        if des is None or not kp or len(kp) < 6:
            return None
        try:
            nn = self.matcher.knnMatch(self.tpl_des, des, k=2)
        except cv2.error:
            return None
        good = [m[0] for m in nn if len(m) >= 2 and m[0].distance < 0.78 * m[1].distance]
        if len(good) < 6:
            return None
        src = self.tpl_xy[[m.queryIdx for m in good]].reshape(-1, 1, 2)
        dst = np.array([kp[m.trainIdx].pt for m in good], dtype=np.float32) / sc
        dst[:, 0] += rx0
        dst[:, 1] += ry0
        dst = dst.reshape(-1, 1, 2)
        M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC,
                                             ransacReprojThreshold=6.0, maxIters=2000,
                                             confidence=0.99)
        if M is None or inl is None:
            return None
        n_inl = int(inl.sum())
        if n_inl < 6:
            return None
        if n_inl / float(max(len(good), 1)) < 0.25:      # loose matches / noise -> reject
            return None
        sx0, sy0, sx1, sy1 = self.tpl_sel
        corners = np.float32([[sx0, sy0], [sx1, sy0], [sx1, sy1], [sx0, sy1]]).reshape(-1, 1, 2)
        pts = cv2.transform(corners, M).reshape(-1, 2)
        b = _clip_box((pts[:, 0].min() / W, pts[:, 1].min() / H,
                       pts[:, 0].max() / W, pts[:, 1].max() / H))
        if b[2] - b[0] < 0.01 or b[3] - b[1] < 0.01:
            return None
        scale = float(math.hypot(M[0, 0], M[1, 0]))
        return {'box': b, 'inliers': n_inl, 'matches': len(good), 'scale': scale}

    def _ncc_cue(self, rgb_bgr, pred):
        """Template match of the grey object template at 3 scales around the predicted size.

        Only runs for textured templates (mean |Sobel| >= 6, std >= 8) and only accepts a
        match that stands out from the second-best peak (margin >= 0.03) — otherwise a
        featureless wall gives a fake 0.9+ match at a random position."""
        if self.tpl_gray is None or self._tpl_wh is None:
            return None
        if self._tpl_grad < 6.0 or self._tpl_std < 8.0:
            return None
        tw0, th0 = self._tpl_wh
        if tw0 < 12 or th0 < 12:
            return None
        H, W = rgb_bgr.shape[:2]
        rx0, ry0, rx1, ry1 = self._roi_px(pred, 0.55, W, H)
        if rx1 - rx0 < 16 or ry1 - ry0 < 16:
            return None
        gray = cv2.cvtColor(rgb_bgr[ry0:ry1, rx0:rx1], cv2.COLOR_BGR2GRAY)
        pw = max(12.0, (pred[2] - pred[0]) * W)
        ph = max(12.0, (pred[3] - pred[1]) * H)
        f = pw / float(tw0)
        if f <= 0.05 or f > 20:
            return None
        if abs(f - 1.0) > 0.04:
            gray = cv2.resize(gray, (max(8, int(round(gray.shape[1] * f))),
                                     max(8, int(round(gray.shape[0] * f)))),
                              interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_LINEAR)
        gsc = 1.0
        if gray.shape[1] > 640:
            gsc = 640.0 / gray.shape[1]
            gray = cv2.resize(gray, (640, max(8, int(round(gray.shape[0] * gsc)))),
                              interpolation=cv2.INTER_AREA)
        best = None
        for s in (0.88, 1.0, 1.13):
            tw, th = int(round(tw0 * f * gsc * s)), int(round(th0 * f * gsc * s))
            if tw < 8 or th < 8 or tw >= gray.shape[1] or th >= gray.shape[0]:
                continue
            tpl = cv2.resize(self.tpl_gray, (tw, th),
                             interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
            res = cv2.matchTemplate(gray, tpl, cv2.TM_CCOEFF_NORMED)
            _, mv, _, ml = cv2.minMaxLoc(res)
            # second-best peak outside the winning location (±half template)
            r2 = res.copy()
            px, py = int(ml[0]), int(ml[1])
            r2[max(0, py - th // 2):py + th // 2, max(0, px - tw // 2):px + tw // 2] = -1.0
            _, mv2, _, _ = cv2.minMaxLoc(r2)
            margin = float(mv - mv2)
            cand = (float(mv), margin, ml, tw, th, s)
            if best is None or cand[0] > best[0]:
                best = cand
        if best is None:
            return None
        score, margin, (mx, my), tw, th, s = best
        if score < 0.55 or margin < 0.03:
            return {'box': None, 'score': round(score, 3), 'margin': round(margin, 3)}
        k = 1.0 / (f * gsc)
        x0 = rx0 + mx * k
        y0 = ry0 + my * k
        x1 = x0 + tw * k
        y1 = y0 + th * k
        b = _clip_box((x0 / W, y0 / H, x1 / W, y1 / H))
        return {'box': b, 'score': round(score, 3), 'margin': round(margin, 3), 'scale': s}

    def _measure_z(self, depth_mm, box, strict=False):
        """Median depth of the object inside box.

        strict=True (coasting/hold — no visual cue confirms the box): only depth within
        +-20 % of the previous distance is accepted; if there is not enough of it the old
        distance is kept (returns None) instead of jumping to whatever is behind the box."""
        H, W = depth_mm.shape[:2]
        px0, py0 = max(0, int(box[0] * W)), max(0, int(box[1] * H))
        px1, py1 = min(W, int(math.ceil(box[2] * W))), min(H, int(math.ceil(box[3] * H)))
        if px1 - px0 < 4 or py1 - py0 < 4:
            return None
        dd = depth_mm[py0:py1, px0:px1].astype(np.float32)
        v = (dd > D_MIN_MM) & (dd < D_MAX_MM)
        if int(v.sum()) < 20:
            return None
        z0 = self.z_mm
        if z0:
            v2 = v & (np.abs(dd - z0) <= max(0.20 * z0, 80.0))
            if int(v2.sum()) >= max(25, int(0.08 * v.sum())):
                v = v2
            elif strict:
                return None
        return float(np.median(dd[v]))

    # --------------------------------------------------------------- update
    def update(self, rgb_bgr, depth_mm):
        if self.bbox is None or self.kf is None:
            return None
        self._frame += 1
        pred = self.kf.predict()
        cues = {}
        chosen = source = None

        reg = self._region_cues(rgb_bgr, depth_mm, pred) or {}
        for k in ('fused', 'depth', 'color'):
            c = reg.get(k)
            cues[k] = None if not c else {
                'bbox': None if c.get('bbox') is None else [round(float(v), 3) for v in c['bbox']],
                'px': c.get('area_px'), 'rejected': bool(c.get('rejected'))}
        for key, name in (('fused', 'depth+color'), ('depth', 'depth'), ('color', 'color')):
            c = reg.get(key)
            if c and c.get('bbox') is not None:
                chosen, source = tuple(c['bbox']), name
                break

        # SIFT — validation every 10 frames, or full re-acquisition when nothing was found
        sift_res = None
        if chosen is None or self._frame % 10 == 0:
            if chosen is None:
                # 1 missed frame: search around the prediction; 2+ missed: whole frame
                sbox = expand_box(pred, 0.9) if self._miss < 2 else (0.0, 0.0, 1.0, 1.0)
            else:
                sbox = expand_box(chosen, 0.45)
            sift_res = self._sift_cue(rgb_bgr, sbox)
        if sift_res is not None:
            cues['sift'] = {'bbox': [round(float(v), 3) for v in sift_res['box']],
                            'inliers': int(sift_res['inliers']),
                            'scale': round(float(sift_res['scale']), 2)}
            sc = sift_res['scale']
            size_ok = (0.35 <= sc <= 2.8)
            if chosen is None:
                # re-acquisition: the object may be anywhere, so no proximity requirement
                if sift_res['inliers'] >= 12 and size_ok and \
                        self._plausible(sift_res['box'], pred, 0.25, 3.5, 2.0):
                    chosen, source = tuple(sift_res['box']), 'sift'
            elif (sift_res['inliers'] >= 12 and size_ok
                  and self._plausible(sift_res['box'], pred, 0.30, 3.0, 0.28)
                  and box_iou(chosen, sift_res['box']) < 0.30):
                chosen, source = tuple(sift_res['box']), 'sift'
        else:
            cues['sift'] = None

        # NCC — validation / fallback for textured objects (every 3rd frame or on failure)
        ncc_res = None
        if chosen is None or self._frame % 3 == 0:
            ncc_res = self._ncc_cue(rgb_bgr, pred)
            if ncc_res is not None:
                cues['ncc'] = {'bbox': None if ncc_res.get('box') is None else
                               [round(float(v), 3) for v in ncc_res['box']],
                               'score': ncc_res.get('score')}
                if ncc_res.get('box') is not None and self._plausible(ncc_res['box'], pred):
                    if chosen is None:
                        chosen, source = tuple(ncc_res['box']), 'ncc'
                    elif box_iou(chosen, ncc_res['box']) >= 0.20 and source != 'sift':
                        chosen = tuple(0.5 * (a + b) for a, b in zip(chosen, ncc_res['box']))
        else:
            cues['ncc'] = None

        held = chosen is None
        if held:
            self._miss += 1
            source = 'hold'
            self.kf.decay(0.55 if self._miss <= self.max_lost else 0.0)
            self.bbox = _clip_box(pred)
        else:
            self._miss = 0
            if box_iou(chosen, pred) < 0.15:
                self.kf.reset(chosen)                 # genuine jump -> snap
                self.bbox = _clip_box(chosen)
            else:
                self.bbox = self.kf.update(chosen)

        # object distance on the chosen box (+ temporal median when stable)
        z_new = self._measure_z(depth_mm, self.bbox, strict=True if held else False)
        if z_new is None and held and self._miss > 2 * self.max_lost:
            # long-lost and the depth in the box no longer matches the old distance at all
            # (camera moved / scene changed): re-anchor the distance to what the box sees now
            z_alt = self._measure_z(depth_mm, self.bbox, strict=False)
            if z_alt is not None:
                z_new = float(z_alt)
                self._z_hist = [self.z_mm]
                self._miss = 0
                self._evid_miss = 0
        z_measured = z_new is not None
        if z_new is not None:
            self._z_hist = (self._z_hist + [z_new])[-3:]
            if max(self._z_hist) - min(self._z_hist) > 0.12 * float(np.median(self._z_hist)):
                self.z_mm = float(z_new)              # really moving in depth -> follow raw
            else:
                self.z_mm = float(np.median(self._z_hist))
        # "lost" = no visual cue AND no matching depth at the held box for > max_lost frames.
        # Holding a visually featureless region (blank wall, uniform surface) whose depth still
        # matches is reported as source='hold', NOT lost.  When depth matches again after an
        # occlusion (hand in front, camera bumped), the lost state clears on its own.
        if held:
            if z_new is None:
                self._evid_miss += 1
            else:
                self._evid_miss = 0
        else:
            self._evid_miss = 0

        # keep the colour model current under changing light; rebuild templates on a
        # confident SIFT re-acquisition
        if not held and self._frame % 30 == 0 and source in ('depth+color', 'depth', 'color'):
            try:
                self._refresh_models(rgb_bgr, depth_mm, self.bbox, self.z_mm, hist_only=True)
            except Exception:
                pass
        if not held and source == 'sift' and sift_res is not None and sift_res['inliers'] >= 12:
            try:
                self._refresh_models(rgb_bgr, depth_mm, self.bbox, self.z_mm)
            except Exception:
                pass

        mask_full = None
        if self.z_mm:
            d = depth_mm.astype(np.float32)
            mask_full = ((np.abs(d - self.z_mm) <= max(0.04 * self.z_mm, 40.0))
                         & (d > D_MIN_MM) & (d < D_MAX_MM))

        lost = held and self._miss > self.max_lost and self._evid_miss > self.max_lost
        if lost:
            source = 'lost'
        cues['source'] = source
        return {'bbox': tuple(self.bbox), 'z_mm': float(self.z_mm), 'mask': mask_full,
                'lost': bool(lost), 'held': bool(held), 'source': source, 'cues': cues,
                'z_measured': bool(z_measured),
                'predict_bbox': tuple(pred), 'misses': int(self._miss)}
