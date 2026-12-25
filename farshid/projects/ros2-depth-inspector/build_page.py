#!/usr/bin/env python3
"""Build farshid/projects/ros2-depth-inspector/index.html from the files in this folder.

Every code snippet is read from disk and HTML-escaped, so the page always matches the
shipped source. Run from this folder: python3 build_page.py
"""
import html
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

CSS = """
:root{--bg:#0a0d12;--panel:#101721;--panel2:#0d141d;--bd:#1f2a3a;--tx:#e8eef7;--mut:#8fa0b5;--faint:#5c6a7e;--cy:#38bdf8;--gr:#34d399;--am:#fbbf24;--or:#fb923c;--rd:#f87171;--vi:#a78bfa}
*{box-sizing:border-box} html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.6 -apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif}
.wrap{max-width:1060px;margin:0 auto;padding:0 24px 80px}
header.top{padding:34px 0 8px;border-bottom:1px solid var(--bd);margin-bottom:26px}
.kick{font:700 13px Menlo,monospace;letter-spacing:.14em;color:var(--cy)}
h1{font-size:clamp(30px,5vw,52px);line-height:1.08;margin:12px 0 14px;letter-spacing:-.02em}
.lede{color:var(--mut);font-size:19px;max-width:860px;margin:0 0 16px}
.meta{font:13px Menlo,monospace;color:var(--faint);margin-bottom:14px}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 0}
.chip{font:700 13px Menlo,monospace;padding:8px 14px;border-radius:999px;border:1px solid var(--bd);background:var(--panel);color:var(--mut)}
.chip b{color:var(--tx)}
.hero{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:26px 0}
.hero figure{margin:0;background:var(--panel);border:1px solid var(--bd);border-radius:14px;overflow:hidden}
.hero img{display:block;width:100%;height:100%;max-height:420px;object-fit:contain;background:#000}
.hero.single{grid-template-columns:1fr}
.hero.single img{max-height:520px}
.hero figcaption{padding:9px 13px;font:12px Menlo,monospace;color:var(--faint);border-top:1px solid var(--bd)}
nav.toc{background:var(--panel2);border:1px solid var(--bd);border-radius:14px;padding:14px 18px;margin:22px 0 34px}
nav.toc ol{margin:0;padding-left:20px;columns:2;column-gap:34px}
nav.toc li{margin:3px 0} nav.toc a{color:var(--mut);text-decoration:none} nav.toc a:hover{color:var(--cy)}
section{margin:40px 0 0;scroll-margin-top:16px}
h2{font-size:29px;letter-spacing:-.01em;margin:0 0 6px}
h3{font-size:19px;margin:14px 0 6px}
p{margin:8px 0} p.sub{color:var(--mut)}
.sec-kick{font:700 12px Menlo,monospace;letter-spacing:.12em;color:var(--faint);text-transform:uppercase;margin-bottom:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:16px 0}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}
.four{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}
.box{background:var(--panel);border:1px solid var(--bd);border-radius:13px;padding:14px 16px}
.box .lab{font:700 12px Menlo,monospace;color:var(--faint);letter-spacing:.08em;text-transform:uppercase}
.box .val{font-size:23px;font-weight:700;margin:4px 0 2px} .box .sub{color:var(--mut);font-size:14px}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--bd);border-radius:13px;overflow:hidden;margin:14px 0}
th,td{text-align:left;padding:10px 14px;border-bottom:1px solid var(--bd);vertical-align:top;font-size:15px}
th{font:700 12px Menlo,monospace;color:var(--faint);letter-spacing:.08em;text-transform:uppercase}
tr:last-child td{border-bottom:0} td:first-child{color:var(--mut)}
pre{margin:0;overflow:auto;padding:14px 16px;background:#0b111a;border:1px solid var(--bd);border-radius:11px;font:13.5px/1.55 Menlo,monospace;color:#dbe7f3}
pre.term{margin:12px 0}
code{font-family:Menlo,monospace}
figure.shot{margin:16px 0;background:var(--panel);border:1px solid var(--bd);border-radius:14px;overflow:hidden}
figure.shot img{display:block;width:100%;height:auto}
figure.shot figcaption{padding:9px 13px;font:12px Menlo,monospace;color:var(--faint);border-top:1px solid var(--bd)}
details.code{margin:12px 0;background:var(--panel);border:1px solid var(--bd);border-radius:13px;overflow:hidden}
details.code summary{cursor:pointer;padding:13px 16px;font:700 14px Menlo,monospace;color:var(--tx);display:flex;justify-content:space-between;gap:12px;list-style:none}
details.code summary::-webkit-details-marker{display:none}
details.code summary .dl{color:var(--faint);font-weight:400}
details.code[open] summary{border-bottom:1px solid var(--bd)}
.codewrap{position:relative} .rawlink{position:absolute;top:8px;right:12px;font:12px Menlo,monospace;color:var(--cy);text-decoration:none;opacity:.85}
details.code pre{border:0;border-radius:0;max-height:620px}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:14px 0}
.fbox{background:var(--panel);border:1px solid var(--bd);border-radius:11px;padding:9px 13px;font:700 14px Menlo,monospace}
.fbox small{display:block;font-weight:400;color:var(--mut);font-size:12px}
.arr{color:var(--faint);font-size:20px} .arr span{display:block;font:11px Menlo,monospace;color:var(--faint);text-align:center}
.gotchas{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:16px 0}
.gotchas .g{background:var(--panel);border:1px solid var(--bd);border-left:3px solid var(--am);border-radius:11px;padding:12px 15px}
.gotchas .g p{color:var(--mut);font-size:14.5px;margin:4px 0 0}
.gotchas .g h3{font-size:17px}
ul.clean{margin:10px 0;padding-left:22px;color:var(--mut)} ul.clean li{margin:5px 0} ul.clean b{color:var(--tx)}
a{color:var(--cy)}
.gal{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:16px 0}
.gal .card{display:block;text-decoration:none;background:var(--panel);border:1px solid var(--bd);border-radius:12px;overflow:hidden}
.gal .card img{display:block;width:100%;height:auto}
.gal .card span{display:block;padding:8px 10px;font:12px Menlo,monospace;color:var(--mut)}
footer{margin-top:56px;border-top:1px solid var(--bd);padding-top:16px;font:13px Menlo,monospace;color:var(--faint);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media(max-width:760px){.hero,.two,.three,.four,.gotchas,.gal{grid-template-columns:1fr} nav.toc ol{columns:1}}
"""


