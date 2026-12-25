#!/usr/bin/env python3
"""One-window live check: OAK-D RGB + OAK-D depth + laptop webcam (ROS 2 Lyrical).

Run:  source /opt/ros/lyrical/setup.bash && /usr/bin/python3 ~/ros2_oak_viewer.py
"""
import sys
import time

import numpy as np
import cv2
from PyQt6 import QtCore, QtGui, QtWidgets

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class FrameIn(Node):
    def __init__(self):
        super().__init__('oak_viewer')
        self.bridge = CvBridge()
        self.rgb = None          # numpy RGB
        self.depth_c = None      # numpy BGR colourised
        self.rgb_stamp = self.depth_stamp = 0.0
        self.rgb_rate = self.depth_rate = 0.0
        self._rgb_n = self._depth_n = 0
        self._rgb_t0 = self._depth_t0 = time.time()
        self.create_subscription(Image, '/oak/rgb/image_raw', self._rgb_cb, qos_profile_sensor_data)
        self.create_subscription(Image, '/oak/stereo/image_raw', self._depth_cb, qos_profile_sensor_data)

    def _count(self, which):
        now = time.time()
        if which == 'rgb':
            self._rgb_n += 1
            if now - self._rgb_t0 >= 1.0:
                self.rgb_rate = self._rgb_n / (now - self._rgb_t0)
                self._rgb_n, self._rgb_t0 = 0, now
        else:
            self._depth_n += 1
            if now - self._depth_t0 >= 1.0:
                self.depth_rate = self._depth_n / (now - self._depth_t0)
                self._depth_n, self._depth_t0 = 0, now

    def _rgb_cb(self, msg):
        try:
            arr = self.bridge.imgmsg_to_cv2(msg, desired_encoding='rgb8')
        except Exception as e:
            self.get_logger().warn(f'rgb convert: {e}')
            return
        self.rgb = arr
        self.rgb_stamp = time.time()
        self._count('rgb')

    def _depth_cb(self, msg):
        try:
            d = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        except Exception as e:
            self.get_logger().warn(f'depth convert: {e}')
            return
        if d.ndim == 3:
            d = d[..., 0]
        if d.dtype == np.uint16:
            # millimetres -> clamp 0.2..4 m for a readable colour map
            s = np.clip(d.astype(np.float32) / 4000.0, 0, 1)
            s = cv2.applyColorMap((s * 255).astype(np.uint8), cv2.COLORMAP_JET)
            s[d == 0] = (0, 0, 0)
            self.depth_c = s
        else:
            self.depth_c = cv2.applyColorMap((np.clip(d, 0, 255)).astype(np.uint8), cv2.COLORMAP_JET)
        self.depth_stamp = time.time()
        self._count('depth')


class Webcam(QtCore.QThread):
    frame = QtCore.pyqtSignal(object)

    def __init__(self, index=0):
        super().__init__()
        self.index = index
        self.running = True
        self.rate = 0.0

    def run(self):
        cap = cv2.VideoCapture(self.index, cv2.CAP_V4L2)
        n, t0 = 0, time.time()
        while self.running:
            ok, f = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            self.frame.emit(f)
            n += 1
            now = time.time()
            if now - t0 >= 1.0:
                self.rate = n / (now - t0)
                n, t0 = 0, now
        cap.release()


