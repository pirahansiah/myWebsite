#!/usr/bin/env python3
"""Parametric printable enclosure + robot mount for OAK-D WiFi (DM1098OAKD_WIFI / OAK-D-IoT-75, 98 x 35 mm).

Print-ready STL files (mm, already sitting on z=0, print as oriented):
  oak_box_tray.stl        front shell: lens apertures/bezels, PCB pads + registers, USB window, vents, 4 corner posts
  oak_box_lid.stl         flat rear lid (print inside-face down): 4 corner screw holes, 4 M3 mount bosses, 1/4-20 boss, zip slots
  robot_mount_plate.stl   90 x 70 x 4 mm robot adapter (double-sided tape / velcro / zip ties), 4 M3 clearance + counterbores
  oak_box_assembly.stl    all parts assembled (preview only)
  preview_*.png           rendered previews

Hardware: 4 x M2.5x8 screws (lid to full-height tray corner posts), 4 x M3x10 screws (robot plate to lid bosses; lid bosses also accept 1/4-20 tripod),
          thin foam strip behind the PCB.
Build: ~/.venvs/cad/bin/python build_oak_box.py
"""
import os, json
import numpy as np
import trimesh
from shapely.geometry import box as sbox
from trimesh.creation import extrude_polygon, cylinder, box

OUT = os.path.dirname(os.path.abspath(__file__))

# ---------------- parameters (mm) ----------------
BOARD_L, BOARD_W = 98.0, 35.0
CAM_X = [13.8, 51.3, 88.8]          # optical centres from board left edge: OV9282, IMX378, OV9282 (Luxonis drawing)
CAM_Y_FROM_TOP = 26.5               # optical centre row from board top edge (lenses sit near one long edge)
CAM_BORE = [6.0, 8.5, 6.0]          # aperture radii
CAM_BEZEL_R = [8.5, 11.5, 8.5]      # outer bezel radii

WALL = 2.4
CLEAR = 3.4                         # wider side clearance -> full-height corner screw posts outside the PCB footprint
INNER_L = BOARD_L + 2 * CLEAR
INNER_W = BOARD_W + 2 * CLEAR
OUT_L = INNER_L + 2 * WALL          # 105.2
OUT_W = INNER_W + 2 * WALL          # 42.2
FRONT_T = 2.4
INNER_D = 20.0
LID_T = 2.4
OUT_D = FRONT_T + INNER_D + LID_T  # 23.8
Z_LID = FRONT_T + INNER_D           # 21.4 inner face of lid
Z_BOARD = 11.5                      # board lens-side face (9.1 mm lens clearance; 9.3 mm rear clearance for heatsink)
PAD_R = 2.2
BEZEL_H = 0.0   # flat front face: no raised rings, the tray prints flat on the bed (first-layer name inlay)
R_CORNER = 4.0

X0 = WALL + CLEAR
Y0 = WALL + CLEAR
CAM_POS = [(X0 + x, Y0 + CAM_Y_FROM_TOP) for x in CAM_X]
POST = 1.9                          # corner post radius (M2.5 lid screws), full height from the front wall
POST_XY = [(WALL + POST - 0.5, WALL + POST - 0.5), (OUT_L - WALL - POST + 0.5, WALL + POST - 0.5),
           (WALL + POST - 0.5, OUT_W - WALL - POST + 0.5), (OUT_L - WALL - POST + 0.5, OUT_W - WALL - POST + 0.5)]
POST_TOP_Z = Z_LID

# ---------------- helpers ----------------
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
    m = cylinder(radius=r, height=z1 - z0, sections=sections)
    m.apply_translation([x, y, (z0 + z1) / 2])
    return m

def bx(x0, y0, z0, x1, y1, z1):
    m = box(extents=(x1 - x0, y1 - y0, z1 - z0))
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m

def diff(a, cutters):
    if not isinstance(cutters, (list, tuple)):
        cutters = [cutters]
    return trimesh.boolean.difference([a] + cutters, engine="manifold")

def union(meshes):
    return trimesh.boolean.union(meshes, engine="manifold")

def on_bed(m):
    m = m.copy()
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m


# ---------------- wall-name inlay (flush, printed with the wall layers) ----------------
NAME = "Dr. Farshid PirahanSiah"
NAME_FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
NAME_CAP = 2.6
NAME_X = OUT_L / 2
NAME_Y0 = 8.0       # front-face name strip above the camera row (camera row starts y~23.8)
NAME_DEPTH = 0.4    # 2 layers at 0.2 mm; first layers print on the plate


def _signed_area(p):
    return 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])


