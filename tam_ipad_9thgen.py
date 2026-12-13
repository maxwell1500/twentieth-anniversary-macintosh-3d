"""Apple Twentieth Anniversary Macintosh (1997) — Zero-Bezel iPad 9th Gen Holder (Bambu P2S Ready).

DOES NOT touch any existing .blend files.
Generates:
  - tam_ipad_9thgen.blend
  - stl/ipad_9thgen/*.stl (all watertight, manifold, verified <= 256 mm on Bambu P2S bed!)
  - TAM_iPad_9thGen_P2S.3mf (ready to open directly in Bambu Studio!)
  - ipad_9thgen_front.png & ipad_9thgen_rear_exploded.png (verification renders)

Exact Zero-Bezel Calibration for iPad 9th Gen (10.2" 4:3, running Mac OS 8.6!):
  - iPad 9th Gen outer body:      250.6 W x 174.1 H x 7.5 mm thick (landscape)
  - iPad 9th Gen lit screen area: 207.3 W x 155.5 H mm (2160x1620 @ 264 PPI)
  - TAM Scale: 82.6% of 1:1 (ratio 1 : 1.21 -> 346.1 W x 333.7 H body, ~362 mm standing!)
  - TAM Scooped Bezel Opening:    203.2 W x 152.0 H mm
      -> Overlaps lit pixel area by ~2.0 mm L/R and ~1.7 mm T/B -> ZERO tablet bezel visible!
  - Smart Hidden Splits for Bambu P2S (256x256x256 mm):
      * 4-Quadrant Body split horizontally at Z=151.0 mm (right along the real bezel-to-panel seam!)
        and vertically at X=0 -> ZERO horizontal seam across the screen bezel, iPad pocket, or CD door!
      * 2-Piece Curved Rear Retaining Cover (split at X=0, 4x M3 screws, internal spacer pads).
      * 2-Piece Flat-Printing Horseshoe Stand (split cleanly at X=0, interlocking center dowel/socket).
      * Precision rear-loading iPad pocket (252.0 x 175.5 x 9.0 mm) + right-side 90-deg Lightning
        cable channel exiting cleanly out the rear-bottom + acoustic vent slots for iPad speakers.

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_ipad_9thgen.py
"""
import os
import math
import struct
import zipfile
from xml.sax.saxutils import escape
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl", "ipad_9thgen")
OUT_3MF = os.path.join(HERE, "TAM_iPad_9thGen_P2S.3mf")
os.makedirs(STL_DIR, exist_ok=True)

def M(v):
    return v / 1000.0

def lin(hexs):
    h = hexs.lstrip('#')
    c = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in c)

# ---------------- scene reset ----------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'
sc.render.engine = 'CYCLES'
sc.cycles.samples = 64
sc.cycles.use_denoising = True
sc.view_settings.exposure = -0.10
sc.render.resolution_x, sc.render.resolution_y = 1200, 1000

