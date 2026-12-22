OAK-D WiFi camera box v12 — LIGHT single-colour orange for 105 x 41 x 35 mm board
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


v7 magnet update (22 Dec 2026) — actual magnets: 4 mm dia x 1.5 mm thick neodymium
  MAG_D = 4.0, MAG_T = 1.5; pockets dia 4.2 mm, depth 1.6 mm.
  6 places unchanged: 3 per long wall x 2 walls = 6 pairs (12 magnets), x = 18 / 82 / 146, z = 33.
  Tray "big box": blind pockets opening on the OUTSIDE face of each long wall, each surrounded
    by an inner support boss radius 3.2 mm that protrudes 1.2 mm into the cavity and leaves
    1.6 mm solid backing behind the magnet pocket. The magnet is glued from outside (dab of
    CA/epoxy on the back), sits flush/slightly recessed, and cannot fall through into the box.
    Bosses clear the 110 x 50 board envelope (y=7..57) by 3.8 mm and sit above the side vents.
  Lid: skirt rails have 6 blind dia 4.2 x 1.6 pockets opening on the inner face; outer skin
    behind each magnet is 1.2 mm. Magnet faces meet across the 0.15 mm skirt gap at the rim.
  No separate magnet holder/supporter needed; supports still OFF (slice: no Support feature,
    warning empty, one filament, 101.8 g orange PETG, 0 colour changes). Small 1.2 mm bosses are
    short vertical bumps from the wall; no support material.


v8 camera spacing correction (22 Dec 2026, from d.DNG):
  Centre camera to RIGHT camera (USB-C end, right) = 35 mm; centre camera to LEFT camera = 40 mm.
  Along length from USB-C end: 13.8 / 48.8 / 88.8 mm (was 13.8 / 51.3 / 88.8, centre hole was 2.5 mm too far left).
  Tray front apertures now: (42.2, 23.0) dia 12, (82.2, 23.0) dia 17, (117.2, 23.0) dia 12.
  World spacing: left stereo 42.2 -> centre 82.2 = 40.0 mm; centre 82.2 -> right stereo 117.2 = 35.0 mm.
  Everything else unchanged (164 x 64 x 42 tray, 164 x 69.9 lid, 45 assembled, 6 magnets 4 x 1.5 mm,
  supports OFF, one orange filament 101.8 g, warning empty, no prime tower).


v9 camera holes (22 Dec 2026): nominal 40 mm BOTH sides, oversized side holes covering 35..40 mm
  Centre aperture stays (82.2, 23.0) dia 17.
  Side apertures now at 40 mm from centre: (42.2, 23.0) and (122.2, 23.0), each dia 20 mm (r 10)
  instead of dia 12. This keeps the stereo lens fully inside the opening whether its real centre
  is 35 mm, 40 mm (or anything between) from the centre camera, on either side.
  Everything else unchanged: 164 x 64 x 42 tray, 164 x 69.9 lid, 45 assembled; 6 magnet places
  for 4 x 1.5 mm magnets (x 18/82/146, z 33) with tray bosses and lid skirt pockets; supports OFF;
  single orange PETG, slice PASS 101.0 g, no warnings, no prime tower.


v10 lighter box (22 Dec 2026) — 101 g -> 80.2 g orange PETG
  - Wall thickness 2.0 -> 1.6 mm (all walls and tray floor/front); lid plate 3.0 -> 1.6 mm;
    lid skirt rails 2.8 -> 2.4 mm thick, 18 -> 15.5 mm print height.
  - Print settings: 2 wall loops (was 3), 15% gyroid infill (was 20%).
  - Inner cavity unchanged 160 x 60 x 40 mm: 110 x 50 x 30 board still has 5 mm extra every side
    + 20 mm cable chamber each end. Outer tray 163.2 x 63.2 x 41.6; lid 163.2 x 68.3 x 1.6 plate
    + skirt; assembled 163.2 x 68.3 x 43.2 mm.
  - Magnet pockets unchanged 6 pairs for 4 x 1.5 mm magnets; tray bosses still give 1.6 mm solid
    backing behind each pocket; lid skirt pocket outer skin now 0.8 mm.
  - Camera holes unchanged: (41.8, 22.6) dia20, (81.8, 22.6) dia17, (121.8, 22.6) dia20
    (nominal 40 mm both sides; side dia20 covers 35..40 mm).
  - Slice: PASS, return 0, warning empty, 1 filament, 80.2 g orange PETG, 0 filament changes,
    no supports, no prime tower.


v12 size correction (22 Dec 2026) — measured board envelope 10.5 x 4.1 x 3.5 cm (105 x 41 x 35 mm)
  - Board envelope 105 x 41 x 35 instead of 110 x 50 x 30.
  - Extra space on every side: 3 mm (was 5 mm); cable chamber 20 mm at EACH end unchanged.
  - Inner cavity: 151 x 47 x 41 mm  (3+20 + 105 + 3+20 = 151 length; 3+41+3 = 47 width;
    3+35+3 = 41 depth). Board envelope at x=24.6..129.6, y=4.6..45.6, z=4.6..39.6.
  - Outer: tray 154.2 x 50.2 x 42.6; lid 154.2 x 56.5 x 1.6 plate + 15.5 skirt rails;
    assembled 154.2 x 56.5 x 44.2 mm.  Lighter: 67.6 g orange PETG.
  - 1.6 mm walls/floor/lid plate; 2 wall loops; 15% gyroid; supports OFF.
  - Camera apertures for 98 x 35 PCB centred inside 105 x 41 envelope:
    (37.3, 16.1) dia 20, (77.3, 16.1) dia 17, (117.3, 16.1) dia 20
    (nominal 40/40 spacing; side dia 20 still covers real 35..40 mm lens positions).
  - 6 magnet places unchanged (x = 18 / 77.1 / 136.2, z = 33), bigger 6 x 2 mm magnets:
    pockets dia 6.2 x 2.1, tray bosses r 4.2 with 1.6 mm backing, lid skirt 3.0 mm (0.9 skin).
  - Cable bays: right y 8..43 z 5..38; left J11 y 24..46 z 5..38.
  - Side vents and lid vents x = 50 / 68 / 86 / 104.
  - Slice PASS: return 0, warning empty, one orange filament, 67.6 g, 0 changes, no supports,
    no prime tower. 3MF plate: tray centre (90, 58.8), lid centre (90, 118.1).
