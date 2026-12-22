OAK-D WiFi camera box v4 — SINGLE COLOUR ORANGE, magnetic lid, 2 cm cable chambers BOTH ends
==========================================================================================
Files
  OAK_D_WiFi_box_ORANGE_single.3mf   A1 mini project, ONE filament PETG orange #FF6A13
  oak_box_tray.stl                   tray, print front/camera face down (zmin 0)
  oak_box_lid.stl                    lid, print outside face down (zmin 0; lip + magnet pockets up)
  build_orange_box_v4.py             parametric generator (all constants at top)
  preview_*.png                      quick geometry renders

Board (DM1098OAKD_WIFI / DM1098OAKW R0M0E0), camera spacing confirmed from d.DNG ruler photo:
  PCB 98 x 35 x 1.6 mm; cameras 13.8 / 51.3 / 88.8 mm from USB-C end (37.5 mm pitch),
  8.5 mm from lens-side long edge. Mounted orientation (heatsink up/open box): white J11 on the
  LEFT short end; USB-C, micro-USB and 5 V DC barrel ALL on the RIGHT short end.
  Camera apertures (tray front wall): (32.2, 11.5) dia 12, (69.7, 11.5) dia 17, (107.2, 11.5) dia 12.

v4 changes
  - CABLE SPACE BOTH SIDES: 20 mm (2 cm) empty chamber at EACH end of the board.
    Board now centred: x = 23..121, y = 3..38 inside cavity 2..142 x 2..39.
    Right end wall: 30 x 15.5 mm USB-C/micro-USB/barrel exit bay (y 5..35, z 4..19.5).
    Left end wall: 20 x 15.5 mm J11 shutter-sync cable bay (y 18..38, z 4..19.5), also gives
    cable-bend room on the left side.
    Total outer length 144 mm (was 124); width 41 mm (47.4 across magnet tabs); tray 21.3 mm +
    lid 3.0 mm = 24.3 mm assembled. Change CABLE_SPACE at top for more/fewer cm per side.
  - MAGNETIC LID: 4 pairs = 8 small disc magnets, default pockets 6 x 2 mm (pocket dia 6.2 mm,
    depth 2.1 mm) in external tabs on the long walls at (14,1), (14,40), (130,1), (130,40).
    Tray pockets open at rim top; lid pockets open at inner face under 3 mm ears with 0.9 mm
    outer skin; magnet faces meet at rim plane z=21.3. Friction lip notched around 4 tabs.
    If your magnets differ, change MAG_D / MAG_T at top of build_orange_box_v4.py.
  - Same 2 mm walls, 1 mm board side clearance, 8.8 mm camera-side / 8.9 mm heatsink-side depth
    (board front z=10.8, back z=12.4, lid inner face z=21.3), 8 support pads within the board
    footprint, flat camera face (no bezels), 4 side vents per long wall, 4 lid vents, no names,
    no robot plate, no black filament.

Print / assembly
  A1 mini 0.4, Textured PEI, 0.20 mm Standard, 3 walls, 20% gyroid, no supports, no brim/skirt,
  no prime tower; single orange PETG. 3MF layout: tray centre (90, 58), lid centre (90, 122) on
  the 180 x 180 plate. Print both flat; glue 8 magnets (check polarity: facing magnets opposite
  poles); place PCB lens-side down on the pads, lenses in floor apertures, connectors facing the
  end chambers; press lid on. Optional 8 mm EVA foam strip behind the PCB.

Verified
  Tray/lid watertight, zmin 0. All 3 apertures open; wall solid between apertures; right connector
  bay open; left J11 bay open and rest of left end solid; 4 tray + 4 lid magnet pockets blind;
  watertight at 144 x 47.4 mm bbox. Bambu CLI slice: return_code 0, warning_message empty, one
  filament, 42.1 g orange PETG, filament_change_times 0, no prime tower.