# ---------------- materials ----------------
def mat(name, hexs, rough=0.45, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(hexs), 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat > 0.0:
        try:
            b.inputs["Coat Weight"].default_value = coat
        except KeyError:
            pass
    return m

M_BODY  = mat("tam_champagne", "#6E6354", rough=0.38, metal=0.28, coat=0.10)
M_STAND = mat("tam_stand",     "#7E7568", rough=0.28, metal=0.80)
M_COVER = mat("tam_rearcover", "#62584B", rough=0.42, metal=0.22)
M_LOGO  = mat("tam_apple",     "#E03A3E", rough=0.25, coat=0.4)
M_IPAD  = mat("ipad_dummy",    "#14161A", rough=0.20, metal=0.2, coat=0.5)
M_FLOOR = mat("floor",         "#C8C4BE", rough=0.88)

# ---------------- 82.6% scale TAM parameters (mm, upright body-local) ----------------
S         = 0.826
W_TOTAL   = 419.0 * S    # 346.09 mm
H_BODY    = 404.0 * S    # 333.70 mm
W_WING    =  70.0 * S    #  57.82 mm
W_CENTER  = W_TOTAL - 2.0 * W_WING   # 230.45 mm
HALF_W    = W_TOTAL * 0.5            # 173.05 mm
HALF_CW   = W_CENTER * 0.5           # 115.23 mm
TILT_DEG  = 6.5
Z_BOTTOM  = 35.0 * S     #  28.91 mm

# Screen bezel & iPad 9th Gen pocket dimensions (mm)
Z_LOWER_TOP = 184.0 * S   # 151.98 mm (horizontal split at Z=151.0 hides right in this seam!)
Z_BEZEL_TOP = 396.0 * S   # 327.10 mm
Z_LCD_BOT   = 198.0 * S   # 163.55 mm
Z_LCD_TOP   = 382.0 * S   # 315.53 mm  (LCD window H = 151.98 mm vs 155.5 mm lit -> ZERO bezel!)
X_LCD_HALF  = 123.0 * S   # 101.60 mm  (LCD window W = 203.20 mm vs 207.3 mm lit -> ZERO bezel!)
Z_LCD_MID   = 0.5 * (Z_LCD_BOT + Z_LCD_TOP)   # 239.54 mm

# iPad 9th Gen outer body: 250.6 x 174.1 x 7.5 mm -> precision pocket with +0.7 mm per-side clearance
IPAD_PK_W = 252.0
IPAD_PK_H = 175.5
IPAD_PK_D =   9.0   # 7.5 mm iPad + 1.5 mm depth for thin protective foam pad on rear cover
SPLIT_Z   = 151.0   # hides cleanly right along the lower-panel / bezel seam!

def y_front(x):
    u = max(-1.0, min(1.0, x / HALF_W))
    return (-13.0 * S) * (u * u)

def front_yaw_rad(x):
    u = max(-1.0, min(1.0, x / HALF_W))
    return math.atan((-26.0 * S) * u / HALF_W)

def thickness_at(x, z):
    u = max(-1.0, min(1.0, x / HALF_W))
    v = max(0.0, min(1.0, z / H_BODY))
    h_bell = math.cos(u * math.pi * 0.5) ** 1.35
    t_edge = (24.0 + 4.5 * math.sin(v * math.pi)) * S
    if v >= 0.88:
        tv = (v - 0.88) / 0.12
        belly_v = 0.14 + 0.86 * (0.5 * (1.0 + math.cos(tv * math.pi)))
    elif v <= 0.15:
        tv = v / 0.15
        belly_v = 0.48 + 0.52 * math.sin(tv * math.pi * 0.5)
    else:
        belly_v = 1.0 + 0.10 * math.sin(((v - 0.15) / 0.73) * math.pi)
    return t_edge + (56.0 * S) * belly_v * h_bell

def y_back(x, z):
    return y_front(x) + thickness_at(x, z)

# ---------------- helpers ----------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

C_PARTS = make_coll("Printable_iPad9thGen_TAM")

def finalize_mesh(name, bm, material, coll=C_PARTS, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(material)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    if smooth:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
        except Exception:
            for p in me.polygons: p.use_smooth = True
        obj.select_set(False)
    return obj

def bool_op(target, cutter, operation='DIFFERENCE', delete_cutter=True):
    md = target.modifiers.new("Bool", 'BOOLEAN')
    md.operation = operation
    md.solver = 'EXACT'
    md.object = cutter
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)
    target.select_set(False)
    if delete_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)

def make_box(size_mm, loc_mm, rot_deg=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=tuple(M(v) for v in loc_mm),
        rotation=tuple(math.radians(a) for a in rot_deg)
    )
    o = bpy.context.active_object
    o.scale = tuple(M(v) for v in size_mm)
    bpy.ops.object.transform_apply(scale=True)
    return o

def make_cyl(r_mm, h_mm, loc_mm, rot_deg=(0, 0, 0), segs=28):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=M(r_mm), depth=M(h_mm),
        location=tuple(M(v) for v in loc_mm),
        rotation=tuple(math.radians(a) for a in rot_deg),
        vertices=segs
    )
    return bpy.context.active_object

def make_curved_slab(name, x0, x1, z0, z1, front_fn, back_fn, material, nx=32, nz=28):
    bm = bmesh.new()
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    fv = [[bm.verts.new((M(x), M(front_fn(x, z)), M(z))) for x in xs] for z in zs]
    bv = [[bm.verts.new((M(x), M(back_fn(x, z)),  M(z))) for x in xs] for z in zs]
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((fv[j][i], fv[j+1][i], fv[j+1][i+1], fv[j][i+1]))
            bm.faces.new((bv[j][i], bv[j][i+1], bv[j+1][i+1], bv[j+1][i]))
    for i in range(nx):
        bm.faces.new((fv[0][i], fv[0][i+1], bv[0][i+1], bv[0][i]))
        bm.faces.new((fv[nz][i], bv[nz][i], bv[nz][i+1], fv[nz][i+1]))
    for j in range(nz):
        bm.faces.new((fv[j][0], bv[j][0], bv[j+1][0], fv[j+1][0]))
        bm.faces.new((fv[j][nx], fv[j+1][nx], bv[j+1][nx], bv[j][nx]))
    return finalize_mesh(name, bm, material, smooth=True)

