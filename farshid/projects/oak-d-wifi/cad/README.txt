OAK-D WiFi (DM1098OAKD_WIFI / OAK-D-IoT-75 board) — 3D printable enclosure + robot mount
=========================================================================================

Files (all dimensions in mm, print-oriented STL already sitting on z = 0):
  oak_box_tray.stl        front shell: 3 lens apertures + raised bezels, PCB support pads,
                          board registers, 4 corner posts, 2 left-end cable ports (USB-C + micro-USB), barrel power opening in the top long wall, 6+8 vent slots
  oak_box_lid.stl         flat rear lid, print inside-face down: 4 corner screw holes with
                          counterbores, 4x M3 mount bosses, centre 1/4-20 tripod boss, 2 zip-tie slots
  robot_mount_plate.stl   90 x 70 x 4 mm adapter plate: 4 M3 holes with counterbores,
                          2 long + 2 short zip-tie / velcro slots, flat face for tape
  oak_box_assembly.stl    all parts assembled (preview only, not for printing)
  preview_*.png           rendered previews (assembly, tray front/inside, lid, plate)
  build_oak_box.py        parametric generator (trimesh + manifold3d + shapely), edit values and re-run

Outer box: 109.6 x 46.6 x 24.8 mm (front bezels add 2.2 mm). Inner cavity: 104.8 x 41.8 x 20.0 mm.
Board clearance: 3.4 mm each side; lens clearance 9.1 mm behind inner front wall; rear clearance
9.3 mm behind the PCB (fits the autofocus module on the front and the finned heatsink on the back);
board front plane at z = 11.5 from outer front. Four full-height M2.5 corner screw posts stand
outside the PCB footprint and start on the front wall (printable, no floating cantilever).
Vents: 6 slots in the connector-opposite end wall + 4 slots in each long side wall over the SoC/heatsink end.

Board geometry used (Luxonis DM1098OAKW dimension drawing):
  PCB 98 x 35 mm; 4x 2 mm positioning holes; camera optical centres 13.8 / 51.3 / 88.8 mm from left edge,
  on a row 26.5 mm from top edge (lenses sit near one long edge); centre IMX378, outer OV9282.
  Apertures: outer 2 x Ø12 mm, centre Ø17 mm (bores); bezels Ø17 / Ø23 / Ø17 mm.

Hardware needed
  4 x M2.5 x 8 mm screws (lid -> tray full-height corner posts, self-tap into Ø2.2 mm pilot holes)
  4 x M3 x 10 mm screws  (robot plate -> lid M3 bosses, M3 self-tap pilot Ø2.6)
  8 mm EVA foam strip ~90 x 30 mm (behind PCB, presses board onto pads; compressible)
  Optional: 1/4-20 tripod screw (self-taps into Ø5.7 mm boss hole in the lid centre)
  Robot attachment: double-sided foam tape / velcro on the plate's flat face, or 2 zip ties (5 mm wide)
  through the plate slots (wrap around the robot body/head), or thin elastic straps.

Print settings (Bambu Studio / any FDM)
  Material: PLA or PETG (PLA fine: board runs ~60 C at the die, enclosure stays warm not hot; PETG if robot use is rough)
  Nozzle 0.4 mm, layer 0.2 mm (0.16 for bezels), 3 perimeters, 4 top/bottom, 20-25% gyroid infill.
  Orientation: print the STLs as supplied (tray lens-side down, lid inside-face down, plate flat).
  Supports: OFF (all features print without supports). Brim optional for the plate (tall thin corners).
  Estimated mass: tray ~26 cm3, lid ~12 cm3, plate ~23 cm3 -> ~75 g PLA total.

