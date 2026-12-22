#!/usr/bin/env python3
"""OAK-D WiFi camera box v3 — SINGLE COLOUR ORANGE, no names, no robot plate.

v3 (22 Dec 2026): magnetic lid + 2 cm cable chamber.
  - Lid held by 4 pairs of small disc magnets (default pockets for 6 x 2 mm magnets: dia 6.2, depth 2.1)
    in four small tabs on the long walls. No screws/posts.
  - Cable chamber: +20 mm at the connector (right) end between the PCB connector edge and the inner
    end wall, with a 30 x 15.5 mm exit bay, so plugs/overmolds and cable bends have room.
  - Corrected board layout: 98 x 35 board, camera row near the lens-side long edge, cameras mirrored
    for the canonical mounted orientation (white J11 left, USB-C/micro-USB/DC barrel on the right end).
Print: A1 mini, 0.4 nozzle, 0.2 mm layers, 3 walls, 20% gyroid, no supports, orange PETG only.
"""
import os
import numpy as np
import trimesh
from shapely.geometry import box as sbox
from trimesh.creation import extrude_polygon

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- board / enclosure parameters (mm) ----------------
BOARD_L, BOARD_W, BOARD_T = 98.0, 35.0, 1.6
WALL = 2.0
CLEAR = 1.0
CABLE_SPACE = 20.0                          # extra chamber at EACH end (2 cm both sides)
BASE_L = BOARD_L + 2 * CLEAR + 2 * WALL      # 104.0
OUT_L = BASE_L + 2 * CABLE_SPACE             # 144.0
OUT_W = BOARD_W + 2 * CLEAR + 2 * WALL       # 41.0
Z_LID = 21.3                                 # tray rim / lid inner mating plane
LID_T = 3.0                                  # lid flange thickness (holds 2 mm magnets)
OUT_D = Z_LID + LID_T                        # 24.3 total
FRONT_T = 2.0
INNER_D = Z_LID - FRONT_T                    # 19.3
Z_BOARD = 10.8
FRONT_GAP = Z_BOARD - FRONT_T                # 8.8
REAR_GAP = Z_LID - (Z_BOARD + BOARD_T)       # 8.9
R_CORNER = 4.0
R_INNER = R_CORNER - WALL                    # 2.0

X0 = WALL + CABLE_SPACE + CLEAR              # 23.0 board left edge (centered between chambers)
Y0 = WALL + CLEAR
LENS_FROM_EDGE = 8.5                         # camera row from lens-side long edge

CAM_X_USB = [13.8, 51.3, 88.8]              # camera centres from USB-C end
CAM_BORE_R_BY_USB = [6.0, 8.5, 6.0]         # OV9282, IMX378, OV9282
CAM_POS = [(X0 + BOARD_L - x, Y0 + LENS_FROM_EDGE) for x in CAM_X_USB]
CAM_R = list(CAM_BORE_R_BY_USB)
cams_sorted = sorted(zip(CAM_POS, CAM_R))

# RIGHT short end: USB-C / micro-USB / DC barrel exit bay in the right 2 cm chamber.
CONN_Y0, CONN_Y1 = 5.0, 35.0                 # 30 mm wide
CONN_Z0, CONN_Z1 = 4.0, 19.5                 # clear of the rim/lid
# LEFT short end: J11 shutter-sync connector/cable bay in the left 2 cm chamber.
LEFT_Y0, LEFT_Y1 = 18.0, 38.0                # J11 sits ~28.5 mm from the lens edge
LEFT_Z0, LEFT_Z1 = 4.0, 19.5

# ---------------- magnets (default for 6 x 2 mm disc magnets) ----------------
MAG_D = 6.0                                  # magnet diameter
MAG_T = 2.0                                  # magnet thickness
MAG_POCKET_D = MAG_D + 0.2                   # 6.2 mm printed pocket
MAG_POCKET_DEPTH = MAG_T + 0.1               # 2.1 mm
BOSS_R = 4.2                                 # tab around the magnet (1.1 mm wall ring)
EAR_R = 4.2
BOSS_Z0 = 16.0                               # above PCB/heatsink components (board back 12.4)
MAG_X = [14.0, OUT_L - 14.0]                # 14, 110 (symmetric)
MAG_Y = [1.0, OUT_W - 1.0]                  # on the long walls (0..2 and 39..41)
MAG_CENTERS = [(x, y) for x in MAG_X for y in MAG_Y]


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

