OAK-D WiFi (DM1098OAKD_WIFI / OAK-D-IoT-75 board) — 3D printable enclosure + robot mount
=========================================================================================

Files (all dimensions in mm, print-oriented STL already sitting on z = 0):
  oak_box_tray.stl        front shell: 3 lens apertures + raised bezels, PCB support pads,
                          board registers, 4 corner posts, USB window (left), 6 vent slots (right)
  oak_box_lid.stl         flat rear lid, print inside-face down: 4 corner screw holes with
                          counterbores, 4x M3 mount bosses, centre 1/4-20 tripod boss, 2 zip-tie slots
  robot_mount_plate.stl   90 x 70 x 4 mm adapter plate: 4 M3 holes with counterbores,
                          2 long + 2 short zip-tie / velcro slots, flat face for tape
  oak_box_assembly.stl    all parts assembled (preview only, not for printing)
  preview_*.png           rendered previews (assembly, tray front/inside, lid, plate)
  build_oak_box.py        parametric generator (trimesh + manifold3d + shapely), edit values and re-run

Outer box: 105.2 x 42.2 x 23.8 mm (front bezels add 2.2 mm). Inner cavity: 100.4 x 37.4 x 19.0 mm.
Board clearance: 1.2 mm each side, lens clearance 10.6 mm behind inner front wall,
board front plane at z = 13.0 from outer front. Corner screw posts sit behind the board.

Board geometry used (Luxonis DM1098OAKW dimension drawing):
  PCB 98 x 35 mm; 4x 2 mm positioning holes; camera optical centres 13.8 / 51.3 / 88.8 mm from left edge,
  on a row 26.5 mm from top edge (lenses sit near one long edge); centre IMX378, outer OV9282.
  Apertures: outer 2 x Ø12 mm, centre Ø17 mm (bores); bezels Ø17 / Ø23 / Ø17 mm.

Hardware needed
  4 x M3 x 8 mm screws   (lid -> tray corner posts, self-tap into Ø2.6 mm pilot holes)
  4 x M3 x 10 mm screws  (robot plate -> lid M3 bosses, M3 self-tap pilot Ø2.6)
  2 mm EVA foam strip ~90 x 30 mm (behind PCB, presses board onto pads)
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
  3. Put a 2 mm foam strip on the PCB area of the lid (or inside tray on the pads), remove camera lens
     protective films, slide the OAK-D WiFi board lens-side down onto the tray pads: lens barrels enter the
     three bezel apertures, connectors face the big left-end window.
  4. Seat the lid on the tray (inside face down onto the posts), 4 x M3x8 screws at the corners.
     Check the streams (http://192.168.68.60/ RGB, http://<mac-ip>:8080/ depth) before final tighten.
  5. Robot plate: 4 x M3x10 screws from the plate's robot side into the lid M3 bosses around the tripod boss.
     Stick the flat side to the robot (chest / shoulder / head as fits Lexibook POWERMAN MASTER) with
     double-sided tape or velcro, or pass 5 mm zip ties through the four plate slots around the body.
  6. Aim the camera; USB-C/micro-USB cables exit through the left-end window and can be strain-tied.
     Cooling: right-end vent slots; keep them unblocked when mounting.

Notes for the Lexibook POWERMAN MASTER
  - The adapter plate is a universal flat pad (90 x 70 mm): no holes or modification on the toy required.
  - For a custom snap/clamp fitted to the robot's exact head or chest width, measure that surface
    (width, curvature) and regenerate: edit build_oak_box.py parameters or ask for a clamp variant.
  - If using the USB-C cable while mounted, allow slack: plug exits on the left end of the box.
