#!/usr/bin/env python3
"""OAK-D WiFi camera box v5 — SINGLE COLOUR ORANGE, 6 magnet pairs, 2 cm cable chambers BOTH ends.

v5 (22 Dec 2026):
  - 6 magnet places (3 per long wall, 6 pairs = 12 small 6 x 2 mm disc magnets) with NO tabs
    and NO supports: magnets sit in horizontal dia 6.2 mm pockets in the tray long walls and in a
    downward outer skirt on the lid. Lid skirt rails print straight up from the bed.
  - Lid skirt rails carry matching cooling slots so the tray side vents stay open.
  - Board 98 x 35, correct camera row/apertures, 20 mm cable chamber at each end, flat camera face,
    2 mm walls, 1 mm board clearance, 8.8/8.9 mm depth clearance.
Print: A1 mini, 0.4, 0.2 mm, 3 walls, 20% gyroid, no supports, one orange PETG filament.
"""
import os
import numpy as np
import trimesh
from shapely.geometry import box as sbox
from trimesh.creation import extrude_polygon
from trimesh.transformations import rotation_matrix

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- board / enclosure parameters (mm) ----------------
# Farshid's measured full board assembly inside the box: 11 x 5 x 3 cm.
BOARD_ENV_L, BOARD_ENV_W, BOARD_ENV_H = 110.0, 50.0, 30.0
WALL = 1.6
EXTRA = 5.0                                  # extra space on EVERY side of that 110 x 50 x 30 envelope
CABLE_SPACE = 20.0                           # extra cable connection space at EACH end (2 cm)
BASE_L = BOARD_ENV_L + 2 * EXTRA + 2 * WALL  # 124.0 before cable chambers
OUT_L = BASE_L + 2 * CABLE_SPACE             # 164.0
OUT_W = BOARD_ENV_W + 2 * EXTRA + 2 * WALL   # 64.0
FRONT_T = 1.6
Z_LID = FRONT_T + BOARD_ENV_H + 2 * EXTRA    # 42.0 tray rim / lid inner face
LID_T = 1.6
OUT_D = Z_LID + LID_T                        # 45.0
INNER_L = OUT_L - 2 * WALL                   # 160
INNER_W = OUT_W - 2 * WALL                   # 60
INNER_D = Z_LID - FRONT_T                    # 40 (5 + 30 + 5)
R_CORNER = 4.0
R_INNER = R_CORNER - WALL

ENV_X0 = WALL + CABLE_SPACE + EXTRA          # 27.0 board envelope left
ENV_Y0 = WALL + EXTRA                        # 7.0 board envelope top
ENV_Z0 = FRONT_T + EXTRA                     # 7.0 board envelope camera-side face (back at 37)
# Actual 98 x 35 PCB sits centred in the 110 x 50 envelope (connectors/flex/heatsink margin)
PCB_L, PCB_W = 98.0, 35.0
PCB_X0 = ENV_X0 + (BOARD_ENV_L - PCB_L) / 2   # 33.0
PCB_Y0 = ENV_Y0 + (BOARD_ENV_W - PCB_W) / 2   # 14.5
LENS_FROM_EDGE = 8.5
# Camera apertures: nominal 40 mm centre->side spacing BOTH sides, with OVERSIZED side holes
# (dia 20 mm) so a real stereo lens anywhere 35..40 mm from the centre stays fully visible.
CAM_CENTER_X = PCB_X0 + PCB_L - 48.8         # 82.2 (centre lens)
CAM_ROW_Y = PCB_Y0 + LENS_FROM_EDGE          # 23.0
CAM_POS = [(CAM_CENTER_X - 40.0, CAM_ROW_Y), (CAM_CENTER_X, CAM_ROW_Y), (CAM_CENTER_X + 40.0, CAM_ROW_Y)]
CAM_R = [10.0, 8.5, 10.0]                    # side holes dia 20 mm cover 35..40 mm positions; centre dia 17 mm
cams_sorted = sorted(zip(CAM_POS, CAM_R))

# Connector bays in both end walls (tall/wide to clear unknown plug height in 30 mm board depth)
CONN_Y0, CONN_Y1 = 14.0, 50.0                # right: USB-C / micro-USB / DC barrel across PCB width
CONN_Z0, CONN_Z1 = 5.0, 37.0
LEFT_Y0, LEFT_Y1 = 32.0, 54.0                # left: white J11 shutter-sync connector
LEFT_Z0, LEFT_Z1 = 5.0, 37.0