class Panel(QtWidgets.QLabel):
    """QLabel that keeps an aspect ratio and paints a numpy image."""

    def __init__(self, title):
        super().__init__()
        self.title = title
        self.buf = None
        self.rate = 0.0
        self.info = ''
        self.setMinimumSize(480, 300)
        self.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet('background:#111; color:#ddd; font-size:14pt;')
        self.setText(f'{title}\nwaiting…')

    def set_image(self, bgr_img, info=''):
        self.buf = bgr_img
        self.info = info
        self._repaint()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._repaint()

    def _repaint(self):
        if self.buf is None:
            return
        h, w = self.buf.shape[:2]
        rgb = cv2.cvtColor(self.buf, cv2.COLOR_BGR2RGB)
        qi = QtGui.QImage(rgb.data, w, h, rgb.strides[0], QtGui.QImage.Format.Format_RGB888).copy()
        pm = QtGui.QPixmap.fromImage(qi).scaled(
            self.size(), QtCore.Qt.AspectRatioMode.KeepAspectRatio,
            QtCore.Qt.TransformationMode.SmoothTransformation)
        self.setPixmap(pm)

    def paintEvent(self, ev):
        super().paintEvent(ev)
        if self.buf is None:
            return
        p = QtGui.QPainter(self)
        p.setPen(QtGui.QColor(0, 255, 0))
        f = QtGui.QFont('Sans', 13, QtGui.QFont.Weight.Bold)
        p.setFont(f)
        txt = f'{self.title}   {self.info}'
        r = p.fontMetrics().boundingRect(txt)
        p.fillRect(QtCore.QRect(6, 6, r.width() + 12, r.height() + 8), QtGui.QColor(0, 0, 0, 170))
        p.drawText(12, 12 + r.height() - 4, txt)
        p.end()


class Viewer(QtWidgets.QWidget):
    def __init__(self, node: FrameIn, cam: Webcam):
        super().__init__()
        self.node = node
        self.cam = cam
        self.setWindowTitle('OAK-D check — RGB | Depth | Webcam')
        self.resize(1600, 1000)
        grid = QtWidgets.QGridLayout(self)
        grid.setSpacing(4)
        self.p_rgb = Panel('OAK-D RGB  /oak/rgb/image_raw')
        self.p_dep = Panel('OAK-D depth  /oak/stereo/image_raw')
        self.p_cam = Panel('Laptop webcam  /dev/video0')
        grid.addWidget(self.p_rgb, 0, 0)
        grid.addWidget(self.p_dep, 0, 1)
        grid.addWidget(self.p_cam, 1, 0, 1, 2)

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)
        cam.frame.connect(self.on_cam)
        self._last_cam = None

    def on_cam(self, f):
        self._last_cam = f

    def tick(self):
        rclpy.spin_once(self.node, timeout_sec=0.0)
        now = time.time()
        if self.node.rgb is not None and now - self.node.rgb_stamp < 3:
            bgr = cv2.cvtColor(self.node.rgb, cv2.COLOR_RGB2BGR)
            h, w = bgr.shape[:2]
            self.p_rgb.set_image(bgr, f'{w}x{h}  {self.node.rgb_rate:.1f} fps')
        else:
            self.p_rgb.buf = None
            self.p_rgb.setText('OAK-D RGB\nno frames')
        if self.node.depth_c is not None and now - self.node.depth_stamp < 3:
            h, w = self.node.depth_c.shape[:2]
            self.p_dep.set_image(self.node.depth_c, f'{w}x{h}  16UC1 mm  {self.node.depth_rate:.1f} fps')
        else:
            self.p_dep.buf = None
            self.p_dep.setText('OAK-D depth\nno frames')
        if self._last_cam is not None:
            h, w = self._last_cam.shape[:2]
            self.p_cam.set_image(self._last_cam, f'{w}x{h}  {self.cam.rate:.1f} fps')
        else:
            self.p_cam.setText('Webcam\nno frames')

    def keyPressEvent(self, ev):
        if ev.key() in (QtCore.Qt.Key.Key_Q, QtCore.Qt.Key.Key_Escape):
            self.close()


def main():
    rclpy.init()
    node = FrameIn()
    cam = Webcam(0)
    cam.start()
    app = QtWidgets.QApplication(sys.argv)
    w = Viewer(node, cam)
    w.show()
    rc = app.exec()
    cam.running = False
    cam.wait(1000)
    node.destroy_node()
    rclpy.shutdown()
    sys.exit(rc)


if __name__ == '__main__':
    main()
