
Bambu Studio project
  ~/oak-depth/cad/bambu/OAK_D_WiFi_box_2color_PETG_A1mini.3mf
  A1 mini 0.4, Textured PEI, 0.20mm Standard, 3 walls, 20% gyroid, no prime tower.
  Filament 1 PETG black #16171A: tray + lid. Filament 2 PETG orange #FF6A13: robot plate.
  Slice: 2 filaments, 21 swaps, 62 g total, 2h 46m.

Name text (added 22 Dec 2026)
  "Dr. Farshid PirahanSiah" embossed on the outer side of every part, in the contrasting PETG:
    tray  -> outer long wall y=0, orange, cap height 2.6 mm (~40 mm long), above the side vents
    lid   -> outer flat face strip y=4.8..7.45, orange, cap height 2.6 mm, clear of bosses/slots
    plate -> outer long edge y=-35, black, cap height 2.2 mm (~34 mm long), z 0.9..3.14
  Each name is a separate watertight part (0.15 mm embedded, 0.60 mm raised = 3 layers at 0.2 mm):
    extruder 2 (orange) on the black tray + lid; extruder 1 (black) on the orange plate.
  Slice check: 2 filaments, 35 swaps, 49.8 g black + 21.7 g orange, 3 h 31 min total, no prime tower.
  Text-only STLs in cad/bambu/text/; diagnostic views name_text_*.png.

Prime tower removal in Bambu Studio GUI (fixed 22 Dec 2026)
- The 3MF now lists the changed process keys in project_settings.config -> different_settings_to_system[0]
  (enable_prime_tower;wall_loops;sparse_infill_density;sparse_infill_pattern;brim_type;brim_width;
  prime_tower_width;prime_tower_brim_width). Without that list Studio reloads the stock preset where
  enable_prime_tower=1 and shows a purge cube at wipe_tower_x/y even though the JSON says 0.
- With the list, opening the project shows NO cube/marker on the plate; disabled state is respected.
  Studio may show one green informational tip ('Prime tower improves... recommended'); that is not a
  warning and does not add anything to the plate.

Name placement corrected for printability (22 Dec 2026)
- Plate (orange): black name moved OFF the vertical edge onto the TOP FACE border strip:
  y=-33.0..-30.76 mm (exposed strip outside the box footprint and clear of the zip slot at y=-25),
  x=-16.8..16.8 mm, z=3.85..4.60 mm -> flat on the plate top layers, then the box sits above it.
- Lid (black): orange name on the outer flat face (print z=2.25..3.00) near y=4.8..7.45; flat on
  the lid face layers. Clear of bosses, slots and counterbores.
- Tray (black): orange name is now a FLUSH INLAY, not a protruding relief: same text solid is cut
  0.75 mm into the outer long wall y=0 (pocket z 22.0..24.65 mm in print coords, above the side
  vents which end at 20.8 mm and below the rim at 27.0) and the orange text part fills it exactly
  (zero overlap, union watertight). It prints in the same layers as the wall — no overhang.

Black box name final: first-layer inlay on the outer front face (z=0..0.4, orange fills exact
pocket cut into the tray STL); flat front face with bezels removed (BEZEL_H=0) so the box prints
directly on the plate, then the rest of the box prints above the orange name layers.