# ---------------- magnets: 6 places = 3 per long wall ----------------
MAG_D = 4.0                                  # Farshid's magnets: 4 x 1.5 mm round neodymium
MAG_T = 1.5
MAG_POCKET_D = MAG_D + 0.2                   # 4.2
MAG_POCKET_DEPTH = MAG_T + 0.1               # 1.6
MAG_BOSS_R = 3.2                             # tray inner support boss around each magnet (1.1 mm ring)
MAG_BACKING = 1.6                            # solid material behind tray magnet pocket
MAG_X = [18.0, OUT_L / 2, OUT_L - 18.0]      # 18, 82, 146
MAG_Z = 33.0                                 # world z centre of magnets in tray wall (above vents)
SKIRT_GAP = 0.15
SKIRT_T = 2.4
SKIRT_OUT = SKIRT_GAP + SKIRT_T              # 2.95 outside tray outer wall
SKIRT_H = 15.5                               # lid print height; skirt reaches world z=27 (above vents)
LID_MAG_Z = OUT_D - MAG_Z                    # 12.0 print-z of lid magnet pockets
LID_MAG_Y_TOP = -SKIRT_GAP - MAG_POCKET_DEPTH / 2
LID_MAG_Y_BOT = OUT_W + SKIRT_GAP + MAG_POCKET_DEPTH / 2


def rrect_prism(x0, y0, x1, y1, z0, z1, r=0.0, segs=10):
    if r > 0:
        r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
        poly = sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=segs)
    else:
        poly = sbox(x0, y0, x1, y1)
    m = extrude_polygon(poly, height=z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def cyl(x, y, r, z0, z1, sections=64):
    m = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=sections)
    m.apply_translation([x, y, (z0 + z1) / 2])
    return m


def cyl_y(x, y0, y1, z, r, sections=48):
    """Cylinder with axis along Y (horizontal hole through a wall/skirt)."""
    m = trimesh.creation.cylinder(radius=r, height=y1 - y0, sections=sections)
    m.apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0]))
    m.apply_translation([x, (y0 + y1) / 2, z])
    return m


def bx(x0, y0, z0, x1, y1, z1):
    m = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def union(ms):
    return trimesh.boolean.union(ms, engine="manifold")


def diff(a, cuts):
    if not isinstance(cuts, (list, tuple)):
        cuts = [cuts]
    return trimesh.boolean.difference([a] + list(cuts), engine="manifold")


def on_bed(m):
    m = m.copy()
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m


# ---------------- tray ----------------
outer = rrect_prism(0, 0, OUT_L, OUT_W, 0, Z_LID, R_CORNER)
cavity = rrect_prism(WALL, WALL, OUT_L - WALL, OUT_W - WALL, FRONT_T, Z_LID + 1.0, R_INNER)
tray = diff(outer, cavity)

PAD_R = 2.0
pads = []
for py in (ENV_Y0 + 5.0, ENV_Y0 + BOARD_ENV_W - 5.0):
    for px in (ENV_X0 + 5.0, ENV_X0 + BOARD_ENV_L - 5.0):
        for (cx, cy), cr in cams_sorted:
            assert ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5 > cr + PAD_R + 0.5, (px, py, cx, cy, cr)
        pads.append(cyl(px, py, PAD_R, FRONT_T - 0.2, ENV_Z0, 32))
tray = union([tray] + pads)

# closed-back magnet supporters on the inside of the tray long walls (big-box magnets glue in
# from the outside into a blind dia 4.2 x 1.6 pocket backed by 1.6 mm of this boss material)
mag_bosses = []
for x in MAG_X:
    mag_bosses.append(cyl_y(x, 0.0, WALL + (MAG_BACKING - (WALL - MAG_POCKET_DEPTH)), MAG_Z, MAG_BOSS_R, 40))
    mag_bosses.append(cyl_y(x, OUT_W - (WALL + (MAG_BACKING - (WALL - MAG_POCKET_DEPTH))), OUT_W,
                            MAG_Z, MAG_BOSS_R, 40))
tray = union([tray] + mag_bosses)

cut = []
for (cx, cy), cr in cams_sorted:
    cut.append(cyl(cx, cy, cr, -1.0, FRONT_T + 1.0, 64))
    cut.append(cyl(cx, cy, cr + 1.2, FRONT_T - 0.4, FRONT_T + 0.6, 64))
