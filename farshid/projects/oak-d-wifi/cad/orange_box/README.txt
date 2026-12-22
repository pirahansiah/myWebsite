OAK-D WiFi camera box v3 — SINGLE COLOUR ORANGE, magnetic lid, 2 cm cable chamber
=============================================================================
Files
  OAK_D_WiFi_box_ORANGE_single.3mf   A1 mini project, ONE filament PETG orange #FF6A13
  oak_box_tray.stl                   tray, print front/camera face down (zmin 0)
  oak_box_lid.stl                    lid, print outside face down (zmin 0; lip + magnet pockets up)
  build_orange_box_v3.py             parametric generator (all constants at top)
  preview_*.png                      quick geometry renders

Board (DM1098OAKD_WIFI / DM1098OAKW R0M0E0), confirmed with d.DNG ruler photo:
  PCB 98 x 35 x 1.6 mm; cameras 13.8 / 51.3 / 88.8 mm from the USB-C end (37.5 mm pitch),
  8.5 mm from the lens-side long edge (26.5 mm from the other). In the mounted orientation
  (heatsink up, open box): white J11 on the LEFT short end; USB-C, micro-USB and 5 V DC barrel
  ALL on the RIGHT short end (across 35 mm width: USB-C ~9.8, micro-USB ~19.8, barrel ~25.5 mm);
  micro-USB on the camera side, USB-C/barrel on the heatsink side.
  Camera apertures (tray front wall): (12.2, 11.5) dia 12, (49.7, 11.5) dia 17, (87.2, 11.5) dia 12.

v3 changes
  - MAGNETIC LID replaces screws (you supplied small disc magnets). Default pockets are for
    6 x 2 mm magnets: pocket dia 6.2 mm, depth 2.1 mm, 4 pairs = 8 magnets total, in four
    external tabs on the long walls at (14, 1), (14, 40), (110, 1), (110, 40).
    Tray tabs: solid from z=16 up to rim 21.3; magnet drops in from rim top, flush at 21.3.
    Lid ears: flange 3.0 mm thick; magnet drops into pocket on inner face (print top), leaving
    0.9 mm outer skin; magnet faces meet at the tray rim plane z=21.3 for direct attraction.
    Lid lip is notched around the 4 tabs (0.2 mm clearance) and still locates the lid.
    If your magnets are not 6 x 2 mm, change MAG_D / MAG_T at the top of build_orange_box_v3.py.
  - CABLE SPACE: +20 mm (2 cm) chamber at the connector/right end between PCB connector edge
    (x=101) and inner right wall (x=122), plus a 30 x 15.5 mm exit bay in the right end wall
    (y 5..35, z 4..19.5). Total outer length now 124 mm; width 41 mm (47.4 mm across the 4 magnet
    tabs); tray height 21.3 mm; lid 3.0 mm; assembled height 24.3 mm.
    Change CABLE_SPACE at top for more/fewer cm.
  - Unchanged from v2: 2 mm walls, 1 mm board side clearance, 8.8 mm camera-side and 8.9 mm
    heatsink-side clearance (PCB front plane z=10.8, back z=12.4, lid inner face z=21.3),
    8 support pads under the board footprint, flat camera face (no bezels), 4 side vents per
    long wall over the heatsink, 4 lid vents. No names, no robot plate, no black filament.

Print / assembly
  A1 mini 0.4, Textured PEI, 0.20 mm Standard, 3 walls, 20% gyroid, no supports, no brim/skirt,
  no prime tower; single orange PETG. 3MF layout: tray centre (90, 60), lid centre (90, 120) on
  the 180 x 180 plate. Print both flat; press magnets into the 8 pockets (check polarity: tray
  magnet top faces lid magnet opposite pole; glue with a drop of CA); place PCB lens-side down on
  the pads with the 3 lenses in the floor apertures and connectors facing the 2 cm chamber; press
  the lid on. Optional 8 mm EVA foam strip on the lid side presses the PCB onto the pads.
  Cable chamber fits the 3 plugs/overmolds and bends inside the 20 mm space before exiting the bay.

Verified
  Tray and lid watertight, zmin 0. All 3 apertures open; solid wall between them; right connector
  bay open at USB-C/micro/barrel heights; left end solid; 4 tray + 4 lid magnet pockets blind
  (no through-holes; tray floor 2.1 mm below rim top; lid 0.9 mm outer skin).
  Bambu CLI slice: return_code 0, warning_message empty, one filament, 37.3 g orange PETG,
  filament_change_times 0, no prime tower.
