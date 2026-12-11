"""Package all 9 verified subwoofer STLs into a single Bambu Studio-ready .3mf file.

Reads binary STLs from stl/subwoofer/ and writes TAM_Bose_Subwoofer_P2S.3mf
with unit="millimeter", named components, and non-overlapping plate positions
ready to open directly in Bambu Studio.
"""
import os
import struct
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl", "subwoofer")
OUT_3MF = os.path.join(HERE, "TAM_Bose_Subwoofer_P2S.3mf")

# (filename, display_name, offset_x_mm, offset_y_mm) — spaced into logical P2S plate groups!
PARTS = [
    # Plate 1: Main Champagne Body (centered at 128, 128 on P2S bed)
    ("02_Sub_Main_Body.stl",       "02_Sub_Main_Body (Champagne)",       128.0, 128.0),
    # Plate 2: Dark Collar + Top Disc + Base Plinth (offset cleanly to right)
    ("01_Sub_Base_Plinth.stl",     "01_Sub_Base_Plinth (Dark)",          410.0, 128.0),
    ("03_Sub_Upper_Collar.stl",    "03_Sub_Upper_Collar (Dark)",         680.0, 128.0),
    ("04_Sub_Top_Disc.stl",        "04_Sub_Top_Disc (Dark)",             680.0, 290.0),
    # Plate 3: Interchangeable Baffles (pick 5.25" or 4")
    ("05a_Baffle_5_25in.stl",      "05a_Baffle_5_25in (Black)",          128.0, 420.0),
    ("05b_Baffle_4in.stl",         "05b_Baffle_4in (Black)",             410.0, 420.0),
    # Plate 4: Interchangeable Rear Plates + Apple Logo
    ("06a_Rear_Plate_Passive.stl", "06a_Rear_Plate_Passive (Dark)",      650.0, 410.0),
    ("06b_Rear_Plate_Active.stl",  "06b_Rear_Plate_Active (Dark)",       740.0, 410.0),
    ("07_Logo_Apple_Insert.stl",   "07_Logo_Apple_Insert (Accent)",      695.0, 470.0),
]

def read_binary_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]
        v_map = {}
        verts = []
        tris = []
        for _ in range(count):
            data = struct.unpack("<12fH", f.read(50))
            t_idx = []
            for k in range(3):
                vx, vy, vz = data[3 + k*3], data[4 + k*3], data[5 + k*3]
                key = (round(vx, 4), round(vy, 4), round(vz, 4))
                idx = v_map.get(key)
                if idx is None:
                    idx = len(verts)
                    v_map[key] = idx
                    verts.append(key)
                t_idx.append(idx)
            if t_idx[0] != t_idx[1] and t_idx[1] != t_idx[2] and t_idx[2] != t_idx[0]:
                tris.append(tuple(t_idx))
    return verts, tris

obj_xml_blocks = []
item_xml_blocks = []

for oid, (fname, label, ox, oy) in enumerate(PARTS, start=1):
    stl_path = os.path.join(STL_DIR, fname)
    verts, tris = read_binary_stl(stl_path)
    v_lines = [f'          <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in verts]
    t_lines = [f'          <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris]
    obj_xml_blocks.append(
        f'    <object id="{oid}" name="{escape(label)}" type="model">\n'
        f'      <mesh>\n'
        f'        <vertices>\n' + "\n".join(v_lines) + '\n        </vertices>\n'
        f'        <triangles>\n' + "\n".join(t_lines) + '\n        </triangles>\n'
        f'      </mesh>\n'
        f'    </object>'
    )
    # 3MF transform matrix (3x4 row-major: identity rotation + translation ox, oy, 0)
    item_xml_blocks.append(
        f'    <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {ox:.3f} {oy:.3f} 0"/>'
    )
    print(f"Packed {fname:28s} -> {len(verts):6d} verts, {len(tris):6d} tris")

model_xml = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<model unit="millimeter" xml:lang="en-US" '
    'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
    '  <metadata name="Title">Apple TAM Bose Acoustimass Subwoofer (Bambu P2S Kit)</metadata>\n'
    '  <resources>\n' + "\n".join(obj_xml_blocks) + '\n  </resources>\n'
    '  <build>\n' + "\n".join(item_xml_blocks) + '\n  </build>\n'
    '</model>\n'
)

content_types_xml = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
    '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
    '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
    '</Types>\n'
)

rels_xml = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
    '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
    'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
    '</Relationships>\n'
)

with zipfile.ZipFile(OUT_3MF, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    zf.writestr("[Content_Types].xml", content_types_xml)
    zf.writestr("_rels/.rels", rels_xml)
    zf.writestr("3D/3dmodel.model", model_xml)

size_mb = os.path.getsize(OUT_3MF) / (1024 * 1024)
print(f"\nWrote {OUT_3MF} ({size_mb:.2f} MB)")
