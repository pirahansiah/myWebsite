OAK-D WiFi camera box v2 — SINGLE COLOUR ORANGE, no names, no robot plate
=====================================================================
Files
  OAK_D_WiFi_box_ORANGE_single.3mf   Bambu Studio A1 mini project, ONE filament: PETG orange #FF6A13
  oak_box_tray.stl                  bottom tray, print flat (front/camera face on bed), zmin 0
  oak_box_lid.stl                   lid, print with outside face on bed, zmin 0 (friction lip up)
  build_orange_box.py               parametric generator (all constants at top)
  preview_*.png                     quick geometry renders

Board (Luxonis DM1098OAKD_WIFI / DM1098OAKW R0M0E0)
  PCB 98 x 35 mm, 1.6 mm thick; camera row 8.5 mm from the lens long edge (26.5 mm from the other).
  Camera centres measured from the USB-C end: 13.8 mm (OV9282, bore dia 12), 51.3 mm (IMX378,
  bore dia 17), 88.8 mm (OV9282, bore dia 12).
  Correct handling (heatsink up / open box):
    - white J11 shutter connector on the LEFT short edge
    - USB-C, micro-USB and 5 V DC barrel jack ALL on the RIGHT short edge.
      Across the 35 mm width from the lens-side edge: USB-C ~9.8 mm, micro-USB ~19.8 mm,
      DC barrel ~25.5 mm. micro-USB is on the camera side of the PCB; USB-C and barrel on the
      heatsink side. This is why all cable openings are now in the RIGHT end wall, not the left
      end or a long wall.

Enclosure (mm)
  Outer 104.0 x 41.0 x 23.3 (R4 corners)   wall 2.0   front 2.0   lid 2.0
  Inner 100.0 x 37.0 x 19.3                board clearance 1.0 mm all sides
  Board camera-side face at z = 10.8 from outer front: 8.8 mm front clearance (camera modules),
  8.9 mm rear clearance (heatsink + ESP32). Board back at z = 12.4; lid inner face z = 21.3.
  Camera apertures (in tray front wall, no raised bezels):
    (12.2, 11.5) dia 12 ; (49.7, 11.5) dia 17 ; (87.2, 11.5) dia 12
    [world X from the J11/left end; USB-C is at the right end]
  PCB support pads: 8 pads dia 4.0 x 8.8 high at y = 24.0 and 32.5, x = 8/37.3/66.7/96
    (two rows on the free half of the board, clear of every lens bore).
  Connector bay in RIGHT end wall: y = 6.0..35.0, z = 4.0..19.0 (one wide opening clears all
    three plugs/overmolds; the board edge sits 1 mm behind the inner wall).
  Side cooling slots: 2 x 5 mm through both long walls at x = 30/39/48/57, z = 13.5..18.5.
  Lid: plain 2.0 mm plate + 3 mm friction lip (1.0 mm thick, 0.12 mm clearance), printed outside
    face on bed; 4 x 2 x 12 mm vent slots over the heatsink at x = 34/42/50/58, y = 14.5..26.5.
  No screw posts, no hardware, no camera bezels, no names, no robot plate.

Print
  Bambu A1 mini 0.4, Textured PEI, 0.20 mm Standard, 3 walls, 20% gyroid, no supports, no brim,
  no skirt, no prime tower. Single PETG orange filament. Layout in 3MF: tray centre (90, 67.5),
  lid centre (90, 112.5) on the 180 x 180 plate.
  Assembly: print both flat; clean the 3 lens apertures and connector bay; place the board
  lens-side down on the 8 pads (lenses into the 3 floor holes; cable connectors at the open right
  end); press the lid's friction lip into the tray (optional small drop of glue or thin tape on
  the lip). A 8 mm EVA foam pad can be pressed behind the PCB if you want it held down.

Checks done
  Tray/lid watertight, zmin = 0. Front ray-casts through all 3 camera bores pass; solid wall
  between apertures; right connector bay ray-tested open at USB-C/micro/barrel heights; left end
  solid. Bambu CLI slice: return_code 0, warning_message empty, 1 filament, ~29.9 g used,
  filament_change_times 0, no Prime tower feature.