def code_block(rel: str, title: str) -> str:
    src = (HERE / rel).read_text(encoding="utf-8", errors="replace")
    esc = html.escape(src)
    return (
        f'<details class="code"><summary><span>{html.escape(title)}</span>'
        f'<span class="dl">open file ↗</span></summary><div class="codewrap">'
        f'<a class="rawlink" href="{rel}">{rel}</a><pre><code>{esc}</code></pre></div></details>'
    )


def detail(rel: str, title: str, open_: bool = False) -> str:
    b = code_block(rel, title)
    if open_:
        b = b.replace('<details class="code">', '<details class="code" open>', 1)
    return b


def main() -> None:
    css = CSS
    parts = []
    A = parts.append

    A(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Two depth cameras, one window — RealSense D415 + OAK-D on ROS 2</title>
<meta name="description" content="ROS 2 Lyrical workbench for an Intel RealSense D415 and a Luxonis OAK-D / OAK-D-LITE: live RGB + aligned depth in one window, drag-to-select multi-cue object tracking (depth + colour + SIFT + NCC + Kalman), live distance and 3D measurements, and tracked results published on /object_inspector/track. Full code, install steps, tests and screenshots.">
<meta name="author" content="Dr. Farshid Pirahansiah">
<style>{css}</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <div class="kick">ROS 2 · DEPTH CAMERAS · 25 DEC 2026 · UBUNTU 26.04</div>
  <h1>Two depth cameras, one window, one tracked object.</h1>
  <p class="lede">An <b>Intel RealSense D415</b> and a <b>Luxonis OAK-D / OAK-D-LITE</b> on ROS 2 Lyrical: both RGB + aligned depth in one window. Drag a box on any view and the shared multi-cue tracker follows the object's distance and 3D position frame after frame — while the result is published on ROS 2 topics. Full text, every source file, install steps and test results are on this page.</p>
  <div class="meta">REALSENSE D415 · OAK-D / OAK-D-LITE · ROS 2 LYRICAL · PYTHON · OPENCV · PYQT6 · UBUNTU 26.04</div>
  <div class="chips"><span class="chip">D415 depth <b>97.7% valid</b></span><span class="chip">OAK-D <b>57.3 → 72.8% valid</b></span><span class="chip"><b>640×400</b> OAK-D-LITE stereo</span><span class="chip"><b>4 cues</b> + Kalman</span><span class="chip">ROS 2 <b>/object_inspector/track</b></span></div>
  <div class="hero single">
    <figure><img src="images/realsense_inspector_ui.jpg" alt="RealSense Object Inspector with a green box on a wall patch, 2.239 m distance, 3D geometry and colour statistics"><figcaption>D415 INSPECTOR · 2.239 m · 3-frame median · 3D geometry + colour panel</figcaption></figure>
  </div>
</header>

<nav class="toc"><ol>
<li><a href="#goal">The goal</a></li>
<li><a href="#physics">Two cameras, two depth physics</a></li>
<li><a href="#oak-filter">OAK-D depth filter sweep</a></li>
<li><a href="#oak-lite">OAK-D-LITE is a different camera</a></li>
<li><a href="#tracker">Four cues + Kalman, with guards</a></li>
<li><a href="#apps">Three inspectors, one shared core</a></li>
<li><a href="#ros2">ROS 2 in and out</a></li>
<li><a href="#install">Install ROS 2 Lyrical + the OAK driver</a></li>
<li><a href="#verified">What was tested</a></li>
<li><a href="#gotchas">Things that cost time</a></li>
<li><a href="#runbook">Run it</a></li>
<li><a href="#files">All files in this folder</a></li>
</ol></nav>
""")

    # 01 goal
    A("""
<section id="goal">
<div class="sec-kick">01 · Main goal</div>
<h2>See both depths at once, select an object, keep its distance</h2>
<p class="sub">The goal was simple to describe and tricky to make reliable: <b>two depth cameras, live in one window, drag a box on any object, and get its distance and 3D position tracked across frames</b> — then hand the tracked result to ROS 2. The workbench runs on an Ubuntu 26.04 laptop with ROS 2 Lyrical, an Intel RealSense D415 on USB and a Luxonis OAK-D-LITE on USB through <code>depthai_ros_driver</code>.</p>
<div class="flow">
  <div class="fbox">RealSense D415<small>1920×1080 colour · pyrealsense2</small></div><div class="arr">→<span>USB</span></div>
  <div class="fbox">RGB + depth<small>aligned 1920×1080</small></div><div class="arr">→<span></span></div>
  <div class="fbox">MultiCueTracker<small>depth + HSV + SIFT + NCC + Kalman</small></div>
</div>
<div class="flow">
  <div class="fbox">OAK-D-LITE<small>depthai_ros_driver 3.5</small></div><div class="arr">→<span>/oak/*</span></div>
  <div class="fbox">RGB + depth<small>realigned 1920×1080 or 640×400</small></div><div class="arr">→<span></span></div>
  <div class="fbox">Measurements + ROS 2<small>/object_inspector/track*</small></div>
</div>
<div class="four">
  <div class="box"><div class="lab">One window</div><div class="val">2 cameras</div><div class="sub">RGB on top, aligned depth below, per camera</div></div>
  <div class="box"><div class="lab">Tracking</div><div class="val">4 cues</div><div class="sub">depth, HSV colour, SIFT, NCC + 8-state Kalman</div></div>
  <div class="box"><div class="lab">D415 blank wall</div><div class="val">97.7%</div><div class="sub">valid depth · active IR pattern projector</div></div>
  <div class="box"><div class="lab">ROS 2 output</div><div class="val">4 topics</div><div class="sub">JSON + bbox + PointStamped + distance</div></div>
</div>
<p class="sub">Same story as the earlier <a href="../oak-d-wifi/">OAK-D WiFi page</a>: the camera does the physics, the host software has to measure why it fails before fixing it. Here the two cameras disagree on a blank wall for a physical reason, and one OAK-D-LITE has sensors that cannot run the OAK-D's stereo mode.</p>
</section>
""")

    # 02 physics
    A("""
<section id="physics">
<div class="sec-kick">02 · Depth physics</div>
<h2>Two cameras, two ways of measuring depth</h2>
<p class="sub">The first scene was a plain wall. That is a brutal scene for stereo and it separated the two devices immediately. The RealSense D415 has an IR pattern projector that paints texture onto a featureless wall; the OAK-D has passive stereo only and has to find texture that is not there.</p>
<table>
<tr><th>Item</th><th>Intel RealSense D415</th><th>Luxonis OAK-D / OAK-D-LITE</th></tr>
<tr><td>Depth method</td><td>active stereo: IR pattern projector + stereo</td><td>passive stereo, no projector</td></tr>
<tr><td>Blank-wall valid depth</td><td><b>97.7% valid, smooth</b></td><td>40–60% (measured raw 57.3%, speckled)</td></tr>
<tr><td>Colour stream</td><td>1920×1080 @ 30 fps</td><td>OAK-D: IMX378 · OAK-D-LITE: IMX214 4208×3120</td></tr>
<tr><td>Depth stream</td><td>1280×720 @ 30 fps, aligned to 1080p</td><td>1280×800 on OAK-D · <b>640×400 on OAK-D-LITE</b></td></tr>
<tr><td>Camera baseline</td><td>55 mm</td><td>75 mm</td></tr>
</table>
<figure class="shot"><img src="images/oak_inspector_ui.jpg" alt="OAK-D Object Inspector: RGB and depth views with a green tracking box, 0.830 m live distance, and a measurement sidebar"><figcaption>OAK-D INSPECTOR · 0.830 m live distance · status bar says the winning cue (<code>depth</code>)</figcaption></figure>
<p class="sub">For the OAK-D the honest report is <b>active vs passive stereo</b>, not a bug. The way to get good OAK depth is to point it at textured objects at 0.4–4 m, keep 1080p stereo on the larger model, and measure the filter chain. A dark perforated mesh at 0.4–0.9 m dropped both sensors to roughly 6–7% valid in the ROI: no software fixes IR absorption.</p>
</section>
""")

    # 03 oak filter
    A("""
<section id="oak-filter">
<div class="sec-kick">03 · OAK-D depth, measured</div>
<h2>The OAK-D depth filter sweep</h2>
<p class="sub">The depthai ROS driver exposes a chain of on-device post-processing filters. They were swept on the real camera, one config at a time, on the same scene (~1.2 m away, aligned 1080p depth), measuring depth fps, valid-pixel %, ROI valid %, ROI median and robust sigma (ROI 0.36–0.64 × 0.32–0.62).</p>
<table>
<tr><th>Stereo filter config</th><th>depth fps</th><th>valid %</th><th>ROI valid %</th><th>ROI median</th><th>ROI sigma</th></tr>
<tr><td>raw (no filters)</td><td>22.5</td><td>57.3</td><td>70.5</td><td>1216 mm</td><td>89 mm</td></tr>
<tr><td>temporal + threshold</td><td>11.9</td><td>64.4</td><td>76.2</td><td>1197 mm</td><td>79 mm</td></tr>
<tr><td>spatial(1) + threshold, 1280×720</td><td>10.8</td><td>65.4</td><td>78.0</td><td>1200 mm</td><td>80 mm</td></tr>
<tr><td><b>spatial(1) + temporal + threshold ← chosen</b></td><td><b>7.6</b></td><td><b>72.8</b></td><td><b>82.9</b></td><td>1198 mm</td><td>79 mm</td></tr>
<tr><td>spatial(1) + speckle + threshold</td><td>5.3</td><td>54.8</td><td>73.4</td><td>1190 mm</td><td>79 mm</td></tr>
<tr><td>spatial(1) + temporal + speckle + threshold</td><td>4.6</td><td>61.4</td><td>78.6</td><td>1192 mm</td><td>79 mm</td></tr>
<tr><td>spatial(2) + temporal + speckle + LR-check + threshold</td><td>3.2</td><td>64.5</td><td>82.2</td><td>1182 mm</td><td>80 mm</td></tr>
<tr><td>spatial(2) + threshold</td><td>5.0</td><td>67.7</td><td>82.2</td><td>1191 mm</td><td>80 mm</td></tr>
</table>
<ul class="clean">
<li><b>More filtering is not better.</b> Speckle filtering reduced coverage and fps on this unit; turning the left-right check on/off produced identical numbers, so it was dropped.</li>
<li><b>Chosen chain:</b> spatial (1 iteration, hole-fill radius 2) + temporal (alpha 0.4, delta 20, persistency VALID_2_IN_LAST_4) + threshold 0.3–8 m + subpixel disparity. 57 → 73% valid overall, 70 → 83% in the ROI, at a usable 7.6 depth fps (colour stays around 29 fps).</li>
<li>The filter config lives in <b>oak_driver_params.py</b>, shared by the OAK inspector and the dual-camera window, so both use the exact same chain.</li>
</ul>
""" + detail("code/viewer/oak_driver_params.py", "oak_driver_params.py — OAK driver YAML (filtered stereo chain), model detection and start/stop helpers") + """
<p class="sub">Docs: <a href="docs/depth-diagnostics.md">depth-diagnostics.md</a> — device/firmware check, crash dumps and the full sweep.</p>
</section>
""")

    # 04 oak-lite
    A("""
<section id="oak-lite">
<div class="sec-kick">04 · Model-aware framework</div>
<h2>Then an OAK-D-LITE arrived — and 1280×800 stereo was impossible</h2>
<p class="sub">The compact OAK-D-LITE has two OV7251 mono sensors that only do 640×480, plus an IMX214 colour sensor (4208×3120). Running stereo at 1280×800 cannot work. The framework now detects the board model (depthai SDK, or a subprocess to the venv Python when the app runs under <code>/usr/bin/python3</code>), adapts the stereo size, and passes the matching <code>camera_model</code> to <code>depthai_ros_driver</code>.</p>
<table>
<tr><th>Model</th><th>Stereo</th><th>RGB (1080p mode)</th><th>Full-res</th></tr>
<tr><td>OAK-D / OAK-D-S2 / Pro</td><td>1280×800</td><td>1920×1080</td><td>max</td></tr>
<tr><td><b>OAK-D-LITE</b></td><td><b>640×400</b></td><td>1920×1080</td><td>4208×3120</td></tr>
</table>
<p class="sub">On the Lite the same filtered config ran at about 22 fps RGB and 22 fps aligned depth — the small sensors are faster, though depth is coarser because the 640×400 map is upscaled. Real OAK-D-LITE selftest: 69 live updates, 0.424 m, <code>lost=False</code>; dual window with the D415: both columns live, D415 63 updates / 2.223 m / sift, OAK 50 updates / 0.445 m / hold, <code>DUAL_SELFTEST_OK</code>.</p>
<figure class="shot"><img src="images/oak_lite_selftest_ui.jpg" alt="OAK-D-LITE selftest UI with RGB and depth panels"><figcaption>OAK-D-LITE SELFTEST · 1920×1080 RGB + 640×400 upscaled depth · header shows live fps and valid-depth percentage</figcaption></figure>
</section>
""")

    # 05 tracker
    A("""
<section id="tracker">
<div class="sec-kick">05 · Tracking</div>
<h2>Four cues, one Kalman filter, and guards for every failure mode</h2>
<p class="sub">Selecting an object gives a box and a distance. Keeping them through motion, sparse depth and same-depth background is the real work. <code>MultiCueTracker</code> fuses four cues on every frame and refuses candidates that fail geometric plausibility checks. The regression suite runs without a camera and uses a real D415 blank-wall capture.</p>
<table>
<tr><th>Cue</th><th>What it does</th><th>Guard / what it fixed</th></tr>
<tr><td>Depth band</td><td>pixels within ±8/16/28% of the object distance inside the predicted box; connected components scored by IoU with the predicted box</td><td>a component larger than 1.7× the predicted box is rejected — a same-depth wall flooded the window and grew the box to the full frame; IoU scoring stops a 72×21 px speck winning over the object</td></tr>
<tr><td>HSV colour</td><td>back-projection of a 30×16 hue×saturation histogram (multi-colour: keeps every dominant colour of the selection)</td><td>switched off when the back-projection has no contrast between the box and its ring — on a blue-grey wall the histogram saturates everywhere and produces noise</td></tr>
<tr><td>SIFT</td><td>keypoint matching against a template crop → RANSAC similarity transform (position + scale)</td><td>inliers ≥ 12, inlier ratio ≥ 0.25, validation every 10th frame, whole-frame re-acquisition after 2 missed frames</td></tr>
<tr><td>NCC</td><td><code>cv2.matchTemplate(TM_CCOEFF_NORMED)</code> of the grey template at 3 scales</td><td>only for textured templates (mean |Sobel| ≥ 6, std ≥ 8) and only when the best peak beats the second peak by ≥ 0.03 — blocks the fake 0.9+ match a featureless wall gives</td></tr>
<tr><td>Kalman</td><td>8-state constant-velocity filter on (cx, cy, w, h) + velocities</td><td>predicts the search window, smooths the box, carries through short occlusions (velocity decays 0.55/frame), snaps on a real jump (IoU &lt; 0.15); larger w/h measurement noise slows size adaptation</td></tr>
</table>
<p class="sub">Fusion order: <code>depth+color &gt; depth &gt; color &gt; SIFT &gt; NCC &gt; hold</code>. A candidate is plausible only when its area is 0.30–1.7× the prediction, aspect 0.45–2.2×, centre shift ≤ 0.22 and the distance re-measure is within ±20% of the previous. When nothing is plausible the Kalman prediction is held (the box does not drift). <code>lost</code> is reported only after 45 frames with neither a visual cue nor matching depth, and clears itself when matching depth returns.</p>
<table>
<tr><th>Regression test (tests/test_tracker.py)</th><th>Result</th></tr>
<tr><td>Moving object on a different-depth background</td><td>IoU 0.92</td></tr>
<tr><td>Moving object at the same depth as the background wall</td><td>IoU 0.96</td></tr>
<tr><td>Flat featureless plane</td><td>IoU 1.00 — box never expands</td></tr>
<tr><td>Jump in position + depth + scale</td><td>SIFT re-acquires</td></tr>
<tr><td>Approaching object</td><td>IoU 0.83, 30 mm median depth error</td></tr>
<tr><td>4-frame occlusion then reappearance</td><td>IoU 0.97</td></tr>
<tr><td>Real D415 blank-wall capture</td><td>IoU 1.00, z 1804 ± 4 mm, no lost</td></tr>
</table>
""" + detail("code/viewer/object_tracker.py", "object_tracker.py — MultiCueTracker: depth band + HSV colour + SIFT + NCC + 8-state Kalman (shared by all apps)") + detail("code/tests/test_tracker.py", "test_tracker.py — offline regression suite (no camera needed); ends with ALL TESTS PASSED") + detail("code/tests/fake_oak.py", "fake_oak.py — synthetic /oak/* publisher (1280×720 RGB + noisy 16UC1 depth) for tests without a camera") + """
</section>
""")

    # 06 apps
    A("""
<section id="apps">
<div class="sec-kick">06 · The apps</div>
<h2>Three inspectors and a viewer on one shared core</h2>
<p class="sub">Every app selects an object the same way — drag on the RGB or depth view, or single click for a quick box — and then tracks it using the shared tracker. The panel shows robust distance statistics, 3D geometry and colour of the object pixels only, background suppressed.</p>
<ul class="clean">
<li><b>Dual Object Inspector</b> (<code>dual_object_inspector.py</code>) — one window, RealSense D415 on the left and OAK-D on the right, each with RGB + colourised aligned depth. Headers show live fps and depth-valid %; top-right shows <code>RealSense: live · OAK ROS 2: live</code>. If <code>/oak/*</code> is silent for 4 s and a Luxonis device is on USB, the app starts the driver itself with the filtered config.</li>
<li><b>RealSense Object Inspector</b> (<code>realsense_object_inspector.py</code>) — single file, pyrealsense2 2.59.2, no ROS needed to view. Streams 1920×1080 colour + 1280×720 depth aligned to 1080p; 97.7% valid on the blank wall. Publishes to ROS 2 only when the launcher has sourced it.</li>
<li><b>OAK-D Object Inspector</b> (<code>oak_object_inspector.py</code>) — ROS 2 + depthai_ros_driver; auto-detects OAK-D / OAK-D-LITE and selects the matching stereo chain; 1920×1080 RGB + aligned depth.</li>
<li><b>OAK camera viewer</b> (<code>oak_camera_viewer.py</code>) — simpler three-panel monitor: OAK RGB, OAK depth and the laptop webcam.</li>
</ul>
<div class="two">
  <div class="box"><div class="lab">D415 measurement panel</div><div class="val">2.239 m</div><div class="sub">median · 3-frame smoothed 2.239 m · trimmed mean 2.242 m · MAD 0.022 m · valid 57% · 28,572 object px · colour gray #898380</div></div>
  <div class="box"><div class="lab">Outputs written to disk</div><div class="val">JSON + MP4 + MKV</div><div class="sub"><code>measurements/objects.jsonl</code>, annotated selection crops, <code>recordings/rec_*/rgb.mp4</code> (H.264) + <code>depth.mkv</code> (lossless FFV1 16-bit) + frames.jsonl + track.jsonl</div></div>
</div>
<div class="gal">
  <a class="card" href="images/oak_inspector_ui.jpg"><img src="images/oak_inspector_ui.jpg" alt="OAK-D Object Inspector" loading="lazy"><span>OAK-D Object Inspector · 0.830 m · cue depth</span></a>
  <a class="card" href="images/realsense_inspector_ui.jpg"><img src="images/realsense_inspector_ui.jpg" alt="RealSense D415 Object Inspector" loading="lazy"><span>RealSense D415 Object Inspector · 2.239 m</span></a>
</div>
""" + detail("code/viewer/dual_object_inspector.py", "dual_object_inspector.py — both cameras in one window, selection + tracking on any of the four views") + detail("code/viewer/realsense_object_inspector.py", "realsense_object_inspector.py — RealSense D415 inspector (pyrealsense2, 1080p colour + aligned depth)") + detail("code/viewer/oak_object_inspector.py", "oak_object_inspector.py — OAK-D / OAK-D-LITE inspector (ROS 2 + depthai_ros_driver)") + detail("code/viewer/oak_camera_viewer.py", "oak_camera_viewer.py — simple 3-panel monitor: OAK RGB, depth, laptop webcam") + """
<p class="sub">Full reference: <a href="docs/object-inspector.md">docs/object-inspector.md</a> (controls, measurement pipeline, JSON layout, pitfalls) · <a href="docs/realsense.md">docs/realsense.md</a> · <a href="docs/framework.md">docs/framework.md</a>.</p>
</section>
""")

    # 07 ros2
    A("""
<section id="ros2">
<div class="sec-kick">07 · ROS 2 integration</div>
<h2>ROS 2 in, ROS 2 out</h2>
<p class="sub">The OAK stream enters through <code>depthai_ros_driver</code>: <code>/oak/rgb/image_raw</code> (sensor_msgs/Image, bgr8) and <code>/oak/stereo/image_raw</code> (16UC1 depth in mm), plus camera_info, IMU and TF. Both inspectors subscribe with <b>RELIABLE</b> QoS — the driver publishes depth RELIABLE, and a BEST_EFFORT subscription silently received 0 frames at 12 MP.</p>
<table>
<tr><th>Direction</th><th>Topic</th><th>Type / content</th></tr>
<tr><td>in</td><td><code>/oak/rgb/image_raw</code></td><td>sensor_msgs/Image (bgr8), colour</td></tr>
<tr><td>in</td><td><code>/oak/stereo/image_raw</code></td><td>sensor_msgs/Image (16UC1, millimetres), aligned depth</td></tr>
<tr><td>out</td><td><code>/object_inspector/track</code></td><td>std_msgs/String JSON: distance, centroid_xyz_m, bbox_norm, colour, cue source, lost/held, tracker</td></tr>
<tr><td>out</td><td><code>/object_inspector/track/bbox</code></td><td>std_msgs/Float32MultiArray: [x0, y0, x1, y1] normalised</td></tr>
<tr><td>out</td><td><code>/object_inspector/track/centroid</code></td><td>geometry_msgs/PointStamped: object centroid X, Y, Z in metres, optical frame</td></tr>
<tr><td>out</td><td><code>/object_inspector/track/distance</code></td><td>std_msgs/Float32: robust distance in metres</td></tr>
</table>
<p class="sub">Frames: <code>camera_color_optical_frame</code> (RealSense), <code>oak_rgb_camera_optical_frame</code> (OAK). The publisher runs in its own daemon thread on an rclpy node; when ROS is not sourced it stays off without a crash. Verified: <code>ros2 topic echo /object_inspector/track/centroid</code> showed a PointStamped with the expected frame while an app was tracking.</p>
<pre class="term"><code>ros2 topic list | grep object_inspector
ros2 topic echo /object_inspector/track --once
ros2 topic echo /object_inspector/track/centroid --once
ros2 topic hz /object_inspector/track/distance
ros2 bag record -o ~/bags/tracked /object_inspector/track /object_inspector/track/centroid</code></pre>
""" + detail("code/viewer/ros_track_publisher.py", "ros_track_publisher.py — ROS 2 publisher for tracked results (JSON, bbox, PointStamped centroid, distance)") + """
</section>
""")

    # 08 install
    A("""
<section id="install">
<div class="sec-kick">08 · Installation</div>
<h2>ROS 2 Lyrical + OAK driver on Ubuntu 26.04</h2>
<p class="sub">Tested on Ubuntu 26.04.1 LTS "resolute" (x86_64). ROS 2 Lyrical Luth from the ROS 2 apt repo; 292 <code>ros-lyrical-*</code> packages and 287 in <code>ros2 pkg list</code>. The OAK driver is <code>ros-lyrical-depthai-ros</code> 3.5.0 (driver, bridge, descriptions, examples, filters, msgs) with depthai-core 3.13.0. The RealSense app uses a venv with pyrealsense2, PyQt6, cv2 and numpy.</p>
<pre class="term"><code>bash code/install/install_ros2.sh    # apt source + ros-lyrical-desktop + ros-dev-tools + rosdep
bash code/install/install_oak.sh     # ros-lyrical-depthai-ros + udev rule for USB 03e7:2485
source /opt/ros/lyrical/setup.bash
ros2 doctor                          # -> All 5 checks passed
ros2 launch depthai_ros_driver driver.launch.py camera_model:=OAK-D</code></pre>
<ul class="clean">
<li><b>ROS 2 distro map:</b> 26.04 resolute → Lyrical Luth · 24.04 noble → Jazzy Jalisco · 22.04 jammy → Humble Hawksbill (see <a href="docs/install-and-distro.md">install-and-distro.md</a>).</li>
<li><b>udev rule:</b> <code>SUBSYSTEM=="usb", ATTRS{idVendor}=="03e7", MODE="0666"</code> — the ROS package ships no udev rule; without it the device node is root-owned and user space cannot open the camera. The device appears as <code>03e7:2485 Intel Movidius MyriadX</code> in bootloader state until depthai boots it.</li>
<li><b>Launch file name:</b> driver v3 has <code>driver.launch.py</code> (not <code>camera.launch.py</code>). Wait for <code>Driver ready!</code>; USB speed should read <code>SUPER</code>.</li>
<li><b>RealSense venv:</b> <code>/home/farshid/.venv/bin/python</code> with pyrealsense2 2.59.2, PyQt6, cv2, numpy — installed with pip, no sudo. The launcher sources ROS 2 so rclpy and pyrealsense2 work in the same process.</li>
</ul>
""" + detail("code/install/install_ros2.sh", "install_ros2.sh — ROS 2 Lyrical apt install (source, rosdep, setup.bash)") + detail("code/install/install_oak.sh", "install_oak.sh — depthai-ros driver + udev rule") + """
<p class="sub">Full guide: <a href="docs/USAGE.md">docs/USAGE.md</a> · driver notes: <a href="docs/depthai-oak.md">docs/depthai-oak.md</a> · driver log: <a href="code/logs/driver_run.log">driver_run.log</a>.</p>
</section>
""")

    # 09 verified
    A("""
<section id="verified">
<div class="sec-kick">09 · Verification</div>
<h2>What was actually tested</h2>
<table>
<tr><th>Check</th><th>Result</th></tr>
<tr><td>ROS 2 install</td><td><code>ros2 pkg list</code> 287 · <code>dpkg -l | grep -c '^ii  ros-lyrical'</code> 292 · <code>ros2 doctor</code> All 5 checks passed · talker/listener round trip received Hello World</td></tr>
<tr><td>OAK driver</td><td><code>USB SPEED: SUPER</code>; RGBD pipeline ready; <code>/oak/rgb/image_raw</code> 30 fps bgr8 640×400; depth 16UC1 640×400</td></tr>
<tr><td>Tracker regression suite</td><td><code>tests/test_tracker.py</code> → ALL TESTS PASSED (also passes under /usr/bin/python3, cv2 4.10)</td></tr>
<tr><td>D415 blank-wall selftest</td><td>60–90 live updates per 5 s, box IoU 1.00, distance 1.805–1.807 m, <code>source=hold</code>; ROS 2 topics read back live</td></tr>
<tr><td>OAK-D-LITE selftest</td><td><code>SELFTEST_OK</code>, 69 live updates, 0.424 m, <code>lost=False</code>, RGB/depth 1920×1080 ~22 fps</td></tr>
<tr><td>Dual window, both real cameras</td><td><code>DUAL_SELFTEST_OK</code>: stage 1 <code>{'rs': True, 'oak': True}</code>; D415 57 updates / 0.437 m / sift; OAK 57 updates / 0.913 m / hold</td></tr>
<tr><td>OAK filter sweep</td><td>raw 22.5 fps / 57.3% valid → spatial(1)+temporal+threshold 7.6 fps / 72.8% valid (82.9% ROI)</td></tr>
<tr><td>Full live loop on D415</td><td>box IoU 1.00 over 358 frames on the blank wall, <code>source=hold</code>, no drift</td></tr>
</table>
<p class="sub">Session details: <a href="docs/session-report-2026-12-25-tracking.md">session-report-2026-12-25-tracking.md</a> · measurement reference: <a href="docs/object-inspector.md">object-inspector.md</a>.</p>
</section>
""")

    # 10 gotchas
    A("""
<section id="gotchas">
<div class="sec-kick">10 · Gotchas</div>
<h2>Things that cost time</h2>
<div class="gotchas">
<div class="g"><h3>QoS mismatch is silent</h3><p>The driver publishes <code>/oak/stereo/image_raw</code> RELIABLE; a BEST_EFFORT subscriber got 0 frames at 12 MP. Both inspectors subscribe RELIABLE.</p></div>
<div class="g"><h3>Blank walls are physics</h3><p>The D415 paints IR texture and reads 97.7% valid; the OAK-D is passive stereo and reads 40–60%. Give the OAK textured objects at 0.4–4 m.</p></div>
<div class="g"><h3>More filters ≠ better</h3><p>Speckle filtering cut coverage and fps on this unit; left-right check changed nothing. The chosen chain is spatial(1) + temporal + threshold.</p></div>
<div class="g"><h3>OAK-D-LITE is not a small OAK-D</h3><p>Its OV7251 monos are 640×480, so stereo is 640×400. The framework auto-detects the board and passes the matching <code>camera_model</code>.</p></div>
<div class="g"><h3>Stale FastDDS shared memory</h3><p>After killed processes the driver can fail to start: stop it, <code>rm -f /dev/shm/fastdds_*</code>, restart the driver.</p></div>
<div class="g"><h3>D415 USB re-enumeration</h3><p>After dozens of open/close or killed processes the D415 can stop enumerating. Wait 10–20 s or re-plug it; try another USB 3 port for SUPER speed.</p></div>
</div>
<p class="sub">More troubleshooting in the <a href="docs/depth-diagnostics.md">depth diagnostics</a> and <a href="docs/USAGE.md">USAGE</a> notes.</p>
</section>
""")

    # 11 runbook
    A("""
<section id="runbook">
<div class="sec-kick">11 · Runbook</div>
<h2>Run it</h2>
<pre class="term"><code># both cameras in one window, selection + tracking on any view
bash code/start_dual_inspector.sh

# automated UI test (both cameras, ~40 s) -> DUAL_SELFTEST_OK
bash code/start_dual_inspector.sh --selftest

# camera-specific apps
bash code/start_inspector.sh              # OAK-D / OAK-D-LITE
bash code/start_realsense_inspector.sh    # RealSense D415 (no ROS needed to view)
bash code/start_viewer.sh                 # OAK RGB + OAK depth + laptop webcam

# offline tracker regression test (no camera)
python3 code/tests/test_tracker.py</code></pre>
<ul class="clean">
<li><b>Mouse:</b> drag on any RGB or depth view to select an object; single click = quick box; right-click / <code>C</code> = clear; <code>R</code> = record; <code>Q</code> / <code>Esc</code> = quit.</li>
<li><b>Scripts expect the original device layout:</b> the launchers on the laptop live at <code>/run/media/farshid/50gb/ros2</code>; in this folder use the relative paths above. The launchers source ROS 2 and use the right Python interpreter (venv for pyrealsense2, <code>/usr/bin/python3</code> for rclpy/PyQt6).</li>
<li><b>Synthetic OAK publisher when no camera is plugged in:</b> <code>bash -lc 'source /opt/ros/lyrical/setup.bash &amp;&amp; /usr/bin/python3 code/tests/fake_oak.py 60'</code>.</li>
</ul>
""" + detail("code/start_dual_inspector.sh", "start_dual_inspector.sh") + detail("code/start_inspector.sh", "start_inspector.sh") + detail("code/start_realsense_inspector.sh", "start_realsense_inspector.sh") + detail("code/start_viewer.sh", "start_viewer.sh") + """
</section>
""")

    # 12 files
    A("""
<section id="files">
<div class="sec-kick">12 · Files</div>
<h2>All files in this folder</h2>
<ul class="clean">
<li><b>Apps and shared code</b> — <a href="code/viewer/dual_object_inspector.py">dual_object_inspector.py</a>, <a href="code/viewer/realsense_object_inspector.py">realsense_object_inspector.py</a>, <a href="code/viewer/oak_object_inspector.py">oak_object_inspector.py</a>, <a href="code/viewer/oak_camera_viewer.py">oak_camera_viewer.py</a>, <a href="code/viewer/object_tracker.py">object_tracker.py</a>, <a href="code/viewer/ros_track_publisher.py">ros_track_publisher.py</a>, <a href="code/viewer/oak_driver_params.py">oak_driver_params.py</a></li>
<li><b>Start scripts</b> — <a href="code/start_dual_inspector.sh">start_dual_inspector.sh</a>, <a href="code/start_inspector.sh">start_inspector.sh</a>, <a href="code/start_realsense_inspector.sh">start_realsense_inspector.sh</a>, <a href="code/start_viewer.sh">start_viewer.sh</a></li>
<li><b>Install</b> — <a href="code/install/install_ros2.sh">install_ros2.sh</a>, <a href="code/install/install_oak.sh">install_oak.sh</a>, <a href="code/install/ros2-apt-source_1.3.0.resolute_all.deb">ros2-apt-source deb</a></li>
<li><b>Tests</b> — <a href="code/tests/test_tracker.py">test_tracker.py</a>, <a href="code/tests/fake_oak.py">fake_oak.py</a>, <a href="code/tests/fixtures/wall_d415_1080p.npz">wall_d415_1080p.npz</a> (real D415 blank-wall frames)</li>
<li><b>Logs and sample</b> — <a href="code/logs/driver_run.log">driver_run.log</a>, <a href="docs/sample_session.json">sample_session.json</a></li>
<li><b>Docs</b> — <a href="docs/USAGE.md">USAGE.md</a> (start here), <a href="docs/object-inspector.md">object-inspector.md</a>, <a href="docs/framework.md">framework.md</a>, <a href="docs/realsense.md">realsense.md</a>, <a href="docs/depthai-oak.md">depthai-oak.md</a>, <a href="docs/depth-diagnostics.md">depth-diagnostics.md</a>, <a href="docs/install-and-distro.md">install-and-distro.md</a>, <a href="docs/session-report-2026-12-25-tracking.md">session-report-2026-12-25-tracking.md</a>, <a href="docs/linkedin-post-two-cameras-depth-tracking.md">linkedin-post-two-cameras-depth-tracking.md</a></li>
<li><b>Images</b> — <a href="images/realsense_inspector_ui.jpg">realsense_inspector_ui.jpg</a>, <a href="images/oak_inspector_ui.jpg">oak_inspector_ui.jpg</a>, <a href="images/oak_lite_selftest_ui.jpg">oak_lite_selftest_ui.jpg</a></li>
</ul>
<div class="flow">
  <div class="fbox">RealSense D415<small>pyrealsense2 · USB 3.2</small></div><div class="arr">+</div>
  <div class="fbox">OAK-D-LITE<small>ROS 2 · depthai 3.13</small></div><div class="arr">→</div>
  <div class="fbox">MultiCueTracker<small>4 cues + Kalman</small></div><div class="arr">→</div>
  <div class="fbox">/object_inspector/track*<small>ROS 2 · metres · optical frames</small></div>
</div>
</section>
""")

    A("""
<footer>
  <span>Dr. Farshid Pirahansiah · pirahansiah.com</span>
  <span>ROS 2 Lyrical · RealSense D415 · OAK-D-LITE · 25 Dec 2026</span>
</footer>
</div>
</body>
</html>
""")

    out = "".join(parts)
    (HERE / "index.html").write_text(out, encoding="utf-8")
    print(f"wrote index.html ({len(out):,} chars)")


if __name__ == "__main__":
    main()