# ==============================================================================
# 1. 4-QUADRANT ZERO-BEZEL iPad 9th Gen TAM BODY (split hidden at Z=151.0 & X=0!)
# ==============================================================================
print("Building 82.6% zero-bezel iPad 9th Gen TAM body...")
X_CD_HALF = 83.0 * S

def tam_front_sculpted(x, z):
    yf = y_front(x)
    if abs(x) > HALF_CW + 0.7:
        return yf - 1.4
    if abs(x) > HALF_CW - 0.6:
        return yf + 1.1
    if z < Z_LOWER_TOP - 0.6:
        if abs(abs(x) - X_CD_HALF) < 0.6:
            return yf + 1.3
        if abs(x) < X_CD_HALF - 0.6:
            zh = 166.0 * S
            if z > zh:
                t = max(0.0, min(1.0, (z - zh) / (Z_LOWER_TOP - 0.6 - zh)))
                return yf - 0.5 * math.sin(t * math.pi) + 2.0 * ((1.0 - t) ** 2.0)
            elif z > zh - 1.3:
                return yf + 2.0
            t = max(0.0, min(1.0, z / (zh - 1.3)))
            crown = -2.0 * (t ** 0.75) * (1.0 - 0.15 * t)
            if t > 0.90:
                u = (t - 0.90) / 0.10
                crown += 3.8 * (1.0 - math.sqrt(max(0.0, 1.0 - u*u)))
            return yf + crown
    return yf

body_full = make_curved_slab(
    "_Body_Full", -HALF_W, HALF_W, 0.0, H_BODY,
    front_fn=tam_front_sculpted,
    back_fn=lambda x, z: y_back(x, z),
    material=M_BODY, nx=64, nz=52
)

# 1a. Cut scooped zero-bezel screen window (203.2 x 152.0 mm inner opening -> hides 100% of iPad 9th Gen bezel!)
Y_IPAD_FRONT = 10.5
bm_sc = bmesh.new()
ox, oz0, oz1 = HALF_CW - 1.8, Z_LOWER_TOP + 1.8, Z_BEZEL_TOP - 1.8
ix, iz0, iz1 = X_LCD_HALF, Z_LCD_BOT, Z_LCD_TOP
r_front = [bm_sc.verts.new((M(x), M(-16.0), M(z))) for x, z in ((-ox, oz0), (ox, oz0), (ox, oz1), (-ox, oz1))]
r_outer = [bm_sc.verts.new((M(x), M(y_front(x)), M(z))) for x, z in ((-ox, oz0), (ox, oz0), (ox, oz1), (-ox, oz1))]
r_inner = [bm_sc.verts.new((M(x), M(Y_IPAD_FRONT), M(z))) for x, z in ((-ix, iz0), (ix, iz0), (ix, iz1), (-ix, iz1))]
r_back  = [bm_sc.verts.new((M(x), M(Y_IPAD_FRONT + 4.0), M(z))) for x, z in ((-ix, iz0), (ix, iz0), (ix, iz1), (-ix, iz1))]
for r0, r1 in ((r_front, r_outer), (r_outer, r_inner), (r_inner, r_back)):
    for i in range(4): j = (i + 1) % 4; bm_sc.faces.new((r0[i], r0[j], r1[j], r1[i]))
bm_sc.faces.new(list(reversed(r_front))); bm_sc.faces.new(r_back)
bool_op(body_full, finalize_mesh("_Scoop_Cutter", bm_sc, M_BODY, smooth=False))

# 1b. Cut precision rear-loading iPad 9th Gen pocket (252.0 W x 175.5 H mm, opening cleanly out the back!)
bool_op(body_full, make_box((IPAD_PK_W, 90.0, IPAD_PK_H), (0.0, Y_IPAD_FRONT + 45.0, Z_LCD_MID)))

# 1c. Right-side 90-deg Lightning cable channel (+X = +126..+143 mm) routing down to open rear-bottom cable exit!
bool_op(body_full, make_box((18.0, 32.0, 26.0), (IPAD_PK_W*0.5 + 8.0, Y_IPAD_FRONT + 20.0, Z_LCD_MID)))
bool_op(body_full, make_box((16.0, 28.0, 200.0), (IPAD_PK_W*0.5 + 7.5, Y_IPAD_FRONT + 22.0, 145.0)))
# Rear-bottom cable exit + iPad speaker acoustic vent channel (z = 36..58 mm)
bool_op(body_full, make_box((165.0, 70.0, 22.0), (55.0, 56.0, 47.0)))

# 1d. Lower hollow weight-saving cavity behind CD door (saves ~350g filament + space for USB-C/Lightning brick or mini speakers!)
bool_op(body_full, make_box((180.0, 44.0, 96.0), (0.0, 42.0, 94.0)))

