#!/usr/bin/env python3
"""depthai_ros_driver configuration shared by the OAK-D inspectors (stdlib only).

`params_yaml(res)` builds the /oak ros__parameters YAML for `depthai_ros_driver` with the
on-device stereo post-processing chain that makes the passive-stereo OAK-D depth usable on
weakly textured scenes.  The chain was chosen from a measured sweep on the real OAK-D
(scene ~1.2 m away, 1080p aligned depth, ROI 0.36..0.64 x 0.32..0.62):

  config                       fps   valid%   ROI valid%   ROI median   ROI sigma
  raw (no filters)            22.5   57.3     70.5         1216 mm      89 mm
  spatial(2 it) + threshold    5.0   67.7     82.2         1191 mm      80 mm
  all (spatial2+temporal+speckle+lr) 3.2  64.5  82.2      1182 mm      80 mm
  spatial(1 it) + temporal + threshold  7.6  72.8  82.9    1198 mm      79 mm   <-- default

So the default is:
  spatial   hole filling + smoothing  (1 iteration, hole radius 2)
  temporal  exponential moving average + persistency (alpha 0.4, delta 20, VALID_2_IN_LAST_4)
  threshold reject < 0.3 m and > 8 m
The speckle filter and the left-right check lowered coverage/fps on this camera without a
useful accuracy gain (measured), so they are left out; subpixel disparity stays at the
DepthAI default.  Cost of the chain vs raw: 22.5 -> 7.6 fps depth (RGB stays ~29 fps), gain:
57 -> 73 % valid pixels overall (70 -> 83 % in the ROI) and lower noise.

Board model: `detect_oak_model()` asks the connected device through the depthai SDK (or a
subprocess using the venv python when the SDK is not importable) and returns e.g. 'OAK-D-LITE';
`model_cfg()` maps it to per-model stream limits, and `params_yaml()/start_driver()` pass the
matching `camera_model:=<MODEL>` to the ROS driver:

  OAK-D-LITE : colour IMX214 (4208x3120) + 2x OV7251 mono (640x480 max, 75 mm baseline)
               -> rgb 1920x1080, stereo 640x400 (stereo 1280x800 is impossible on these mono
               sensors; fullres = rgb 4208x3120)
  OAK-D      : colour IMX378 + 2x OV9282 (1280x800) -> rgb 1920x1080, stereo 1280x800
  other OAK-D variants -> same limits as OAK-D

`start_driver(res)` writes that file to ~/.cache/oak_inspector/params_<res>.yaml and spawns
`ros2 launch depthai_ros_driver driver.launch.py camera_model:=OAK-D params_file:=...` in its
own session (stop it with `stop_driver(proc)`). `usb_present()` checks whether a Luxonis /
Movidius USB device (vendor 03e7) is enumerated.
"""
import glob
import os
import signal
import subprocess
import sys

# Per-model stream limits of the cameras seen in this project.
#   OAK-D-LITE : colour IMX214 (4208x3120) + 2x OV7251 mono (640x480 only, 75 mm baseline)
#                -> stereo can only run at 640x400/640x480 (not 1280x800 like the OAK-D)
#   OAK-D      : colour IMX378 + 2x OV9282 mono (1280x800) -> stereo 1280x800
MODELS = {
    'OAK-D-LITE': {'rgb': (1920, 1080), 'stereo': (640, 400)},
    'OAK-D': {'rgb': (1920, 1080), 'stereo': (1280, 800)},
}
DEFAULT_MODEL = 'OAK-D'

_VALID_DRIVER_MODELS = ('OAK-D-LITE', 'OAK-D', 'OAK-D-PRO', 'OAK-D-PRO-W', 'OAK-D-S2', 'OAK-D-W',
                        'OAK-1', 'OAK-D-POE', 'OAK-D-SR', 'OAK-D-LR', 'OAK-T')
_MODEL_CACHE = None


def _model_norm(name):
    """'OAK-D-LITE' / 'OAK-D-Lite' / 'OAK_D_LITE' -> 'OAK-D-LITE'."""
    n = (name or '').strip().upper().replace('_', '-')
    return n


