#!/usr/bin/env python3
"""ROS 2 publishing for the object inspectors (optional — silently disabled without ROS).

Every tracked result is published on a small set of standard-message topics so other ROS 2
nodes (RViz markers, robot navigation, logging bags, rviz2 PointStamped, ...) can consume
the object's position in 3-D and in the image:

    /object_inspector/track           std_msgs/String            JSON with the whole summary
    /object_inspector/track/bbox      std_msgs/Float32MultiArray [x0, y0, x1, y1] normalised
    /object_inspector/track/centroid  geometry_msgs/PointStamped object centroid X, Y, Z (m)
    /object_inspector/track/distance  std_msgs/Float32           robust object distance (m)

The publisher runs in its own daemon thread with its own rclpy node, so it works from the
Qt GUI threads of both apps. Import of rclpy happens inside the thread: if ROS 2 is not
sourced (no /opt/ros/*/setup.bash) the object simply stays disabled and `.error` says why.

Requires: `source /opt/ros/lyrical/setup.bash` in the environment (the launchers do it when
the ROS setup file exists) and, for the venv interpreter, `pip install empy pyyaml lark`.
"""
import json
import queue
import threading
import time


def ros_available():
    """True when rclpy can be imported in this interpreter/environment."""
    try:
        import rclpy  # noqa: F401
        return True
    except Exception:
        return False


def ensure_ros_init(signal_handlers=False):
    """Initialise rclpy once from the main thread (call before starting publisher threads)."""
    try:
        import rclpy
        if not rclpy.ok():
            try:
                rclpy.init(signal_handlers=signal_handlers)
            except TypeError:
                rclpy.init()
        return True
    except Exception:
        return False


class RosTrackPublisher:
    """Publishes tracking results on ROS 2 topics from a background thread."""

    def __init__(self, node_name='object_inspector', ns='/object_inspector',
                 frame_id='camera_color_optical_frame'):
        self.node_name = node_name
        self.ns = ns.rstrip('/')
        self.frame_id = frame_id
        self.enabled = False
        self.error = None
        self.count = 0
        self._q = queue.Queue(maxsize=60)
        self._stop = False
        self._thr = None
        self._node = None
        self._pubs = None
        self._types = None

    def start(self):
        if self._thr is not None:
            return self
        self._thr = threading.Thread(target=self._run, name='ros-track-publisher', daemon=True)
        self._thr.start()
        return self

    def _run(self):
        try:
            import rclpy
            from std_msgs.msg import String, Float32, Float32MultiArray
            from geometry_msgs.msg import PointStamped
            if not rclpy.ok():
                try:
                    rclpy.init(signal_handlers=False)
                except TypeError:
                    rclpy.init()
            node = rclpy.create_node(self.node_name)
            self._node = node
            self._pubs = {
                'track': node.create_publisher(String, self.ns + '/track', 10),
                'bbox': node.create_publisher(Float32MultiArray, self.ns + '/track/bbox', 10),
                'centroid': node.create_publisher(PointStamped, self.ns + '/track/centroid', 10),
                'distance': node.create_publisher(Float32, self.ns + '/track/distance', 10),
            }
            self._types = {'String': String, 'Float32': Float32,
                           'Float32MultiArray': Float32MultiArray, 'PointStamped': PointStamped}
            self.enabled = True
        except Exception as exc:
            self.error = f'{type(exc).__name__}: {exc}'
            return
        while not self._stop:
            try:
                res = self._q.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                self._publish(res)
            except Exception as exc:
                self.error = f'{type(exc).__name__}: {exc}'

    def publish(self, res):
        """Queue one analysis result (dict) for publishing. Cheap; never blocks the GUI."""
        if not self.enabled:
            return False
        try:
            self._q.put_nowait(res)
            return True
        except queue.Full:
            return False

    def _publish(self, res):
        T = self._types
        P = self._pubs
        d = res.get('depth') or {}
        g = res.get('geometry3d') or {}
        c = res.get('color') or {}
        m = res.get('meta') or {}
        sel = res.get('selection') or {}
        trk = res.get('tracking') or {}
        stamp = m.get('stamp_sec')
        try:
            stamp = float(stamp) if stamp is not None else time.time()
        except (TypeError, ValueError):
            stamp = time.time()

        # 1) JSON summary
        summary = {
            'wall_iso': m.get('wall_iso'),
            'stamp': stamp,
            'tracker': trk.get('tracker'),
            'source': trk.get('source'),
            'lost': bool(trk.get('lost')),
            'held': bool(trk.get('held')),
            'bbox_norm': trk.get('bbox_norm'),
            'bbox_px': sel.get('bbox_rgb_px'),
            'distance_m': d.get('smoothed_m', d.get('median_m')),
            'distance_raw_m': d.get('median_m'),
            'distance_std_m': d.get('std_m'),
            'centroid_xyz_m': g.get('centroid_xyz_m'),
            'euclidean_dist_m': g.get('euclidean_dist_m'),
            'size_wh_m': [g.get('width_m'), g.get('height_m')],
            'yaw_deg': g.get('yaw_deg'),
            'color': c.get('name'),
            'dominant': c.get('dominant'),
        }
        msg = T['String']()
        msg.data = json.dumps(summary)
        P['track'].publish(msg)

        # 2) bbox
        bb = trk.get('bbox_norm') or sel.get('bbox_rgb_px') or []
        if len(bb) == 4:
            bmsg = T['Float32MultiArray']()
            bmsg.data = [float(v) for v in bb]
            P['bbox'].publish(bmsg)

        # 3) centroid PointStamped
        xyz = g.get('centroid_xyz_m')
        if xyz and len(xyz) == 3:
            pt = T['PointStamped']()
            pt.header.stamp.sec = int(stamp)
            pt.header.stamp.nanosec = int((stamp - int(stamp)) * 1e9)
            pt.header.frame_id = self.frame_id
            pt.point.x, pt.point.y, pt.point.z = (float(xyz[0]), float(xyz[1]), float(xyz[2]))
            P['centroid'].publish(pt)

        # 4) distance
        dist = d.get('smoothed_m', d.get('median_m'))
        if dist is not None:
            fmsg = T['Float32']()
            fmsg.data = float(dist)
            P['distance'].publish(fmsg)
        self.count += 1

    def stop(self):
        self._stop = True
        if self._thr is not None:
            self._thr.join(timeout=1.5)
        if self._node is not None:
            try:
                self._node.destroy_node()
            except Exception:
                pass
            self._node = None

    def status(self):
        if self.enabled:
            return f'ROS 2 publishing on {self.ns}/track (+bbox, centroid, distance) · {self.count} msgs'
        return f'ROS 2 publishing off{": " + self.error if self.error else ""}'
