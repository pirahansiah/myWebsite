#!/usr/bin/env python3
"""Fake OAK-D publisher for testing the OAK inspectors / dual inspector without a camera.

Publishes the same topics as depthai_ros_driver (RGB bgr8 1280x720, aligned-depth 16UC1 mm
1280x720 with OAK-like speckle/dropouts, camera_info) with a synthetic textured object
that moves slowly.  Camera_info describes the RGB sensor; the app scales it to depth size.

Run:  source /opt/ros/lyrical/setup.bash && /usr/bin/python3 fake_oak.py [seconds]
"""
import sys
import time

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
from sensor_msgs.msg import Image, CameraInfo

W, H = 1280, 720


def make_patch(pw=300, ph=235, rng=None):
    rng = rng or np.random.default_rng(1)
    p = np.full((ph, pw, 3), (40, 160, 60), np.uint8)
    cv2.rectangle(p, (12, 12), (pw - 12, 42), (40, 40, 200), -1)
    cv2.circle(p, (pw // 3, ph // 2 + 12), 24, (200, 60, 40), -1)
    cv2.rectangle(p, (pw // 2, ph // 2 - 12), (pw - 16, ph - 14), (230, 230, 230), 2)
    cv2.putText(p, 'OAK123', (18, ph - 26), cv2.FONT_HERSHEY_SIMPLEX, 0.95, (255, 255, 255), 2)
    for _ in range(10):
        x0, y0 = int(rng.integers(0, pw - 20)), int(rng.integers(0, ph - 20))
        cv2.line(p, (x0, y0), (x0 + int(rng.integers(10, 30)), y0 + int(rng.integers(10, 25))),
                 tuple(int(v) for v in rng.integers(60, 255, 3)), 2)
    return p


class FakeOak(Node):
    def __init__(self):
        super().__init__('fake_oak')
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                         history=HistoryPolicy.KEEP_LAST, durability=DurabilityPolicy.VOLATILE)
        self.pub_rgb = self.create_publisher(Image, '/oak/rgb/image_raw', qos)
        self.pub_dep = self.create_publisher(Image, '/oak/stereo/image_raw', qos)
        self.pub_ci_rgb = self.create_publisher(CameraInfo, '/oak/rgb/camera_info', qos)
        self.pub_ci_dep = self.create_publisher(CameraInfo, '/oak/stereo/camera_info', qos)
        self.rng = np.random.default_rng(7)
        self.patch = make_patch(rng=self.rng)
        self.bg = None
        self.depth_bg = None
        self.t0 = time.time()
        self.fx = 860.0

    def _background(self):
        rng = self.rng
        rgb = np.full((H, W, 3), 105, np.uint8).astype(np.int16)
        rgb += rng.integers(-8, 9, (H, W, 3)).astype(np.int16)
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        for _ in range(40):
            x, y = int(rng.integers(0, W - 60)), int(rng.integers(0, H - 60))
            cv2.rectangle(rgb, (x, y), (x + int(rng.integers(20, 90)), y + int(rng.integers(20, 90))),
                          tuple(int(v) for v in rng.integers(55, 160, 3)), -1)
        dep = np.full((H, W), 2600, np.float32) + rng.normal(0, 25, (H, W)).astype(np.float32)
        return rgb, dep

    def _make(self, i, t):
        if self.bg is None:
            self.bg, self.depth_bg = self._background()
        rgb = self.bg.copy()
        dep = self.depth_bg.copy()
        # object moves slowly, stays near the centre region selected by the app selftest
        cx = 0.50 + 0.05 * np.sin(t * 0.6)
        cy = 0.47 + 0.03 * np.sin(t * 0.9 + 1.0)
        ow, oh = self.patch.shape[1], self.patch.shape[0]
        x0 = int(cx * W - ow / 2)
        y0 = int(cy * H - oh / 2)
        rgb[y0:y0 + oh, x0:x0 + ow] = self.patch
        dep[y0:y0 + oh, x0:x0 + ow] = (1400 + self.rng.normal(0, 12, (oh, ow))).astype(np.float32)
        # OAK-like sparse speckle: ~58 % valid, salt noise, a few holes
        dep = dep.astype(np.uint16)
        drop = self.rng.random((H, W)) > 0.58
        dep[drop & (dep > 2000)] = 0
        dep = dep.astype(np.uint16)
        # small salt block noise
        ys = self.rng.integers(0, H - 6, 60)
        xs = self.rng.integers(0, W - 6, 60)
        for y, x in zip(ys, xs):
            dep[y:y + 5, x:x + 5] = 0
        return rgb, dep

    def _img(self, arr, enc):
        m = Image()
        m.height, m.width = arr.shape[0], arr.shape[1]
        m.encoding = enc
        m.is_bigendian = 0
        m.step = arr.strides[0]
        m.data = arr.tobytes()
        return m

    def _ci(self, w, h):
        c = CameraInfo()
        c.width, c.height = w, h
        c.distortion_model = 'plumb_bob'
        c.k = [self.fx, 0.0, w / 2.0, 0.0, self.fx, h / 2.0, 0.0, 0.0, 1.0]
        c.p = [self.fx, 0.0, w / 2.0, 0.0, 0.0, self.fx, h / 2.0, 0.0, 0.0, 0.0, 1.0, 0.0]
        return c

    def step(self):
        t = time.time() - self.t0
        rgb, dep = self._make(0, t)
        stamp = self.get_clock().now().to_msg()
        m = self._img(rgb, 'bgr8')
        m.header.stamp = stamp
        m.header.frame_id = 'oak_rgb_camera_optical_frame'
        self.pub_rgb.publish(m)
        m2 = self._img(dep, '16UC1')
        m2.header.stamp = stamp
        m2.header.frame_id = 'oak_rgb_camera_optical_frame'
        self.pub_dep.publish(m2)
        ci = self._ci(W, H)
        ci.header.stamp = stamp
        ci.header.frame_id = 'oak_rgb_camera_optical_frame'
        self.pub_ci_rgb.publish(ci)
        self.pub_ci_dep.publish(ci)


def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0
    rclpy.init()
    node = FakeOak()
    t0 = time.time()
    while time.time() - t0 < dur:
        node.step()
        rclpy.spin_once(node, timeout_sec=0.0)
        time.sleep(0.05)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