Assembly
  1. Print tray, lid, robot plate.
  2. Optional: run an M2.5 screw into the 4 tray-post pilot holes once to pre-cut threads.
  3. Put an 8 mm foam strip ~90 x 30 mm on the PCB area of the lid, remove camera lens
     protective films, slide the OAK-D WiFi board lens-side down onto the tray pads: lens barrels enter the
     three bezel apertures; USB-C + micro-USB face the two left-end openings and the DC barrel jack lines up with the side-wall opening.
  4. Seat the lid on the tray (inside face down onto the posts), 4 x M2.5x8 screws at the corners.
     Check the streams (http://192.168.68.60/ RGB, http://<mac-ip>:8080/ depth) before final tighten.
  5. Robot plate: 4 x M3x10 screws from the plate's robot side into the lid M3 bosses around the tripod boss.
     Stick the flat side to the robot (chest / shoulder / head as fits Lexibook POWERMAN MASTER) with
     double-sided tape or velcro, or pass 5 mm zip ties through the four plate slots around the body.
  6. Aim the camera; USB-C + micro-USB exit the two left-end ports, the DC power barrel plug exits the
     long side wall opposite the lenses (x ~48 mm from the left end). Strain-tie the cables.
     Cooling: right-end + both side-wall vent slots; keep them unblocked when mounting.

Notes for the Lexibook POWERMAN MASTER
  - The adapter plate is a universal flat pad (90 x 70 mm): no holes or modification on the toy required.
  - For a custom snap/clamp fitted to the robot's exact head or chest width, measure that surface
    (width, curvature) and regenerate: edit build_oak_box.py parameters or ask for a clamp variant.
  - Cables: USB-C and micro-USB exit the left short end; DC power exits the top long wall opposite the lenses.


Ruler-photo check (22 Dec 2026, IMG_9220..9223)
- Ruler photos confirm the official board drawing used here: PCB 98 x 35 mm, 4 lens-row at 26.5 mm
  from the non-lens long edge (8.5 mm from the lens edge), camera centres 13.8 / 51.3 / 88.8 mm from
  USB-C + micro-USB on the left short end; DC barrel jack on the long edge opposite the lens row; white J11 connector on the other short end.
- Raw ruler reading in photo IMG_9223 is ~105 x 35 mm: the width matches 35 mm exactly, the length is
  inflated ~7% by phone wide-angle distortion toward the frame edges (official drawing says 98 mm).
- Photo IMG_9220 confirms two stereo lenses ~70 px and the larger autofocus centre lens ~85 px
  (about 6.1 and 7.4 mm optical openings) -> bores Ø12 and Ø17 with 2.2 mm clearance are right.
- Photo IMG_9222 confirms lens row hugs one long edge and the heatsink sits on the opposite face ->
  depth split changed to 9.1 mm front / 9.3 mm rear (was 10.6 / 6.8).

Bambu Studio project (fixed 22 Dec 2026)
  bambu/OAK_D_WiFi_box_2color_PETG_A1mini.3mf
  A1 mini 0.4, Textured PEI, 0.20 mm Standard, 3 walls, 20% gyroid; prime tower disabled, brim off,
  wipe-tower coordinates kept inside the bed.
  Filament 1 PETG black #16171A: tray + lid. Filament 2 PETG orange #FF6A13: robot plate.
  Plate layout (180x180): tray (90, 27.7), lid (90, 78.3), plate (90, 140.6) - 4.4 mm margins.
  Fixes: corner posts moved outside the board and extended to the front wall -> no floating cantilever
  warning; board clearance 3.4 mm; brim off and wipe-tower coords valid -> no 'G-code path beyond
  plate boundaries' error.

Cable ports (fixed 22 Dec 2026)
- Three separate openings so all 3 plugs can be inserted together:
  1. Left end wall, USB-C slot: y 26.3..35.8 mm, z 5.0..17.5 mm (in tray print coordinates
     subtract 2.2 mm for assembled z).
  2. Left end wall, micro-USB slot: y 16.0..23.0 mm, z 6.0..17.0 mm; 3.3 mm pillar between slots.
  3. Top long wall y=0, DC barrel jack: x 41.8..53.8 mm (centred 47.8 mm from left outer edge),
     z 3.0..14.0 mm; cut through the inner register to the PCB edge so the barrel reaches the jack.
- Barrel opening is on the wall opposite the camera lens row, matching the real board: in photo
  a.DNG USB-C is ~10 mm and micro-USB ~21 mm from the lens edge on the left short edge; the barrel
  jack sits ~31 mm from the lens edge near the opposite long edge, ~42 mm from the board left end.

Name inlay placement (22 Dec 2026)
- Tray name is a flush 0.75 mm inlay in the outer long wall y=0 (pocket cut into tray STL at
  print z 22.0..24.65, text part fills it exactly). Lid name on outer flat face; plate name on its
  top-face border strip y=-33.0..-30.76. All three print on existing layers, no floating text.

Name placement final (22 Dec 2026) + flat front face
- Removed the 2.2 mm raised lens bezel rings (BEZEL_H=0): they lifted the whole front face 2.2 mm
  above the bed (huge unprintable bridge). Front face is now flat and sits directly on the plate;
  apertures still clear the 3 lenses. Tray print height is 24.8 mm (124 layers).
- Tray name: FIRST-LAYER INLAY on the outer front face (z=0..0.4 mm, 2 layers, 0.4 mm deep pocket
  cut into the STL + orange text part filling it exactly). It prints on the build plate first and
  the black box builds around/above it; read from outside, x=34.9..74.7, y=8.0..10.65 mm, above
  the camera row. Zero overlap, union watertight, not mirrored.
- Robot plate name: black on top face strip y=-33.0..-30.76, z=3.85..4.6 (unchanged, approved).
- Lid name: orange on outer flat face z=2.25..3.0 (unchanged, approved).
- Slice after change: PASS, 124 layers, 2 PETG, 20 swaps, 46.3 g black + 19.4 g orange, 2 h 58 min,
  no prime tower.