def _name_outline_rings():
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    tp = TextPath((0, 0), NAME, size=10, prop=FontProperties(fname=NAME_FONT))
    rings = [np.asarray(r) for r in tp.to_polygons() if len(r) >= 3]
    outers = [r for r in rings if _signed_area(r) < 0]
    holes = [r for r in rings if _signed_area(r) > 0]
    polys = []
    for o in outers:
        po = Polygon(o)
        hs = [h for h in holes if po.contains(Polygon(h).representative_point())]
        polys.append(Polygon(o, hs))
    u = unary_union(polys)
    return [u] if u.geom_type == "Polygon" else list(u.geoms)


def make_name_front_pocket():
    """Text-shaped cutter in the outer front face z=0..0.4 (first-layer inlay filled by the orange text)."""
    sc = NAME_CAP / 7.28
    geoms = _name_outline_rings()
    mm = trimesh.util.concatenate([trimesh.creation.extrude_polygon(g, height=NAME_DEPTH + 0.02) for g in geoms])
    v = np.asarray(mm.vertices, dtype=float).copy()
    v[:, 0] *= sc
    v[:, 1] *= sc
    mm.vertices = v
    b = mm.bounds
    mm.apply_translation([-(b[0][0] + b[1][0]) / 2.0, -b[0][1], 0.0])
    v = np.asarray(mm.vertices, dtype=float).copy()
    # mirror X so the name reads correctly when viewed from outside the front face (-z)
    m2 = trimesh.Trimesh(vertices=np.column_stack([NAME_X - v[:, 0], NAME_Y0 + v[:, 1], -0.02 + v[:, 2]]),
                         faces=mm.faces.copy(), process=False)
    if m2.volume < 0:
        m2.invert()
    assert m2.is_watertight and m2.volume > 0
    return m2


# ---------------- tray ----------------
outer = rrect_prism(0, 0, OUT_L, OUT_W, 0, OUT_D, R_CORNER)
outer = union([outer] + [cyl(cx, cy, br, -BEZEL_H, 0.5, 64) for (cx, cy), br in zip(CAM_POS, CAM_BEZEL_R)])
cavity = rrect_prism(WALL, WALL, OUT_L - WALL, OUT_W - WALL, FRONT_T, OUT_D + 1.0, R_CORNER - WALL)
tray = diff(outer, cavity)

# PCB support pads (front plane of board rests on these)
pads = [(X0 + 4.4, Y0 + 3.4), (X0 + 39.5, Y0 + 3.4), (X0 + 66.5, Y0 + 3.4), (X0 + 93.6, Y0 + 3.4),
        (X0 + 4.6, Y0 + 27.0), (X0 + 73.5, Y0 + 29.5)]
for px, py in pads:
    for (cx, cy), br in zip(CAM_POS, CAM_BORE):
        d = ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5
        assert d > br + PAD_R + 0.5, ("pad too close to lens", (px, py), (cx, cy), round(d, 2))
pad_meshes = [cyl(px, py, PAD_R, FRONT_T - 0.2, Z_BOARD, 32) for px, py in pads]

# lateral registers (short ribs on inner walls reaching the wider PCB clearance)
regs = []
for rx0, rx1 in ((30.0, 50.0), (57.0, 77.0)):
    regs.append(bx(rx0, WALL - 0.1, FRONT_T - 0.1, rx1, WALL + CLEAR - 0.05, Z_BOARD - 0.2))
for rx0, rx1 in ((20.0, 40.0), (66.0, 86.0)):
    regs.append(bx(rx0, OUT_W - WALL - CLEAR + 0.05, FRONT_T - 0.1, rx1, OUT_W - WALL + 0.1, Z_BOARD - 0.2))
for ry0, ry1 in ((POST_XY[0][1] + 3.0, POST_XY[0][1] + 8.0), (POST_XY[2][1] - 8.0, POST_XY[2][1] - 3.0)):
    regs.append(bx(OUT_L - WALL - CLEAR + 0.05, ry0, FRONT_T - 0.1, OUT_L - WALL + 0.1, ry1, Z_BOARD - 0.2))

# 4 full-height corner posts (start on the front wall -> printable, no floating cantilever)
posts = [cyl(px, py, POST, FRONT_T - 0.2, POST_TOP_Z, 40) for px, py in POST_XY]

tray = union([tray] + pad_meshes + regs + posts)

cut = []
# lens apertures + inner chamfer, through front wall and bezels
for (cx, cy), cr in zip(CAM_POS, CAM_BORE):
    cut.append(cyl(cx, cy, cr, -BEZEL_H - 1, FRONT_T + 1, 64))
    cut.append(cyl(cx, cy, cr + 1.2, FRONT_T - 0.4, FRONT_T + 0.6, 64))
