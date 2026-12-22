#!/usr/bin/env python3
"""OAK-D WiFi camera box v2 — SINGLE-COLOUR ORANGE, no names, no robot plate.

Board: Luxonis DM1098OAKD_WIFI / DM1098OAKW R0M0E0, PCB 98 x 35 x 1.6 mm.
Canonical mounting (heatsink up, open box):
  - white J11 shutter connector on the LEFT short end
  - USB-C, micro-USB and 5V DC barrel jack ALL on the RIGHT short end
  - camera row (on the underside, facing the floor apertures) 8.5 mm from one long edge
    (26.5 mm from the other); camera centres 13.8 / 51.3 / 88.8 mm from the USB-C end.
Print: A1 mini, 0.4 nozzle, 0.2 mm layers, 3 walls, 20% gyroid, no supports, orange PETG.
Outputs: oak_box_tray.stl, oak_box_lid.stl, previews, single-filament orange 3MF.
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
OUT_L = BOARD_L + 2 * CLEAR + 2 * WALL      # 104.0
OUT_W = BOARD_W + 2 * CLEAR + 2 * WALL      # 41.0
OUT_D = 23.3
FRONT_T = 2.0
LID_T = 2.0
INNER_D = OUT_D - FRONT_T - LID_T           # 19.3
Z_LID = OUT_D - LID_T                       # 21.3 (tray rim / lid inner face)
Z_BOARD = 10.8                              # board camera-side face from outer front
FRONT_GAP = Z_BOARD - FRONT_T               # 8.8
REAR_GAP = Z_LID - (Z_BOARD + BOARD_T)      # 8.9
R_CORNER = 4.0
R_INNER = R_CORNER - WALL                   # 2.0

X0 = WALL + CLEAR                           # 3.0 broad PCB edge
Y0 = WALL + CLEAR
LENS_FROM_EDGE = 8.5                         # camera row from lens-side long edge

# Camera centres along length measured from the USB-C end: 13.8 / 51.3 / 88.8.
# In the canonical open-box view USB-C is on the RIGHT, so world X = X0 + (98 - x_usb).
CAM_X_USB = [13.8, 51.3, 88.8]
CAM_BORE_R_BY_USB = [6.0, 8.5, 6.0]         # OV9282, IMX378 big centre, OV9282
CAM_POS = [(X0 + BOARD_L - x, Y0 + LENS_FROM_EDGE) for x in CAM_X_USB]
CAM_R = list(CAM_BORE_R_BY_USB)
# sorted left -> right in world for pads/checks
cams_sorted = sorted(zip(CAM_POS, CAM_R))

# All three cable connectors are on the RIGHT short end; wide connector bay.
CONN_Y0, CONN_Y1 = 6.0, 35.0                # spans USB-C (9.8), micro (19.8), barrel (25.5) + overmolds
CONN_Z0, CONN_Z1 = 4.0, 19.0                # covers front-mounted micro-USB and rear USB-C/barrel heights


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

# PCB support pads: two rows on the free half opposite the lens row, clear of all camera bores
PAD_R = 2.0
pads = []
for py in (24.0, 32.5):
    for px in np.linspace(8.0, OUT_L - 8.0, 4):
        # distance check to every camera centre (bore + pad + margin)
        for (cx, cy), cr in cams_sorted:
            assert ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5 > cr + PAD_R + 0.5
        pads.append(cyl(px, py, PAD_R, FRONT_T - 0.2, Z_BOARD, 32))
tray = union([tray] + pads)

cut = []
# three lens apertures through the flat front wall (no raised bezels)
for (cx, cy), cr in cams_sorted:
    cut.append(cyl(cx, cy, cr, -1.0, FRONT_T + 1.0, 64))
    cut.append(cyl(cx, cy, cr + 1.2, FRONT_T - 0.4, FRONT_T + 0.6, 64))  # small inner chamfer
# connector bay: ALL three cable plugs exit the RIGHT short end
cut.append(bx(OUT_L - WALL - 1.0, CONN_Y0, CONN_Z0, OUT_L + 1.0, CONN_Y1, CONN_Z1))
# side vents over the heatsink end: heatsink world x ~24..62 mm
for vx in (30.0, 39.0, 48.0, 57.0):
    cut.append(bx(vx - 1.0, -1.0, 13.5, vx + 1.0, WALL + 1.0, 18.5))
    cut.append(bx(vx - 1.0, OUT_W - WALL - 1.0, 13.5, vx + 1.0, OUT_W + 1.0, 18.5))
tray = diff(tray, cut)
tray_print = on_bed(tray)
tray_print.export(os.path.join(HERE, "oak_box_tray.stl"))

# ---------------- lid (friction lip, no screws, no names) ----------------
# Build directly in print orientation: outside face DOWN on the bed (z=0..LID_T),
# locating lip rises on the inner face z=LID_T..LID_T+3.0.
flange = rrect_prism(0, 0, OUT_L, OUT_W, 0, LID_T, R_CORNER)
LIP_T = 1.0
LIP_CLEAR = 0.12
lip_x0, lip_y0 = WALL + LIP_CLEAR, WALL + LIP_CLEAR
lip_x1, lip_y1 = OUT_L - WALL - LIP_CLEAR, OUT_W - WALL - LIP_CLEAR
lip_outer = rrect_prism(lip_x0, lip_y0, lip_x1, lip_y1, LID_T - 0.1, LID_T + 3.1, R_INNER - LIP_CLEAR)
lip_inner = rrect_prism(lip_x0 + LIP_T, lip_y0 + LIP_T, lip_x1 - LIP_T, lip_y1 - LIP_T,
                        LID_T - 0.2, LID_T + 3.2, max(R_INNER - LIP_CLEAR - LIP_T, 0.2))
lip = diff(lip_outer, lip_inner)
lid = union([flange, lip])
lid_cut = []
# 4 cooling slots in the lid over the heatsink (same x span as side vents)
for vx in (34.0, 42.0, 50.0, 58.0):
    lid_cut.append(bx(vx - 1.0, 14.5, -1.0, vx + 1.0, 26.5, LIP_T + 0.2))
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
# apertures open through front wall at bore centres; wall solid away from apertures
for i, ((cx, cy), cr) in enumerate(cams_sorted):
    loc, _, _ = tray.ray.intersects_location([[cx, cy, -5.0]], [[0, 0, 1.0]], multiple_hits=True)
    # ray through aperture must reach cavity (no front-wall hits below FRONT_T+0.5)
    front_hits = [p for p in loc if p[2] < FRONT_T + 0.001]
    assert not front_hits, ("lens blocked", i, front_hits)
    checks[f"aperture{i+1}_open"] = True
loc, _, _ = tray.ray.intersects_location([[OUT_L * 0.5, Y0 + 28.0, -5.0]], [[0, 0, 1.0]], multiple_hits=True)
assert len([p for p in loc if 0 <= p[2] <= FRONT_T]) > 0
checks["front_wall_solid_between_holes"] = True
# connector bay open on right end through wall at multiple y/z; solid control on left end
for y, z in ((12.8, 8.5), (22.8, 8.5), (28.5, 15.0)):
    loc, _, _ = tray.ray.intersects_location([[OUT_L + 5.0, y, z]], [[-1.0, 0, 0]], multiple_hits=True)
    wall_hits = [p for p in loc if OUT_L - WALL <= p[0] <= OUT_L]
    assert not wall_hits, ("connector bay blocked", y, z, wall_hits)
checks["connector_bay_open"] = True
loc, _, _ = tray.ray.intersects_location([[-5.0, 20.5, 10.0]], [[1.0, 0, 0]], multiple_hits=True)
assert any(p[0] < WALL for p in loc)
checks["left_end_solid"] = True

print("board envelope:", BOARD_L, "x", BOARD_W, "x", BOARD_T)
print("outer box:", OUT_L, "x", OUT_W, "x", OUT_D, " mm; wall", WALL, "front/lid", FRONT_T, "/", LID_T)
print("clearances: front", round(FRONT_GAP, 2), "rear", round(REAR_GAP, 2), "side", CLEAR)
print("camera centres (x,y,radius):", [(round(x, 1), round(y, 1), r) for x, y in CAM_POS for r in [CAM_R[CAM_X_USB.index(13.8)] if False else 0]])
print("camera holes sorted:", [(round(x, 1), round(y, 1), r) for (x, y), r in cams_sorted])
print("connector bay: x", OUT_L - WALL, "..", OUT_L, " y", CONN_Y0, "..", CONN_Y1, " z", CONN_Z0, "..", CONN_Z1)
for name, m in (("oak_box_tray.stl", tpow), ("oak_box_lid.stl", lpow)):
    ext = m.bounds[1] - m.bounds[0]
    print(f"{name:18s} watertight={m.is_watertight} bbox={ext.round(1).tolist()} zmin={m.bounds[0][2]:.2f} vol={m.volume/1000:.1f} cm3")
print("checks", checks)

# ---------------- simple previews ----------------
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
       "Tray v2 — flat camera face (3 apertures), 104×41×21.3 mm")
render([(tpow, ORG)], os.path.join(HERE, "preview_tray_inside.png"), 35, 120,
       "Tray v2 — open back: PCB pads, connector bay on right end, side vents")
render([(lpow, ORG)], os.path.join(HERE, "preview_lid.png"), 35, -120,
       "Lid v2 — print side: flat outside face, friction lip up, 4 vent slots")
render([(tpow, ORG), (lpow.copy().apply_translation([0, 0, Z_LID + 3.0]) if False else lpow, (1.0, 0.45, 0.05))],
       os.path.join(HERE, "preview_plate_layout.png"), 40, -70, "Both orange parts (print files)")
print("previews written")