# 1e. Front TAM tactile controls (scaled cleanly to 82.6%)
for rx, rz in ((-123.0*S, 148.0*S), (-123.0*S, 100.0*S), (-99.0*S, 100.0*S)):
    yaw = math.degrees(front_yaw_rad(rx))
    bool_op(body_full, make_box((3.6, 3.6, 29.0), (rx, y_front(rx)+0.5, rz), rot_deg=(0, 0, yaw)))
    bool_op(body_full, make_box((2.1, 2.8, 26.0), (rx, y_front(rx)+0.2, rz), rot_deg=(0, 0, yaw)), operation='UNION')
for bx in (-123.0*S, -99.0*S):
    bool_op(body_full, make_cyl(2.5, 2.8, (bx, y_front(bx)-0.4, 68.0*S), rot_deg=(90, 0, 0), segs=20), operation='UNION')
bool_op(body_full, make_cyl(3.0, 3.6, (-123.0*S, y_front(-123.0*S)+0.7, 36.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body_full, make_cyl(2.0, 4.0, (-123.0*S, y_front(-123.0*S)+0.7, 15.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body_full, make_cyl(1.7, 4.0, ( -99.0*S, y_front( -99.0*S)+0.7, 15.0*S), rot_deg=(90, 0, 0), segs=20))

#     CD door finger pull slot
bool_op(body_full, make_box((21.0, 4.5, 3.8), (46.0*S, y_front(46.0*S)+0.5, 82.0*S)))

#     Right strip eject button + 3-segment CD rocker
yaw_r = math.degrees(front_yaw_rad(100.0*S))
bool_op(body_full, make_box((8.0, 3.6, 22.0), (100.0*S, y_front(100.0*S)+0.5, 148.0*S), rot_deg=(0, 0, yaw_r)))
bool_op(body_full, make_box((6.4, 3.2, 19.8), (100.0*S, y_front(100.0*S)-0.1, 148.0*S), rot_deg=(0, 0, yaw_r)), operation='UNION')
yaw_c = math.degrees(front_yaw_rad(112.0*S))
bool_op(body_full, make_box((3.6, 3.6, 50.0), (112.0*S, y_front(112.0*S)+0.5, 90.0*S), rot_deg=(0, 0, yaw_c)))
for bz in (109.5*S, 90.0*S, 70.5*S):
    bool_op(body_full, make_box((2.1, 2.8, 14.2), (112.0*S, y_front(112.0*S)+0.2, bz), rot_deg=(0, 0, yaw_c)), operation='UNION')

#     Vertical right-edge floppy slot
bool_op(body_full, make_box((8.0, 3.4, 76.0), (HALF_W - 1.5, y_front(HALF_W) + 10.5, 110.0*S)))

# 1f. Bottom stanchion sockets (x = ±190*S = ±156.9 mm, 13.0 mm dia x 16 mm deep) for 2-piece Horseshoe Stand!
for sx in (-190.0*S, 190.0*S):
    bool_op(body_full, make_cyl(6.5, 28.0, (sx, y_front(sx) + 11.5, 10.0), segs=24))

# 1g. 4x M3 heat-set insert holes (4.6 mm dia) around the rear iPad window for the 2-piece Retaining Cover
COVER_HOLES = [(-132.0, 160.0), (132.0, 160.0), (-132.0, 318.0), (132.0, 318.0)]
for hx, hz in COVER_HOLES:
    hy = y_back(hx, hz)
    bool_op(body_full, make_cyl(2.3, 16.0, (hx, hy - 4.0, hz), rot_deg=(90, 0, 0), segs=20))

# Split body into 4 clean Bambu P2S quadrants at X=0 and Z=SPLIT_Z (151.0 mm, hidden in bezel seam!)
quads = {}
for nm, sx_s, sz_s in (("01a_iPad9_TopLeft", -1, 1), ("01b_iPad9_TopRight", 1, 1),
                       ("01c_iPad9_BotLeft", -1, -1), ("01d_iPad9_BotRight", 1, -1)):
    q = body_full.copy(); q.data = body_full.data.copy(); q.name = nm; C_PARTS.objects.link(q)
    bool_op(q, make_box((240.0, 160.0, 420.0), (-sx_s * 120.0, 30.0, 170.0)))
    z_cut = (SPLIT_Z - 120.0) if sz_s > 0 else (SPLIT_Z + 120.0)
    bool_op(q, make_box((420.0, 160.0, 240.0), (0.0, 30.0, z_cut)))
    quads[nm] = q
bpy.data.objects.remove(body_full, do_unlink=True)

# Vertical alignment dowels/sockets between Bottom & Top quadrants (at x=±145, ±105)
for sx, qb, qt in ((-145.0, quads["01c_iPad9_BotLeft"],  quads["01a_iPad9_TopLeft"]),
                   ( 145.0, quads["01d_iPad9_BotRight"], quads["01b_iPad9_TopRight"]),
                   (-105.0, quads["01c_iPad9_BotLeft"],  quads["01a_iPad9_TopLeft"]),
                   ( 105.0, quads["01d_iPad9_BotRight"], quads["01b_iPad9_TopRight"])):
    py = y_front(sx) + 14.0
    bool_op(qb, make_cyl(2.6, 12.0, (sx, py, SPLIT_Z + 2.0), segs=20), operation='UNION')
    bool_op(qt, make_cyl(2.9, 14.0, (sx, py, SPLIT_Z + 3.0), segs=20), operation='DIFFERENCE')

# Horizontal alignment dowels/sockets across X=0 seam
for pz, ql, qr in ((328.0, quads["01a_iPad9_TopLeft"], quads["01b_iPad9_TopRight"]),
                   (156.0, quads["01a_iPad9_TopLeft"], quads["01b_iPad9_TopRight"]),
                   ( 18.0, quads["01c_iPad9_BotLeft"], quads["01d_iPad9_BotRight"])):
    py = y_front(0.0) + 12.0 if pz != 156.0 else y_front(0.0) + 6.0
    bool_op(ql, make_cyl(2.4, 12.0, (2.0, py, pz), rot_deg=(0, 90, 0), segs=20), operation='UNION')
    bool_op(qr, make_cyl(2.7, 14.0, (3.0, py, pz), rot_deg=(0, 90, 0), segs=20), operation='DIFFERENCE')

# ==============================================================================
# 2. 2-PIECE CURVED REAR RETAINING COVER (140 x 176 mm per half, zero poke-through!)
# ==============================================================================
def build_rear_covers():
    cov_full = make_curved_slab(
        "_Cover_Full", -140.0, 140.0, 152.0, 326.0,
        front_fn=lambda x, z: y_back(x, z) - 0.5,
        back_fn=lambda x, z: y_back(x, z) + 5.0,
        material=M_COVER, nx=32, nz=20
    )
    # 2 internal iPad retaining pads carefully bounded INSIDE the curved cover so zero poke-through!
    for rx in (-68.0, 68.0):
        y_b_min = min(y_back(rx, Z_LCD_MID - 46.0), y_back(rx, Z_LCD_MID + 46.0))
        pad_d = (y_b_min - 1.5) - (Y_IPAD_FRONT + IPAD_PK_D)
        if pad_d > 2.0:
            cy = (Y_IPAD_FRONT + IPAD_PK_D) + pad_d * 0.5
            bool_op(cov_full, make_box((20.0, pad_d, 92.0), (rx, cy, Z_LCD_MID)), operation='UNION')

    for hx, hz in COVER_HOLES:
        hy = y_back(hx, hz)
        bool_op(cov_full, make_cyl(1.7, 22.0, (hx, hy + 2.0, hz), rot_deg=(90, 0, 0), segs=20))

    cL = cov_full.copy(); cL.data = cov_full.data.copy(); cL.name = "02a_iPad9_RearCover_Left";  C_PARTS.objects.link(cL)
    cR = cov_full.copy(); cR.data = cov_full.data.copy(); cR.name = "02b_iPad9_RearCover_Right"; C_PARTS.objects.link(cR)
    bpy.data.objects.remove(cov_full, do_unlink=True)
    bool_op(cL, make_box((200.0, 160.0, 260.0), ( 100.0, 50.0, 240.0)))
    bool_op(cR, make_box((200.0, 160.0, 260.0), (-100.0, 50.0, 240.0)))
    # Center alignment dowels between cover halves
    for pz in (175.0, 305.0):
        py = y_back(0.0, pz) + 2.2
        bool_op(cL, make_cyl(1.5, 10.0, (1.5, py, pz), rot_deg=(0, 90, 0), segs=18), operation='UNION')
        bool_op(cR, make_cyl(1.8, 11.0, (2.0, py, pz), rot_deg=(0, 90, 0), segs=18), operation='DIFFERENCE')
    return cL, cR

p_cov_L, p_cov_R = build_rear_covers()

# ==============================================================================
# 3. 2-PIECE FLAT-PRINTING HORSESHOE STAND (166 x 215 mm per half — just 1 center joint!)
# ==============================================================================
def build_twopiece_stand():
    pts_xy = [(-194.0*S, -34.0*S), (-193.0*S, -18.0*S), (-191.0*S, -2.0*S), (-188.0*S, 18.0*S), (-182.0*S, 42.0*S)]
    rx, ry, yc, n_arc = 182.0*S, 176.0*S, 42.0*S, 44
    for i in range(1, n_arc):
        ang = math.pi - (math.pi * i / n_arc)
        pts_xy.append((rx * math.cos(ang), yc + ry * math.sin(ang)))
    pts_xy += [(182.0*S, 42.0*S), (188.0*S, 18.0*S), (191.0*S, -2.0*S), (193.0*S, -18.0*S), (194.0*S, -34.0*S)]

    sec_pts = [(-0.85, 0.0), (0.85, 0.0), (1.0, 0.25), (0.92, 0.65), (0.65, 0.95),
               (0.0, 1.0), (-0.65, 0.95), (-0.92, 0.65), (-1.0, 0.25)]
    bm = bmesh.new(); rings = []; np = len(pts_xy)
    for idx, (px, py) in enumerate(pts_xy):
        if idx == 0: tx, ty = pts_xy[1][0]-px, pts_xy[1][1]-py
        elif idx == np-1: tx, ty = px-pts_xy[idx-1][0], py-pts_xy[idx-1][1]
        else: tx, ty = pts_xy[idx+1][0]-pts_xy[idx-1][0], pts_xy[idx+1][1]-pts_xy[idx-1][1]
        ln = math.hypot(tx, ty) or 1.0; tx, ty = tx/ln, ty/ln; nx, ny = -ty, tx
        hw, h = (4.2, 5.6) if idx in (0, np-1) else ((7.0, 8.8) if idx in (1, np-2) else (7.8, 10.6))
        rings.append([bm.verts.new((M(px + nx*su*hw), M(py + ny*su*hw), M(sv*h))) for su, sv in sec_pts])
    ns = len(sec_pts)
    for r in range(len(rings)-1):
        for i in range(ns): j = (i+1)%ns; bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    st_full = finalize_mesh("_Stand_Full", bm, M_STAND)

    T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')
    for side in (-1, 1):
        sx = side * 190.0 * S
        v_top = T_BODY @ Vector((M(sx), M(y_front(sx) + 11.5), M(13.0)))
        top_y, top_z = v_top.y * 1000.0, v_top.z * 1000.0
        bm_s = bmesh.new()
        levels = [(sx, 2.0, 4.0, 6.2, 9.0), (sx, top_y, top_z - 11.0, 6.0, 8.0),
                  (sx, top_y, top_z - 2.0, 6.15, 6.15), (sx, top_y, top_z + 10.0, 6.10, 6.10)]
        sr = [[bm_s.verts.new((M(lx+hw*math.cos(2*math.pi*k/16)), M(ly+hd*math.sin(2*math.pi*k/16)), M(lz)))
               for k in range(16)] for lx, ly, lz, hw, hd in levels]
        for r in range(len(sr)-1):
            for i in range(16): j = (i+1)%16; bm_s.faces.new((sr[r][i], sr[r][j], sr[r+1][j], sr[r+1][i]))
        bm_s.faces.new(list(reversed(sr[0]))); bm_s.faces.new(sr[-1])
        bool_op(st_full, finalize_mesh("_st_tmp", bm_s, M_STAND), operation='UNION')

    # Split cleanly into Left & Right halves at X=0 -> 166 x 215 mm each (fits flat on P2S bed!)
    sL = st_full.copy(); sL.data = st_full.data.copy(); sL.name = "03a_iPad9_Stand_Left";  C_PARTS.objects.link(sL)
    sR = st_full.copy(); sR.data = st_full.data.copy(); sR.name = "03b_iPad9_Stand_Right"; C_PARTS.objects.link(sR)
    bpy.data.objects.remove(st_full, do_unlink=True)
    bool_op(sL, make_box((220.0, 300.0, 100.0), ( 110.0, 80.0, 30.0)))
    bool_op(sR, make_box((220.0, 300.0, 100.0), (-110.0, 80.0, 30.0)))
    # Center rear-arc interlocking dowel/socket at (0, yc+ry, 5.2)
    jy = yc + ry
    bool_op(sL, make_cyl(2.6, 16.0, (2.5, jy, 5.2), rot_deg=(0, 90, 0), segs=20), operation='UNION')
    bool_op(sR, make_cyl(2.9, 18.0, (3.0, jy, 5.2), rot_deg=(0, 90, 0), segs=20), operation='DIFFERENCE')
    return sL, sR

p_st_L, p_st_R = build_twopiece_stand()

# ==============================================================================
# 4. SNAP-IN 3D APPLE LOGO (print 2x: front CD door + rear cover)
# ==============================================================================
def build_apple_insert():
    body_pts = [
        (0.00, 0.34), (-0.10, 0.38), (-0.22, 0.34), (-0.34, 0.20), (-0.38, 0.02),
        (-0.34, -0.18), (-0.24, -0.34), (-0.12, -0.44), (-0.04, -0.40), (0.04, -0.40),
        (0.12, -0.44), (0.24, -0.34), (0.34, -0.16), (0.26, -0.04), (0.24, 0.08),
        (0.32, 0.20), (0.22, 0.34), (0.10, 0.38),
    ]
    leaf_pts = [(0.02, 0.40), (0.06, 0.50), (0.16, 0.54), (0.14, 0.44), (0.06, 0.39)]
    bm = bmesh.new(); s, d = M(10.5), M(1.2)
    for poly in (body_pts, leaf_pts):
        vf = [bm.verts.new((px*s, py*s, d)) for px, py in poly]
        vb = [bm.verts.new((px*s, py*s, 0.0)) for px, py in poly]
        bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
        for i in range(len(poly)): j = (i+1)%len(poly); bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    return finalize_mesh("04_TAM_iPad9_AppleLogo", bm, M_LOGO, smooth=False)

p_logo = build_apple_insert()

# ==============================================================================
# EXPORT ALL 9 STLs + AUTOMATED MANIFOLD & P2S BED AUDIT + BAMBU STUDIO .3MF
# ==============================================================================
EXPORT_LIST = [
    (quads["01a_iPad9_TopLeft"],  "01a_iPad9_TopLeft (Champagne)",  90.0, 128.0, 128.0),
    (quads["01b_iPad9_TopRight"], "01b_iPad9_TopRight (Champagne)", 90.0, 350.0, 128.0),
    (quads["01c_iPad9_BotLeft"],  "01c_iPad9_BotLeft (Champagne)",  90.0, 128.0, 350.0),
    (quads["01d_iPad9_BotRight"], "01d_iPad9_BotRight (Champagne)", 90.0, 350.0, 350.0),
    (p_cov_L,                     "02a_iPad9_RearCover_Left",       90.0, 580.0, 128.0),
    (p_cov_R,                     "02b_iPad9_RearCover_Right",      90.0, 760.0, 128.0),
    (p_st_L,                      "03a_iPad9_Stand_Left (Flat)",     0.0, 580.0, 360.0),
    (p_st_R,                      "03b_iPad9_Stand_Right (Flat)",    0.0, 780.0, 360.0),
    (p_logo,                      "04_TAM_iPad9_AppleLogo (2x)",     0.0, 680.0, 260.0),
]

print("\n=== BAMBU P2S (256x256x256 mm) iPad 9th Gen TAM AUDIT ===")
exported_stls = []
for obj, label, rx_deg, ox, oy in EXPORT_LIST:
    bm_chk = bmesh.new(); bm_chk.from_mesh(obj.data)
    non_man = sum(1 for e in bm_chk.edges if not e.is_manifold)
    bm_chk.free()

    tmp = obj.copy(); tmp.data = obj.data.copy()
    sc.collection.objects.link(tmp)
    if rx_deg != 0.0:
        tmp.matrix_world = Matrix.Rotation(math.radians(rx_deg), 4, 'X') @ tmp.matrix_world
    bpy.context.view_layer.update()

    pts = [tmp.matrix_world @ v.co for v in tmp.data.vertices]
    xs = [p.x*1000 for p in pts]; ys = [p.y*1000 for p in pts]; zs = [p.z*1000 for p in pts]
    wx, wy, wz = max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)
    cx, cy, zmin = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), min(zs)
    tmp.matrix_world = Matrix.Translation((M(-cx), M(-cy), M(-zmin))) @ tmp.matrix_world
    bpy.context.view_layer.update()

    stl_path = os.path.join(STL_DIR, f"{obj.name}.stl")
    bpy.ops.object.select_all(action='DESELECT')
    tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
    bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1000.0)
    exported_stls.append((stl_path, label, ox, oy))

    fits = (wx <= 256.0 and wy <= 256.0 and wz <= 256.0)
    status = "OK" if (fits and non_man == 0) else f"CHECK (fits={fits}, non_manifold={non_man})"
    print(f"  {obj.name:28s} | {wx:6.1f} x {wy:6.1f} x {wz:5.1f} mm | non_manifold={non_man:2d} | {status}")
    bpy.data.objects.remove(tmp, do_unlink=True)

# Package into Bambu Studio .3mf (verified Microsoft 3MF namespace!)
def read_binary_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]
        v_map, verts, tris = {}, [], []
        for _ in range(count):
            data = struct.unpack("<12fH", f.read(50))
            ti = []
            for k in range(3):
                key = (round(data[3+k*3], 4), round(data[4+k*3], 4), round(data[5+k*3], 4))
                idx = v_map.get(key)
                if idx is None: idx = len(verts); v_map[key] = idx; verts.append(key)
                ti.append(idx)
            if ti[0] != ti[1] and ti[1] != ti[2] and ti[2] != ti[0]:
                tris.append(tuple(ti))
    return verts, tris