# 4 external magnet tabs on the long walls, fused to the wall from BOSS_Z0 up to the rim
tabs = [cyl(x, y, BOSS_R, BOSS_Z0, Z_LID, 48) for x, y in MAG_CENTERS]
tray = union([tray] + tabs)

# PCB support pads: board footprint only (not spread into the 2 cm cable chamber)
PAD_R = 2.0
pads = []
for py in (24.0, 32.5):
    for px in np.linspace(X0 + 5.0, X0 + BOARD_L - 5.0, 4):
        for (cx, cy), cr in cams_sorted:
            assert ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5 > cr + PAD_R + 0.5
        pads.append(cyl(px, py, PAD_R, FRONT_T - 0.2, Z_BOARD, 32))
tray = union([tray] + pads)

cut = []
# three lens apertures through the flat front wall (no raised bezels)
for (cx, cy), cr in cams_sorted:
    cut.append(cyl(cx, cy, cr, -1.0, FRONT_T + 1.0, 64))
    cut.append(cyl(cx, cy, cr + 1.2, FRONT_T - 0.4, FRONT_T + 0.6, 64))
# connector bay in the RIGHT end wall of the 2 cm cable chamber
cut.append(bx(OUT_L - WALL - 1.0, CONN_Y0, CONN_Z0, OUT_L + 1.0, CONN_Y1, CONN_Z1))
# J11 cable bay in the LEFT end wall of the left 2 cm chamber
cut.append(bx(-1.0, LEFT_Y0, LEFT_Z0, WALL + 1.0, LEFT_Y1, LEFT_Z1))
# side vents over the heatsink end
for vx in (30.0, 39.0, 48.0, 57.0):
    cut.append(bx(vx - 1.0, -1.0, 13.5, vx + 1.0, WALL + 1.0, 18.5))
    cut.append(bx(vx - 1.0, OUT_W - WALL - 1.0, 13.5, vx + 1.0, OUT_W + 1.0, 18.5))
# magnet pockets in the 4 tray tabs, open at the rim top (glue 6 x 2 mm magnets flush)
for x, y in MAG_CENTERS:
    cut.append(cyl(x, y, MAG_POCKET_D / 2, Z_LID - MAG_POCKET_DEPTH, Z_LID + 1.0, 48))
tray = diff(tray, cut)
tray_print = on_bed(tray)
tray_print.export(os.path.join(HERE, "oak_box_tray.stl"))

# ---------------- lid (magnetic, friction lip, no screws) ----------------
# Print orientation: outside face DOWN on the bed (z=0..LID_T); lip rises on inner face.
LIP_T = 1.0
LIP_CLEAR = 0.12
lip_x0, lip_y0 = WALL + LIP_CLEAR, WALL + LIP_CLEAR
lip_x1, lip_y1 = OUT_L - WALL - LIP_CLEAR, OUT_W - WALL - LIP_CLEAR
lip_outer = rrect_prism(lip_x0, lip_y0, lip_x1, lip_y1, LID_T - 0.1, LID_T + 3.1, R_INNER - LIP_CLEAR)
lip_inner = rrect_prism(lip_x0 + LIP_T, lip_y0 + LIP_T, lip_x1 - LIP_T, lip_y1 - LIP_T,
                        LID_T - 0.2, LID_T + 3.2, max(R_INNER - LIP_CLEAR - LIP_T, 0.2))
lip = diff(lip_outer, lip_inner)
# notch the lip around the 4 magnet tabs so it clears the tray bosses
for x, y in MAG_CENTERS:
    lip = diff(lip, [cyl(x, y, BOSS_R + 0.2, 0.0, LID_T + 4.0, 48)])

flange = rrect_prism(0, 0, OUT_L, OUT_W, 0, LID_T, R_CORNER)
ears = [cyl(x, y, EAR_R, 0, LID_T, 48) for x, y in MAG_CENTERS]
lid = union([flange] + ears + [lip])
lid_cut = []
# 4 lid cooling slots over the heatsink
for vx in (34.0, 42.0, 50.0, 58.0):
    lid_cut.append(bx(vx - 1.0, 14.5, -1.0, vx + 1.0, 26.5, LID_T + 0.2))
