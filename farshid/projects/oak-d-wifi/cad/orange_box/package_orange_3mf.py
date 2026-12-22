#!/usr/bin/env python3
"""Package the v2 orange tray + lid as a ONE-filament orange PETG 3MF for A1 mini."""
import json, os, sys, zipfile
import numpy as np, trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bambu"))
import make_oak_3mf as m

ORANGE = "#FF6A13"
BED = (90.0, 90.0)
OUT = os.path.join(HERE, "OAK_D_WiFi_box_ORANGE_single.3mf")
CFG = os.path.join(HERE, "build", "orange_cli_dump.config")
PARTS = [
    ("tray", os.path.join(HERE, "oak_box_tray.stl"), "OAK-D WiFi box tray v12 for 105x41x35 board +3mm all sides +2cm cable both ends (orange PETG)", (90.0, 58.8)),
    ("lid", os.path.join(HERE, "oak_box_lid.stl"), "OAK-D WiFi box lid v12 (orange PETG)", (90.0, 118.1)),
]

cfg = m.fix_project_settings(json.load(open(CFG)), [ORANGE])
# lighter box: 2 walls, 15% gyroid (Farshid does not need a very strong box)
cfg["wall_loops"] = "2"
cfg["sparse_infill_density"] = "15%"
# single filament: no tower, no skirt/brim, 3 walls, 20% gyroid, textured PEI
assert m.fix_project_settings is not None
meshes = {}
for key, fn, name, center in PARTS:
    mesh = trimesh.load(fn)
    assert mesh.is_watertight, fn
    lo, hi = mesh.bounds
    shift = [center[0] - (lo[0] + hi[0]) / 2 - BED[0],
             center[1] - (lo[1] + hi[1]) / 2 - BED[1], -lo[2]]
    meshes[key] = (mesh, name, center, shift)

xml = ['<?xml version="1.0" encoding="UTF-8"?>\n'
       '<model unit="millimeter" xml:lang="en-US" '
       'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
       '<metadata name="Application">%s</metadata>\n'
       '<metadata name="Title">OAK-D WiFi orange box - single colour</metadata>\n'
       '<resources>\n<basematerials id="1">\n' % m.APP]
xml.append('<base name="PETG orange" displaycolor="%sFF"/>\n' % ORANGE)
xml.append('</basematerials>\n')
ids = {}
oid = 2
for key, fn, name, center in PARTS:
    mesh, _, _, shift = meshes[key]
    m.mesh_xml(xml, oid, 0, mesh, shift)
    ids[key] = oid
    oid += 1
root = oid
xml.append('<object id="%d" type="model">\n<components>\n' % root)
for key, *_ in PARTS:
    xml.append('<component objectid="%d"/>\n' % ids[key])
xml.append('</components>\n</object>\n</resources>\n<build>\n')
xml.append('<item objectid="%d" transform="1 0 0 0 1 0 0 0 1 %s %s 0" printable="1"/>\n' % (root, m.num(BED[0]), m.num(BED[1])))
xml.append('</build>\n</model>\n')

ms = ['<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="%d">\n' % root]
ms.append('    <metadata key="name" value="OAK-D WiFi box orange (tray + lid)"/>\n')
ms.append('    <metadata key="extruder" value="1"/>\n')
for key, fn, name, center in PARTS:
    ms.append('    <part id="%d" subtype="normal_part">\n' % ids[key])
    ms.append('      <metadata key="name" value="%s"/>\n' % name)
    ms.append('      <metadata key="extruder" value="1"/>\n')
    ms.append('      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n')
    ms.append('    </part>\n')
ms.append('  </object>\n</config>\n')
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    z.writestr("[Content_Types].xml", m.CONTENT_TYPES)
    z.writestr("_rels/.rels", m.RELS)
    z.writestr("3D/3dmodel.model", "".join(xml))
    z.writestr("Metadata/model_settings.config", "".join(ms))
    z.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4))
print("wrote", OUT, os.path.getsize(OUT), "bytes")
print("cfg: filaments", cfg["filament_colour"], cfg["filament_type"], "prime", cfg["enable_prime_tower"],
      "brim", cfg["brim_type"], "walls", cfg["wall_loops"], "infill", cfg["sparse_infill_density"], cfg["sparse_infill_pattern"])