# cable ports: 3 separate openings so USB-C, micro-USB and DC power plugs can all be inserted
# USB-C on left short end (board left edge, ~10 mm from lens edge -> local y ~25 mm)
cut.append(bx(-1.0, Y0 + 20.5, 5.0, WALL + 1.0, Y0 + 30.0, 17.5))
# micro-USB on same left short end (~21 mm from lens edge -> local y ~14 mm)
cut.append(bx(-1.0, Y0 + 10.2, 6.0, WALL + 1.0, Y0 + 17.2, 17.0))
# DC barrel power jack on the long wall opposite the lenses (y=0), x ~42 mm from board left
cut.append(bx(X0 + 36.0, -1.0, 3.0, X0 + 48.0, Y0 + 0.3, 14.0))   # through wall + register to the PCB edge
# cooling slots in the right end wall
for vy in np.linspace(10.0, 32.0, 6):
    cut.append(bx(OUT_L - WALL - 1.0, vy - 1.1, 5.0, OUT_L + 1.0, vy + 1.1, 17.0))
# extra vents through both long side walls over the heatsink/SoC end (x 60..90)
for vx in (62.0, 70.0, 78.0, 86.0):
    cut.append(bx(vx - 1.1, -1.0, 13.2, vx + 1.1, WALL + 1.0, 18.6))
    cut.append(bx(vx - 1.1, OUT_W - WALL - 1.0, 13.2, vx + 1.1, OUT_W + 1.0, 18.6))
# name pocket on outer long wall y=0 (flush orange inlay, no overhang)
cut.append(make_name_front_pocket())
# M3 pilot holes in the 4 corner posts (from the lid side)
for px, py in POST_XY:
    cut.append(cyl(px, py, 1.1, Z_LID - 5.0, Z_LID + 1.0, 28))   # M2.5 self-tap pilot

tray = diff(tray, cut)
tray_print = on_bed(tray)
tray_print.export(os.path.join(OUT, "oak_box_tray.stl"))

# ---------------- lid ----------------
lid = rrect_prism(0, 0, OUT_L, OUT_W, Z_LID, OUT_D, R_CORNER)
CX, CY = OUT_L / 2, OUT_W / 2

# mount bosses on the outside face: 4x M3 self-tap (40 x 18 pattern) + centre 1/4-20 tripod boss
M3_X = CX + np.array([-20.0, 20.0, -20.0, 20.0])
M3_Y = CY + np.array([-9.0, -9.0, 9.0, 9.0])
BOSS_R, BOSS_H = 4.2, 5.0
PILOT_D = 2.6
TRIPOD_R, TRIPOD_H = 7.5, 6.0
bosses = [cyl(x, y, BOSS_R, OUT_D - 0.2, OUT_D + BOSS_H, 40) for x, y in zip(M3_X, M3_Y)]
bosses.append(cyl(CX, CY, TRIPOD_R, OUT_D - 0.2, OUT_D + TRIPOD_H, 56))
lid = union([lid] + bosses)

lid_cut = []
for x, y in zip(M3_X, M3_Y):
    lid_cut.append(cyl(x, y, PILOT_D / 2, OUT_D - 0.1, OUT_D + BOSS_H + 1, 28))
lid_cut.append(cyl(CX, CY, 5.7 / 2, OUT_D - 0.1, OUT_D + TRIPOD_H + 1, 36))
# tray-post screw holes (M3 clearance) + counterbores on the outside face
for px, py in POST_XY:
    lid_cut.append(cyl(px, py, 1.45, Z_LID - 1.0, OUT_D + 1.0, 28))   # M2.5 clearance
    lid_cut.append(cyl(px, py, 2.6, OUT_D - 1.5, OUT_D + 1.0, 28))    # counterbore
# two zip-tie slots near the ends
for sx in (11.0, OUT_L - 11.0):
    lid_cut.append(rrect_prism(sx - 2.5, CY - 9.0, sx + 2.5, CY + 9.0, Z_LID - 1.0, OUT_D + 1.0, 2.2, 6))
lid = diff(lid, lid_cut)
lid_print = on_bed(lid)      # inside face down -> bosses print upward, no supports
lid_print.export(os.path.join(OUT, "oak_box_lid.stl"))

# ---------------- robot adapter plate ----------------
PW, PH, PT = 90.0, 70.0, 4.0
plate2 = rrect_prism(-PW / 2, -PH / 2, PW / 2, PH / 2, 0, PT, 9.0)
p2_cut = []
for x, y in zip(M3_X - CX, M3_Y - CY):
    p2_cut.append(cyl(x, y, 1.7, -1, PT + 1, 32))
    p2_cut.append(cyl(x, y, 3.1, PT - 1.8, PT + 0.1, 32))    # counterbore on robot side