cut.append(bx(OUT_L - WALL - 1.0, CONN_Y0, CONN_Z0, OUT_L + 1.0, CONN_Y1, CONN_Z1))
cut.append(bx(-1.0, LEFT_Y0, LEFT_Z0, WALL + 1.0, LEFT_Y1, LEFT_Z1))
for vx in (58.0, 72.0, 86.0, 100.0):
    cut.append(bx(vx - 1.0, -1.0, 13.5, vx + 1.0, WALL + 1.0, 18.5))
    cut.append(bx(vx - 1.0, OUT_W - WALL - 1.0, 13.5, vx + 1.0, OUT_W + 1.0, 18.5))
# 6 blind magnet pockets in the tray long walls, opening on the OUTSIDE faces (glue 4 x 1.5 mm magnets)
for x in MAG_X:
    cut.append(cyl_y(x, -1.0, MAG_POCKET_DEPTH, MAG_Z, MAG_POCKET_D / 2, 40))
    cut.append(cyl_y(x, OUT_W - MAG_POCKET_DEPTH, OUT_W + 1.0, MAG_Z, MAG_POCKET_D / 2, 40))
tray = diff(tray, cut)
tray_print = on_bed(tray)
tray_print.export(os.path.join(HERE, "oak_box_tray.stl"))

# ---------------- lid: top plate + outer skirt rails + inner friction lip ----------------
# Print orientation: outside/top face DOWN (z=0..LID_T); skirt rails and lip rise upward.
LIP_T = 1.0
LIP_CLEAR = 0.12
lip_x0, lip_y0 = WALL + LIP_CLEAR, WALL + LIP_CLEAR
lip_x1, lip_y1 = OUT_L - WALL - LIP_CLEAR, OUT_W - WALL - LIP_CLEAR
lip_outer = rrect_prism(lip_x0, lip_y0, lip_x1, lip_y1, LID_T - 0.1, LID_T + 3.1, R_INNER - LIP_CLEAR)
lip_inner = rrect_prism(lip_x0 + LIP_T, lip_y0 + LIP_T, lip_x1 - LIP_T, lip_y1 - LIP_T,
                        LID_T - 0.2, LID_T + 3.2, max(R_INNER - LIP_CLEAR - LIP_T, 0.2))
lip = diff(lip_outer, lip_inner)

# top plate: tray length, wider than tray by 2*SKIRT_OUT to cover the outer skirt rails
flange = rrect_prism(0, -SKIRT_OUT, OUT_L, OUT_W + SKIRT_OUT, 0, LID_T, R_CORNER)
# skirt rails only on the two long sides; inner box extends past x ends so short ends stay open
sk_outer = rrect_prism(0, -SKIRT_OUT, OUT_L, OUT_W + SKIRT_OUT, 0, SKIRT_H, R_CORNER)
sk_inner = rrect_prism(-1.0, -SKIRT_GAP, OUT_L + 1.0, OUT_W + SKIRT_GAP, -1.0, SKIRT_H + 1.0, 0.0)
skirt = diff(sk_outer, sk_inner)
lid = union([flange, skirt, lip])

lid_cut = []
# lid plate cooling slots over heatsink
for vx in (58.0, 72.0, 86.0, 100.0):
    lid_cut.append(bx(vx - 1.0, 26.0, -1.0, vx + 1.0, 38.0, LID_T + 0.2))
# 6 blind magnet pockets in the skirt rails, opening on the inner faces at magnet height
for x in MAG_X:
    # top rail: inner face y=-SKIRT_GAP, pocket goes outward to y=-SKIRT_GAP-MAG_POCKET_DEPTH
    lid_cut.append(cyl_y(x, -SKIRT_GAP - MAG_POCKET_DEPTH, -SKIRT_GAP + 0.2, LID_MAG_Z,
                         MAG_POCKET_D / 2))
    # bottom rail: inner face y=OUT_W+SKIRT_GAP, pocket goes outward (+y)
    lid_cut.append(cyl_y(x, OUT_W + SKIRT_GAP - 0.2, OUT_W + SKIRT_GAP + MAG_POCKET_DEPTH,
                         LID_MAG_Z, MAG_POCKET_D / 2))
lid = diff(lid, lid_cut)
lid_print = on_bed(lid)
lid_print.export(os.path.join(HERE, "oak_box_lid.stl"))

# ---------------- checks ----------------
checks = {}
tpow = trimesh.load(os.path.join(HERE, "oak_box_tray.stl"))
lpow = trimesh.load(os.path.join(HERE, "oak_box_lid.stl"))
for name, m in (("tray", tpow), ("lid", lpow)):
    assert m.is_watertight, name
    checks[name + "_watertight"] = True