# magnet pockets in the inner face (print top), blind leaving 0.9 mm outer skin
for x, y in MAG_CENTERS:
    lid_cut.append(cyl(x, y, MAG_POCKET_D / 2, LID_T - MAG_POCKET_DEPTH, LID_T + 1.0, 48))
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
loc, _, _ = tray.ray.intersects_location([[OUT_L * 0.5, Y0 + 28.0, -5.0]], [[0, 0, 1.0]], multiple_hits=True)
assert len([p for p in loc if 0 <= p[2] <= FRONT_T]) > 0
checks["front_wall_solid_between_holes"] = True
for y, z in ((12.8, 8.5), (22.8, 8.5), (28.5, 15.0)):
    loc, _, _ = tray.ray.intersects_location([[OUT_L + 5.0, y, z]], [[-1.0, 0, 0]], multiple_hits=True)
    wall_hits = [p for p in loc if OUT_L - WALL <= p[0] <= OUT_L]
    assert not wall_hits, ("connector bay blocked", y, z, wall_hits)
checks["connector_bay_open"] = True
# left J11 bay open at its window; solid elsewhere on left end
loc, _, _ = tray.ray.intersects_location([[-5.0, 28.5, 10.0]], [[1.0, 0, 0]], multiple_hits=True)
left_hits = [p for p in loc if -0.001 <= p[0] <= WALL]
assert not left_hits, ("left J11 bay blocked", left_hits)
loc, _, _ = tray.ray.intersects_location([[-5.0, 8.0, 10.0]], [[1.0, 0, 0]], multiple_hits=True)
assert any(-0.001 <= p[0] <= WALL for p in loc)
checks["left_J11_bay_open"] = True
# magnet pockets: open at tray rim top and lid inner face, not through the outside
for x, y in MAG_CENTERS:
    loc, _, _ = tray.ray.intersects_location([[x, y, Z_LID + 5]], [[0, 0, -1.0]], multiple_hits=True)
    zs = sorted([p[2] for p in loc])
    assert zs and min(zs[-1], max(zs)) > Z_LID - MAG_POCKET_DEPTH - 0.3, ("tray magnet pocket", x, y, zs[:4])
    loc, _, _ = lid.ray.intersects_location([[x, y, LID_T + 5]], [[0, 0, -1.0]], multiple_hits=True)
    zs = sorted([p[2] for p in loc])
    assert zs and max(zs) > 0.5, ("lid magnet pocket through", x, y, zs[:4])
checks["magnet_pockets_4x2"] = True

print("board envelope:", BOARD_L, "x", BOARD_W, "x", BOARD_T)
print("outer box:", OUT_L, "x", OUT_W, "x", OUT_D, "mm; tray height", Z_LID, "lid", LID_T,
      "(incl. 4 magnet ears; bbox width", round(tpow.bounds[1][1] - tpow.bounds[0][1], 1), ")")
print("cable chambers BOTH ends:", CABLE_SPACE, "mm each; board x=", X0, "..", X0 + BOARD_L,
      "; right bay y", CONN_Y0, "..", CONN_Y1, "z", CONN_Z0, "..", CONN_Z1,
      "; left J11 bay y", LEFT_Y0, "..", LEFT_Y1, "z", LEFT_Z0, "..", LEFT_Z1)
print("magnets:", len(MAG_CENTERS), "pairs, pocket dia", MAG_POCKET_D, "depth", MAG_POCKET_DEPTH,
      "for", MAG_D, "x", MAG_T, "mm discs; centers", MAG_CENTERS)
print("camera holes sorted (x,y,r):", [(round(x, 1), round(y, 1), r) for (x, y), r in cams_sorted])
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
       "Tray v4 — 144 mm long: 2 cm cable chambers BOTH ends, magnet tabs, flat camera face")
render([(tpow, ORG)], os.path.join(HERE, "preview_tray_inside.png"), 35, 120,
       "Tray v4 — open back: pads, 4 magnet tabs, right 30 mm connector bay + left J11 bay, vents")
render([(lpow, ORG)], os.path.join(HERE, "preview_lid.png"), 35, -120,
       "Lid v4 — print side: 4 magnet tabs/pockets, notched lip, vent slots")
render([(tpow, ORG), (lpow, ORG)], os.path.join(HERE, "preview_plate_layout.png"), 40, -70,
       "v4 orange parts (print files)")
print("previews written")