for sx in (-36.0, 36.0):
    p2_cut.append(rrect_prism(sx - 2.5, -11.0, sx + 2.5, 11.0, -1, PT + 1, 2.2, 6))
for sy in (-25.0, 25.0):
    p2_cut.append(rrect_prism(-10.0, sy - 2.5, 10.0, sy + 2.5, -1, PT + 1, 2.2, 6))
plate2 = diff(plate2, p2_cut)
plate2_print = on_bed(plate2)
plate2_print.export(os.path.join(OUT, "robot_mount_plate.stl"))

# ---------------- assembly (preview) ----------------
plate_asm = diff(plate2.copy(), cyl(0, 0, TRIPOD_R + 0.5, -1, PT + 1, 48))
plate_asm.apply_translation([CX, CY, OUT_D + BOSS_H])
assembly = union([tray, lid, plate_asm])
assembly.export(os.path.join(OUT, "oak_box_assembly.stl"))

# ---------------- report ----------------
for name in ("oak_box_tray.stl", "oak_box_lid.stl", "robot_mount_plate.stl", "oak_box_assembly.stl"):
    m = trimesh.load(os.path.join(OUT, name))
    ext = m.bounds[1] - m.bounds[0]
    print(f"{name:24s} watertight={m.is_watertight} faces={len(m.faces):6d} bbox={ext.round(1).tolist()} mm  vol={m.volume/1000:.1f} cm3  zmin={m.bounds[0][2]:.2f}")
print("camera centres:", [(round(x, 1), round(y, 1)) for x, y in CAM_POS], "board front plane z =", Z_BOARD)

# geometry sanity checks
checks = {}
for k, (cx, cy) in enumerate(CAM_POS):
    hits = tray.ray.intersects_location([[cx, cy, -10.0]], [[0, 0, 1.0]], multiple_hits=True)[0]
    checks[f"aperture{k+1}_open"] = bool(len(hits) == 0)
hits_solid = tray.ray.intersects_location([[OUT_L - 6.0, 8.0, -10.0]], [[0, 0, 1.0]], multiple_hits=True)[0]
checks["front_wall_solid_away_from_holes"] = bool(len(hits_solid) > 0)
print("checks", json.dumps(checks))

# ---------------- renders ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

TRAY = trimesh.load(os.path.join(OUT, "oak_box_tray.stl"))
LID = trimesh.load(os.path.join(OUT, "oak_box_lid.stl"))
PLATE = trimesh.load(os.path.join(OUT, "robot_mount_plate.stl"))

def render_parts(parts, path, elev, azim, title):
    fig = plt.figure(figsize=(13, 9), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    light = np.array([0.35, -0.5, -0.8]); light = light / np.linalg.norm(light)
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
    ax.view_init(elev=elev, azim=azim); ax.set_axis_off(); ax.set_title(title, fontsize=13)
    fig.tight_layout(pad=0.2); fig.savefig(path); plt.close(fig); print("render", os.path.basename(path))

def sh(m, dz):
    c = m.copy(); c.apply_translation([0, 0, dz]); return c
T_O = sh(TRAY, -2.2)          # back to assembled coordinates
L_O = sh(LID, Z_LID)          # lid print z=0 is the inside face (orig z=Z_LID)
P_O = sh(PLATE, OUT_D + BOSS_H)
render_parts([(assembly, (0.30, 0.55, 0.80))],
             os.path.join(OUT, "preview_assembly.png"), -24, -62,
             "OAK-D WiFi enclosure + robot plate — assembled (lens side down)")
render_parts([(L_O, (0.25, 0.65, 0.45)), (P_O, (0.90, 0.55, 0.20))],
             os.path.join(OUT, "preview_assembly_back.png"), 32, 122,
             "Robot side: lid bosses, 1/4-20 tripod boss, zip-tie slots + 90×70 robot plate")
render_parts([(TRAY, (0.20, 0.47, 0.80))], os.path.join(OUT, "preview_tray_front.png"), -32, -66,
             "Tray — front/underside: 3 lens apertures + raised bezels, USB window")
render_parts([(TRAY, (0.20, 0.47, 0.80))], os.path.join(OUT, "preview_tray_inside.png"), 30, 118,
             "Tray — open back: PCB support pads, registers, 4 corner posts, USB window, vents")
render_parts([(LID, (0.25, 0.65, 0.45))], os.path.join(OUT, "preview_lid.png"), 28, 118,
             "Lid (printed inside-face down): flat plate, 4 corner screw holes, bosses, tripod boss, zip slots")
render_parts([(PLATE, (0.90, 0.55, 0.20))], os.path.join(OUT, "preview_plate.png"), 38, -60,
             "Robot adapter plate 90×70×4 mm: M3 holes, counterbores, zip-tie slots")
