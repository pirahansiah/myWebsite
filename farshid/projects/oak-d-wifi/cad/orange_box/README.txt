OAK-D WiFi camera box v6 — SINGLE COLOUR ORANGE, 6 magnet places, no supports
========================================================================
Sized to Farshid's measured full board assembly inside the box: 11 x 5 x 3 cm (110 x 50 x 30 mm).

Files
  OAK_D_WiFi_box_ORANGE_single.3mf   A1 mini project, ONE filament PETG orange #FF6A13
  oak_box_tray.stl                   tray, print camera face down (zmin 0)
  oak_box_lid.stl                    lid, print top/outside face down (zmin 0; skirt + lip rise)
  build_orange_box_v6.py             parametric generator
  preview_*.png                      renders

Size (v6, checked against 110 x 50 x 30 board envelope)
  Inner cavity: 160 x 60 x 40 mm  (5 mm extra on EVERY side around 110 x 50 x 30)
    board envelope sits at x=27..137, y=7..57, z=7..37 inside cavity x=2..162, y=2..62, z=2..42.
    Envelope-to-inner-wall margins: 25 mm each end (5 mm side margin + 20 mm cable chamber),
    5 mm each long side, 5 mm front and 5 mm rear.
  Tray outer: 164 x 64 x 42 mm (2 mm walls). Lid: 164 x 69.9 x 3 mm plate + skirt rails
  (skirt outside tray long walls, print height 18 mm). Assembled outer: 164 x 69.9 x 45 mm.
  Cable bays (both ends):
    right wall: y 14..50, z 5..37 (covers USB-C ~24, micro-USB ~34, barrel ~40 at new PCB position)
    left wall:  y 32..54, z 5..37 (white J11 shutter-sync cable)
  Camera apertures (front/tray floor): (42.2, 23.0) dia 12, (79.7, 23.0) dia 17, (117.2, 23.0) dia 12
    (PCB 98 x 35 centred in the 110 x 50 envelope; camera centres 13.8 / 51.3 / 88.8 from USB end,
     lens row 8.5 mm from lens-side edge).
  4 support pads (dia 4, height 5 mm) at the envelope corners x=32/132, y=12/52, top z=7.
  Side vents: 4 slots per long wall at x=58/72/86/100, z=13.5..18.5 (below lid skirt).
  Lid vents: 4 slots at x=58/72/86/100, y=26..38.

6 magnets (unchanged rule) — 3 per long wall x 2 = 6 places, 6 pairs = 12 magnets
  Default for 6 x 2 mm discs: dia 6.2 mm pockets, depth 2.1 mm; MAG_X = 18 / 82 / 146, MAG_Z = 33.
  Tray: horizontal dia 6.2 through-holes in the 2 mm long walls; magnets glue flush.
  Lid: 2.8 mm vertical skirt rails outside the tray long walls with 3 blind dia 6.2 x 2.1 pockets
  per rail on the inner face (0.7 mm outer skin); magnet faces meet across the 0.15 mm skirt gap.
  Change MAG_D / MAG_T at top if your magnets are not 6 x 2 mm.

Print (no supports needed)
  A1 mini 0.4, Textured PEI, 0.20 mm Standard, 3 walls, 20% gyroid, supports OFF, no brim/skirt,
  no prime tower, single orange PETG. 3MF layout: tray centre (90, 52), lid centre (90, 125) on
  the 180 x 180 plate (164 mm length, 64 + 69.9 mm widths with gap; fits A1 mini).
  The old magnet tabs are gone; walls, skirt rails and lip are vertical from the bed. Small
  circular/rectangular spans inside the 6.2 mm holes, vents and slots are short bridges; slicer
  uses no support material. Slice check: return_code 0, warning empty, one filament, 101.0 g
  orange PETG, 0 filament changes, no Prime tower.