def _query_model_sdk():
    """Ask the connecting depthai SDK for the device name (downloads firmware, ~2-4 s)."""
    try:
        import depthai as dai
    except Exception:
        depthai_py = os.environ.get('OAK_SDK_PY')
        if not depthai_py:
            for cand in ('/home/farshid/.venv/bin/python', sys.executable):
                if cand and os.path.exists(cand) and cand != sys.executable:
                    depthai_py = cand
                    break
        if not depthai_py:
            return None
        code = ('import depthai as d\n'
                'i=d.Device.getAllAvailableDevices()\n'
                'print(d.Device(i[0]).getDeviceName() if i else "")\n')
        try:
            out = subprocess.run([depthai_py, '-c', code], capture_output=True, text=True,
                                 timeout=30)
            return _model_norm(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else None
        except Exception:
            return None
    try:
        infos = dai.Device.getAllAvailableDevices()
        if not infos:
            return None
        dev = dai.Device(infos[0])
        try:
            return _model_norm(dev.getDeviceName())
        finally:
            try:
                dev.close()
            except Exception:
                pass
    except Exception:
        return None


def detect_oak_model(force=False):
    """Board name of the connected OAK device, e.g. 'OAK-D-LITE' (cached; default 'OAK-D')."""
    global _MODEL_CACHE
    if _MODEL_CACHE is not None and not force:
        return _MODEL_CACHE
    name = _query_model_sdk() if usb_present() else None
    if name and name in _VALID_DRIVER_MODELS:
        _MODEL_CACHE = name
    elif name and name.startswith('OAK-D'):
        _MODEL_CACHE = 'OAK-D'          # unknown OAK-D variant -> generic model
    else:
        _MODEL_CACHE = DEFAULT_MODEL
    return _MODEL_CACHE


def model_cfg(model=None):
    """Stream limits + driver camera_model string for the detected (or given) board."""
    m = _model_norm(model) if model else detect_oak_model()
    cfg = dict(MODELS.get(m, MODELS[DEFAULT_MODEL]))
    cfg['model'] = m if m in _VALID_DRIVER_MODELS else DEFAULT_MODEL
    return cfg


def stereo_block(model=None):
    """YAML block for the `stereo:` node (filter chain measured, resolution per model)."""
    cfg = model_cfg(model)
    sw, sh = cfg['stereo']
    return (f'    stereo:\n'
            f'      i_width: {sw}\n'
            f'      i_height: {sh}\n'
            '      i_enable_spatial_filter: true\n'
            '      i_spatial_filter_iterations: 1\n'
            '      i_spatial_filter_hole_filling_radius: 2\n'
            '      i_enable_temporal_filter: true\n'
            '      i_temporal_filter_alpha: 0.4\n'
            '      i_temporal_filter_delta: 20\n'
            '      i_temporal_filter_persistency: VALID_2_IN_LAST_4\n'
            '      i_enable_threshold_filter: true\n'
            '      i_threshold_filter_min_range: 300\n'
            '      i_threshold_filter_max_range: 8000\n'
            '      i_subpixel: true\n')


def params_yaml(res='1080p', model=None):
    """Full /oak ros__parameters YAML for `res` in {'1080p', 'fullres'} and the board model.

    Stream resolutions follow the board: OAK-D-LITE gets RGB 1920x1080 + stereo 640x400
    (OV7251 mono cameras are 640x480 max; 1280x800 would be rejected/clamped), the OAK-D
    family RGB 1920x1080 + stereo 1280x800.  fullres = max colour resolution (IMX214 4208x3120
    on the Lite, IMX378 4000x3000 on the OAK-D) — heavy, see docs/depth-diagnostics.md.
    """
    cfg = model_cfg(model)
    if res == 'fullres':
        if cfg['model'] == 'OAK-D-LITE':
            rgb_block = ('    rgb:\n'
                         '      i_width: 4208\n'
                         '      i_height: 3120\n'
                         '      i_use_max_resolution_possible: true\n'
                         '      i_publish_full_resolution: true\n')
        else:
            rgb_block = ('    rgb:\n'
                         '      i_publish_full_resolution: true\n'
                         '      i_use_max_resolution_possible: true\n')
    else:
        rw, rh = cfg['rgb']
        rgb_block = (f'    rgb:\n'
                     f'      i_width: {rw}\n'
                     f'      i_height: {rh}\n'
                     '      i_use_max_resolution_possible: true\n'
                     '      i_publish_full_resolution: false\n')
    return ('/oak:\n  ros__parameters:\n'
            '    pipeline_gen:\n      i_pipeline_type: RGBD\n'
            + rgb_block + stereo_block(cfg['model']))


def usb_present():
    """True when a device with USB vendor id 03e7 (Luxonis / Intel Movidius) is enumerated."""
    for f in glob.glob('/sys/bus/usb/devices/*/idVendor'):
        try:
            with open(f) as fh:
                if fh.read().strip().lower() == '03e7':
                    return True
        except OSError:
            continue
    return False


def driver_running():
    """True when a `ros2 launch depthai_ros_driver ...` process exists."""
    try:
        out = subprocess.run(['pgrep', '-f', 'ros2 launch depthai_ros_driver'],
                             capture_output=True, text=True)
        return out.returncode == 0
    except Exception:
        return False


def start_driver(res='1080p', cache_dir=None, log_name='driver.log', distro=None, model=None):
    """Spawn the driver with the generated parameters (detects the board model if None)."""
    cache = os.path.expanduser(cache_dir or '~/.cache/oak_inspector')
    os.makedirs(cache, exist_ok=True)
    cfg = model_cfg(model)
    model_name = cfg['model']
    pfile = os.path.join(cache, f'params_{res}_{model_name}.yaml')
    with open(pfile, 'w') as fh:
        fh.write(params_yaml(res, model_name))
    distro = distro or os.environ.get('ROS_DISTRO', 'lyrical')
    logf = open(os.path.join(cache, log_name), 'w')
    cmd = ['bash', '-lc',
           f'source /opt/ros/{distro}/setup.bash && exec ros2 launch depthai_ros_driver '
           f'driver.launch.py camera_model:={model_name} params_file:={pfile}']
    try:
        return subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT,
                                start_new_session=True)
    except Exception:
        return None


def stop_driver(proc):
    """Stop a driver started by start_driver()."""
    if proc is None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGINT)
        proc.wait(timeout=6)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