objs_xml, items_xml = [], []
for oid, (stl_path, label, ox, oy) in enumerate(exported_stls, start=1):
    verts, tris = read_binary_stl(stl_path)
    vl = [f'          <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in verts]
    tl = [f'          <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris]
    objs_xml.append(f'    <object id="{oid}" name="{escape(label)}" type="model">\n      <mesh>\n        <vertices>\n'
                    + "\n".join(vl) + '\n        </vertices>\n        <triangles>\n'
                    + "\n".join(tl) + '\n        </triangles>\n      </mesh>\n    </object>')
    items_xml.append(f'    <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {ox:.3f} {oy:.3f} 0"/>')

model_xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             '  <metadata name="Title">Apple TAM Zero-Bezel iPad 9th Gen Holder (Bambu P2S)</metadata>\n'
             '  <resources>\n' + "\n".join(objs_xml) + '\n  </resources>\n'
             '  <build>\n' + "\n".join(items_xml) + '\n  </build>\n</model>\n')
ct_xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
          '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
          '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n')
rels_xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            '  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
with zipfile.ZipFile(OUT_3MF, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    zf.writestr("[Content_Types].xml", ct_xml)
    zf.writestr("_rels/.rels", rels_xml)
    zf.writestr("3D/3dmodel.model", model_xml)
print(f"Wrote {OUT_3MF} ({os.path.getsize(OUT_3MF)/1024:.1f} KB)")

out_blend = os.path.join(HERE, "tam_ipad_9thgen.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

# ==============================================================================
# RENDER FRONT & REAR-LOADING EXPLODED VIEWS (with dummy 250.6x174.1x7.5 mm iPad 9th Gen!)
# ==============================================================================
T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')
for q in quads.values(): q.matrix_world = T_BODY @ q.matrix_world
p_cov_L.matrix_world = T_BODY @ p_cov_L.matrix_world
p_cov_R.matrix_world = T_BODY @ p_cov_R.matrix_world
p_logo.matrix_world  = T_BODY @ Matrix.Translation((0.0, M(-2.2), M(82.0*S))) @ Matrix.Rotation(math.radians(90.0), 4, 'X')

ipad_dummy = make_box((250.6, 7.5, 174.1), (0.0, Y_IPAD_FRONT + 4.0, Z_LCD_MID))
ipad_dummy.name = "_Visual_iPad_9thGen_Dummy"
ipad_dummy.data.materials.append(M_IPAD)
ipad_dummy.matrix_world = T_BODY @ ipad_dummy.matrix_world

bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object; fl.name = "Studio_Floor"; fl.data.materials.append(M_FLOOR)
w = bpy.data.worlds.new("StudioWorld"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0); bg.inputs["Strength"].default_value = 0.45

aim = bpy.data.objects.new("Light_Aim", None); aim.location = (0.0, M(25.0), M(180.0)); sc.collection.objects.link(aim)
for nm, loc, en, sz in (("Key", (-0.7, -1.2, 1.2), 95, 0.8), ("Fill", (1.1, -0.7, 0.8), 50, 0.9), ("Rim", (0.2, 1.2, 1.1), 70, 0.8)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO'); con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

def render_view(name, loc_mm, tgt_mm, lens=55):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd); cam.location = tuple(M(v) for v in loc_mm)
    tgt = bpy.data.objects.new(name + "_tgt", None); tgt.location = tuple(M(v) for v in tgt_mm)
    con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    sc.collection.objects.link(cam); sc.collection.objects.link(tgt); sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"ipad_9thgen_{name}.png")
    bpy.ops.render.render(write_still=True)

render_view("front", (440, -880, 330), (0, 25, 180), lens=55)

# Rear-loading exploded view showing iPad 9th Gen sliding into rear pocket + 2-piece cover!
ipad_dummy.matrix_world = Matrix.Translation((0.0, M(80.0), 0.0)) @ ipad_dummy.matrix_world
p_cov_L.matrix_world    = Matrix.Translation((M(-12.0), M(175.0), 0.0)) @ p_cov_L.matrix_world
p_cov_R.matrix_world    = Matrix.Translation((M( 12.0), M(175.0), 0.0)) @ p_cov_R.matrix_world
render_view("rear_exploded", (460, 880, 360), (0, 80, 185), lens=50)
print("iPad 9th Gen TAM COMPLETE")
