OAK-D WiFi (DM1098OAKD_WIFI / OAK-D-IoT-75 board) — 3D printable enclosure + robot mount
=========================================================================================

Files (all dimensions in mm, print-oriented STL already sitting on z = 0):
  oak_box_tray.stl        front shell: 3 lens apertures + raised bezels, PCB support pads,
                          board registers, 4 corner posts, USB window (left), 6+8 vent slots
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
  2. Optional: press-fit the 4 tray-post pilot holes with an M3 screw to pre-cut threads.
  3. Put an 8 mm foam strip ~90 x 30 mm on the PCB area of the lid, remove camera lens
     protective films, slide the OAK-D WiFi board lens-side down onto the tray pads: lens barrels enter the
     three bezel apertures, connectors face the big left-end window.
  4. Seat the lid on the tray (inside face down onto the posts), 4 x M3x8 screws at the corners.
     Check the streams (http://192.168.68.60/ RGB, http://<mac-ip>:8080/ depth) before final tighten.
  5. Robot plate: 4 x M3x10 screws from the plate's robot side into the lid M3 bosses around the tripod boss.
     Stick the flat side to the robot (chest / shoulder / head as fits Lexibook POWERMAN MASTER) with
     double-sided tape or velcro, or pass 5 mm zip ties through the four plate slots around the body.
  6. Aim the camera; USB-C/micro-USB cables exit through the left-end window and can be strain-tied.
     Cooling: right-end + both side-wall vent slots; keep them unblocked when mounting.

Notes for the Lexibook POWERMAN MASTER
  - The adapter plate is a universal flat pad (90 x 70 mm): no holes or modification on the toy required.
  - For a custom snap/clamp fitted to the robot's exact head or chest width, measure that surface
    (width, curvature) and regenerate: edit build_oak_box.py parameters or ask for a clamp variant.
  - If using the USB-C cable while mounted, allow slack: plug exits on the left end of the box.


Ruler-photo check (22 Dec 2026, IMG_9220..9223)
- Ruler photos confirm the official board drawing used here: PCB 98 x 35 mm, 4 lens-row at 26.5 mm
  from the non-lens long edge (8.5 mm from the lens edge), camera centres 13.8 / 51.3 / 88.8 mm from
  one short edge, USB-C + barrel jack + micro-USB at one short end, white J11 connector at the other.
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