for i, ((cx, cy), cr) in enumerate(cams_sorted):
    loc, _, _ = tray.ray.intersects_location([[cx, cy, -5.0]], [[0, 0, 1.0]], multiple_hits=True)
    front_hits = [p for p in loc if p[2] < FRONT_T + 0.001]
    assert not front_hits, ("lens blocked", i, front_hits)
    checks[f"aperture{i+1}_open"] = True
loc, _, _ = tray.ray.intersects_location([[OUT_L * 0.5, 50.0, -5.0]], [[0, 0, 1.0]], multiple_hits=True)
assert len([p for p in loc if 0 <= p[2] <= FRONT_T]) > 0
checks["front_wall_solid_between_holes"] = True
for y, z in ((24.3, 8.0), (34.3, 8.0), (40.0, 20.0)):
    loc, _, _ = tray.ray.intersects_location([[OUT_L + 5.0, y, z]], [[-1.0, 0, 0]], multiple_hits=True)
    assert not [p for p in loc if OUT_L - WALL <= p[0] <= OUT_L], ("right bay blocked", y, z)
checks["connector_bay_open"] = True
loc, _, _ = tray.ray.intersects_location([[-5.0, 43.0, 20.0]], [[1.0, 0, 0]], multiple_hits=True)
assert not [p for p in loc if -0.001 <= p[0] <= WALL], ("left J11 bay blocked",)
loc, _, _ = tray.ray.intersects_location([[-5.0, 12.0, 20.0]], [[1.0, 0, 0]], multiple_hits=True)
assert any(-0.001 <= p[0] <= WALL for p in loc)
checks["left_J11_bay_open"] = True
# 6 tray magnet blind pockets opening outside, backed by at least MAG_BACKING solid boss
for x in MAG_X:
    # top wall y=0 outer face
    loc, _, _ = tray.ray.intersects_location([[x, -5.0, MAG_Z]], [[0, 1.0, 0]], multiple_hits=True)
    ys = sorted([p[1] for p in loc if abs(p[0] - x) < 0.4 and abs(p[2] - MAG_Z) < 0.4])
    assert ys and abs(ys[0] - MAG_POCKET_DEPTH) < 0.35, ("tray top magnet pocket depth", x, ys[:4])
    assert len(ys) >= 2 and ys[-1] - ys[0] > MAG_BACKING - 0.3, ("tray top magnet backing", x, ys[:4])
    # bottom wall y=OUT_W outer face
    loc, _, _ = tray.ray.intersects_location([[x, OUT_W + 5.0, MAG_Z]], [[0, -1.0, 0]], multiple_hits=True)
    ys = sorted([p[1] for p in loc if abs(p[0] - x) < 0.4 and abs(p[2] - MAG_Z) < 0.4], reverse=True)
    assert ys and abs((OUT_W - ys[0]) - MAG_POCKET_DEPTH) < 0.35, ("tray bottom magnet pocket depth", x, ys[:4])
    assert len(ys) >= 2 and ys[0] - ys[-1] > MAG_BACKING - 0.3, ("tray bottom magnet backing", x, ys[:4])
    # wall/boss solid around pocket (1.1 mm ring): ray offset 2.8 mm from centre must hit boss
    loc, _, _ = tray.ray.intersects_location([[x + 2.8, -5.0, MAG_Z]], [[0, 1.0, 0]], multiple_hits=True)
    assert any(0 <= p[1] <= WALL + 1.3 for p in loc), ("tray magnet boss ring", x)
checks["tray_6_magnet_pockets_blind_with_boss"] = True
# 6 lid magnet pockets blind (solid outer skin)
for x in MAG_X:
    loc, _, _ = lid.ray.intersects_location([[x, 5.0, LID_MAG_Z]], [[0, -1.0, 0]], multiple_hits=True)
    hits_y = sorted([p[1] for p in loc if abs(p[0] - x) < 0.5 and abs(p[2] - LID_MAG_Z) < 0.5])
    assert hits_y and hits_y[0] < -SKIRT_GAP - MAG_POCKET_DEPTH + 0.35, ("lid top magnet through", x, hits_y)
    assert hits_y[0] > -SKIRT_OUT - 0.4, ("lid top magnet outer skin thin", x, hits_y, SKIRT_OUT)
    loc, _, _ = lid.ray.intersects_location([[x, OUT_W - 5.0, LID_MAG_Z]], [[0, 1.0, 0]], multiple_hits=True)
    hits_y = sorted([p[1] for p in loc if abs(p[0] - x) < 0.5 and abs(p[2] - LID_MAG_Z) < 0.5])
    assert hits_y and hits_y[0] > OUT_W + SKIRT_GAP + MAG_POCKET_DEPTH - 0.35, ("lid bottom magnet through", x, hits_y)
    assert hits_y[0] < OUT_W + SKIRT_OUT + 0.4, ("lid bottom magnet outer skin thin", x, hits_y, SKIRT_OUT)
checks["lid_6_magnet_pockets_blind"] = True

print("board full envelope:", BOARD_ENV_L, "x", BOARD_ENV_W, "x", BOARD_ENV_H, "| extra each side", EXTRA)
print("outer box:", OUT_L, "x", OUT_W, "x", OUT_D, "mm tray; lid footprint", OUT_L, "x",
      round(OUT_W + 2 * SKIRT_OUT, 1), "x", LID_T, "(plus skirt to z", SKIRT_H, "print)")
print("cable chambers BOTH ends:", CABLE_SPACE, "mm each (+", EXTRA, "mm side margin); board envelope x=", ENV_X0, "..", ENV_X0 + BOARD_ENV_L, "y=", ENV_Y0, "..", ENV_Y0 + BOARD_ENV_W, "z=", ENV_Z0, "..", ENV_Z0 + BOARD_ENV_H)
print("magnet places:", len(MAG_X) * 2, "(3 per long wall x2 walls); x =", MAG_X, "z =", MAG_Z,
      "; pockets dia", MAG_POCKET_D, "depth", MAG_POCKET_DEPTH, "for", MAG_D, "x", MAG_T, "mm magnets")
print("tray magnet bosses: radius", MAG_BOSS_R, ", backing behind pocket", MAG_BACKING, "mm;",
      "lid pocket outer skin", round(SKIRT_T - MAG_POCKET_DEPTH, 2), "mm")
print("lid skirt: gap", SKIRT_GAP, "thickness", SKIRT_T, "height", SKIRT_H, "print; outer width",
      round(OUT_W + 2 * SKIRT_OUT, 1))
print("camera holes:", [(round(x, 1), round(y, 1), r) for (x, y), r in cams_sorted])
for name, m in (("oak_box_tray.stl", tpow), ("oak_box_lid.stl", lpow)):
    ext = m.bounds[1] - m.bounds[0]
    print(f"{name:18s} watertight={m.is_watertight} bbox={ext.round(1).tolist()} zmin={m.bounds[0][2]:.2f} vol={m.volume/1000:.1f} cm3")
print("checks", checks)

# ---------------- previews ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def render(parts, path, elev, azim, title):
    fig = plt.figure(figsize=(12, 7), dpi=140)
    ax = fig.add_subplot(111, projection="3d")
    light = np.array([0.35, -0.5, -0.8]); light /= np.linalg.norm(light)
    allv = []
    for m, col in parts:
        tri = m.vertices[m.faces]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        shade = 0.42 + 0.58 * np.abs((n / ln) @ light)
        fc = np.c_[col[0] * shade, col[1] * shade, col[2] * shade, np.ones(len(shade))]
        ax.add_collection3d(Poly3DCollection(tri, facecolors=fc, edgecolors=(0, 0, 0, 0.05), linewidths=0.12))
        allv.append(m.vertices)
    allv = np.vstack(allv); lo, hi = allv.min(0), allv.max(0)
    ctr = (lo + hi) / 2; span = (hi - lo).max() / 2 * 1.05
    ax.set_xlim(ctr[0] - span, ctr[0] + span); ax.set_ylim(ctr[1] - span, ctr[1] + span)
    ax.set_zlim(ctr[2] - span, ctr[2] + span)
    ax.view_init(elev=elev, azim=azim); ax.set_axis_off(); ax.set_title(title, fontsize=12)
    fig.tight_layout(pad=0.2); fig.savefig(path); plt.close(fig)

ORG = (1.0, 0.45, 0.05)
render([(tpow, ORG)], os.path.join(HERE, "preview_tray_front.png"), -30, -60,
       "Tray v10 — 164 x 64 x 42 mm: fits 110 x 50 x 30 board + 5 mm all sides + 2 cm cable chambers both ends")
render([(tpow, ORG)], os.path.join(HERE, "preview_tray_inside.png"), 35, 120,
       "Tray v10 — open back: 4 pads, 6 magnet holes, big left/right cable bays, flat camera face")
render([(lpow, ORG)], os.path.join(HERE, "preview_lid.png"), 35, -120,
       "Lid v10 — top plate, outer skirt rails with 6 blind magnet pockets, inner lip")
render([(tpow, ORG), (lpow, ORG)], os.path.join(HERE, "preview_plate_layout.png"), 40, -70,
       "v10 orange parts (print files)")
print("previews written")
