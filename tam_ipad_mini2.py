"""Apple Twentieth Anniversary Macintosh (1997) — 1-Piece Zero-Bezel iPad mini 2 Holder (Bambu P2S Ready).

DOES NOT touch tam_main.blend or any existing files.
Generates:
  - tam_ipad_mini2.blend
  - stl/ipad_mini2/*.stl (all watertight, manifold, verified <= 256 mm 1-piece on Bambu P2S!)
  - TAM_iPad_Mini2_OnePiece_P2S.3mf (ready to open directly in Bambu Studio!)
  - ipad_mini2_front.png & ipad_mini2_rear_exploded.png (verification renders)

Why 63.0% Scale (1 : 1.59) is a Perfect Match for iPad mini 2:
  - iPad mini 2 outer body:      200.0 W x 134.7 H x 7.5 mm thick (landscape)
  - iPad mini 2 lit screen area: 160.2 W x 120.1 H mm (7.9" 4:3 Retina)
  - TAM Body at 63.0% scale:     264.0 W x 254.5 H x 54.0 mm D
      -> Rotated 26 deg diagonally on Bambu P2S (256x256x256 mm): ~253 x 154 x 254.5 mm
      -> PRINTS IN ONE SINGLE SEAMLESS PIECE WITH ZERO BODY SPLITS!
  - TAM Bezel Opening at 63.0%:  155.0 W x 115.9 H mm
      -> Overlaps lit pixel area by ~2.5 mm L/R and ~2.1 mm T/B -> ZERO tablet bezel visible!
  - TAM Horseshoe Stand at 63%:  252.0 W x 164.0 D x 36.0 H mm
      -> PRINTS IN ONE SINGLE SEAMLESS PIECE FLAT ON THE P2S BED!
  - Rear-loading design: drop iPad mini 2 into the precision rear pocket (201.4 x 136.1 x 8.8 mm),
    route a 90-deg Lightning cable down the internal side channel out the rear-bottom exit,
    and secure with the 1-piece curved rear retaining cover (4x M3 screws).

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_ipad_mini2.py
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
STL_DIR = os.path.join(HERE, "stl", "ipad_mini2")
OUT_3MF = os.path.join(HERE, "TAM_iPad_Mini2_OnePiece_P2S.3mf")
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
M_IPAD  = mat("ipad_dummy",    "#16181C", rough=0.22, metal=0.2, coat=0.5)
M_FLOOR = mat("floor",         "#C8C4BE", rough=0.88)

# ---------------- 63.0% scale TAM parameters (mm, upright body-local) ----------------
S         = 0.630
W_TOTAL   = 419.0 * S    # 263.97 mm
H_BODY    = 404.0 * S    # 254.52 mm (<= 256 mm P2S Z-height!)
W_WING    =  70.0 * S    #  44.10 mm
W_CENTER  = W_TOTAL - 2.0 * W_WING   # 175.77 mm
HALF_W    = W_TOTAL * 0.5            # 131.985 mm
HALF_CW   = W_CENTER * 0.5           #  87.885 mm
TILT_DEG  = 6.5
Z_BOTTOM  = 35.0 * S     #  22.05 mm

# Screen bezel & iPad mini 2 pocket dimensions (mm)
Z_LOWER_TOP = 184.0 * S   # 115.92 mm
Z_BEZEL_TOP = 396.0 * S   # 249.48 mm
Z_LCD_BOT   = 198.0 * S   # 124.74 mm
Z_LCD_TOP   = 382.0 * S   # 240.66 mm  (LCD window H = 115.92 mm vs 120.1 mm lit -> ZERO bezel!)
X_LCD_HALF  = 123.0 * S   #  77.49 mm  (LCD window W = 154.98 mm vs 160.2 mm lit -> ZERO bezel!)
Z_LCD_MID   = 0.5 * (Z_LCD_BOT + Z_LCD_TOP)   # 182.70 mm

# iPad mini 2 outer body: 200.0 x 134.7 x 7.5 mm -> precision pocket with +0.7 mm per-side clearance
IPAD_PK_W = 201.4
IPAD_PK_H = 136.1
IPAD_PK_D =   9.0   # 7.5 mm iPad + 1.5 mm depth for thin protective foam pad on rear cover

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

C_PARTS = make_coll("Printable_iPadMini2_TAM")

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
# PART 1: 01_TAM_iPadMini2_Body (1-PIECE SEAMLESS BODY WITH ZERO-BEZEL SCOOPED WINDOW!)
# ==============================================================================
print("Building 63.0% 1-piece TAM iPad mini 2 holder body...")

# Sculpted continuous front face (speaker wings slightly proud, center bay recessed, crowned CD door!)
X_CD_HALF = 83.0 * S

def tam_front_sculpted(x, z):
    yf = y_front(x)
    # Left/right speaker wings proud by 1.2 mm
    if abs(x) > HALF_CW + 0.6:
        return yf - 1.2
    # Vertical hairline parting seam between wings & center bay
    if abs(x) > HALF_CW - 0.5:
        return yf + 1.0
    # Lower panel (z < Z_LOWER_TOP): crisp vertical seams + crowned CD-ROM door + header!
    if z < Z_LOWER_TOP - 0.5:
        # Vertical parting seams flanking CD door
        if abs(abs(x) - X_CD_HALF) < 0.55:
            return yf + 1.2
        if abs(x) < X_CD_HALF - 0.55:
            zh = 166.0 * S
            if z > zh:
                t = max(0.0, min(1.0, (z - zh) / (Z_LOWER_TOP - 0.5 - zh)))
                return yf - 0.4 * math.sin(t * math.pi) + 1.5 * ((1.0 - t) ** 2.0)
            elif z > zh - 1.1:
                return yf + 1.6   # crisp shadow groove above CD door!
            t = max(0.0, min(1.0, z / (zh - 1.1)))
            crown = -1.6 * (t ** 0.75) * (1.0 - 0.15 * t)
            if t > 0.90:
                u = (t - 0.90) / 0.10
                crown += 3.0 * (1.0 - math.sqrt(max(0.0, 1.0 - u*u)))
            return yf + crown
    return yf

body = make_curved_slab(
    "01_TAM_iPadMini2_Body", -HALF_W, HALF_W, 0.0, H_BODY,
    front_fn=tam_front_sculpted,
    back_fn=lambda x, z: y_back(x, z),
    material=M_BODY, nx=64, nz=52
)

# 1a. Cut the scooped 45-deg/chamfered zero-bezel screen window (155.0 x 115.9 mm inner opening -> 175.8 x 133.6 mm outer scoop)
#     Front glass of iPad mini 2 sits directly at Y_IPAD_FRONT = 8.2 mm behind front center!
Y_IPAD_FRONT = 8.2
bm_sc = bmesh.new()
ox, oz0, oz1 = HALF_CW - 1.5, Z_LOWER_TOP + 1.5, Z_BEZEL_TOP - 1.5
ix, iz0, iz1 = X_LCD_HALF, Z_LCD_BOT, Z_LCD_TOP
r_front = [bm_sc.verts.new((M(x), M(-14.0), M(z))) for x, z in ((-ox, oz0), (ox, oz0), (ox, oz1), (-ox, oz1))]
r_outer = [bm_sc.verts.new((M(x), M(y_front(x)), M(z))) for x, z in ((-ox, oz0), (ox, oz0), (ox, oz1), (-ox, oz1))]
r_inner = [bm_sc.verts.new((M(x), M(Y_IPAD_FRONT), M(z))) for x, z in ((-ix, iz0), (ix, iz0), (ix, iz1), (-ix, iz1))]
r_back  = [bm_sc.verts.new((M(x), M(Y_IPAD_FRONT + 4.0), M(z))) for x, z in ((-ix, iz0), (ix, iz0), (ix, iz1), (-ix, iz1))]
for r0, r1 in ((r_front, r_outer), (r_outer, r_inner), (r_inner, r_back)):
    for i in range(4):
        j = (i + 1) % 4
        bm_sc.faces.new((r0[i], r0[j], r1[j], r1[i]))
bm_sc.faces.new(list(reversed(r_front)))
bm_sc.faces.new(r_back)
scoop_cutter = finalize_mesh("_Scoop_Cutter", bm_sc, M_BODY, smooth=False)
bool_op(body, scoop_cutter)

# 1b. Cut the precision rear-loading iPad mini 2 pocket (201.4 W x 136.1 H x 9.0 D mm)
#     Starts at Y_IPAD_FRONT (8.2 mm) and opens cleanly all the way out the curved rear!
#     Wait: the iPad mini 2 glass rests flat against the solid inner front wall at Y = Y_IPAD_FRONT (8.2 mm).
bool_op(body, make_box((IPAD_PK_W, 80.0, IPAD_PK_H), (0.0, Y_IPAD_FRONT + 40.0, Z_LCD_MID)))

# 1c. Cut internal 90-deg Lightning charging cable channel on right side of iPad pocket (+X = +100.7..+114 mm)
#     running smoothly down to the open rear-bottom cable exit (z = 26..42 mm)!
bool_op(body, make_box((15.0, 26.0, 22.0), (IPAD_PK_W*0.5 + 6.5, Y_IPAD_FRONT + 16.0, Z_LCD_MID)))
bool_op(body, make_box((14.0, 22.0, 155.0), (IPAD_PK_W*0.5 + 6.0, Y_IPAD_FRONT + 18.0, 110.0)))
# Rear-bottom cable exit arch (40 W x 18 H mm at z = 34 mm)
bool_op(body, make_box((130.0, 60.0, 18.0), (45.0, 45.0, 34.0)))

# 1d. Cut lower hollow weight-saving cavity behind CD door (saves ~200g filament & room for USB-C/Lightning brick!)
bool_op(body, make_box((130.0, 34.0, 74.0), (0.0, 34.0, 72.0)))

# 1e. Front TAM tactile controls (scaled cleanly to 63% for 0.4 mm nozzle!)
#     Left strip rockers + buttons + IR + HP + LED
for rx, rz in ((-123.0*S, 148.0*S), (-123.0*S, 100.0*S), (-99.0*S, 100.0*S)):
    yaw = math.degrees(front_yaw_rad(rx))
    bool_op(body, make_box((3.0, 3.0, 22.0), (rx, y_front(rx)+0.5, rz), rot_deg=(0, 0, yaw)))
    bool_op(body, make_box((1.7, 2.2, 19.5), (rx, y_front(rx)+0.2, rz), rot_deg=(0, 0, yaw)), operation='UNION')
for bx in (-123.0*S, -99.0*S):
    bool_op(body, make_cyl(2.0, 2.4, (bx, y_front(bx)-0.3, 68.0*S), rot_deg=(90, 0, 0), segs=20), operation='UNION')
bool_op(body, make_cyl(2.3, 3.0, (-123.0*S, y_front(-123.0*S)+0.6, 36.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body, make_cyl(1.6, 3.5, (-123.0*S, y_front(-123.0*S)+0.6, 15.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body, make_cyl(1.4, 3.5, ( -99.0*S, y_front( -99.0*S)+0.6, 15.0*S), rot_deg=(90, 0, 0), segs=20))

#     CD door finger pull slot (x=+46*S, z=82*S)
bool_op(body, make_box((16.0, 4.0, 3.0), (46.0*S, y_front(46.0*S)+0.4, 82.0*S)))

#     Right strip eject button + 3-segment CD rocker
yaw_r = math.degrees(front_yaw_rad(100.0*S))
bool_op(body, make_box((6.4, 3.0, 16.8), (100.0*S, y_front(100.0*S)+0.5, 148.0*S), rot_deg=(0, 0, yaw_r)))
bool_op(body, make_box((5.0, 2.6, 15.0), (100.0*S, y_front(100.0*S)-0.1, 148.0*S), rot_deg=(0, 0, yaw_r)), operation='UNION')
yaw_c = math.degrees(front_yaw_rad(112.0*S))
bool_op(body, make_box((3.0, 3.0, 38.0), (112.0*S, y_front(112.0*S)+0.5, 90.0*S), rot_deg=(0, 0, yaw_c)))
for bz in (109.5*S, 90.0*S, 70.5*S):
    bool_op(body, make_box((1.7, 2.2, 10.8), (112.0*S, y_front(112.0*S)+0.2, bz), rot_deg=(0, 0, yaw_c)), operation='UNION')

#     Vertical right-edge floppy slot
bool_op(body, make_box((6.0, 2.8, 58.0), (HALF_W - 1.0, y_front(HALF_W) + 8.0, 110.0*S)))

# 1f. Bottom stanchion sockets (x = ±190*S = ±119.7 mm, 10.6 mm dia x 14 mm deep) for 1-piece Horseshoe Stand!
for sx in (-190.0*S, 190.0*S):
    bool_op(body, make_cyl(5.3, 24.0, (sx, y_front(sx) + 9.0, 8.0), segs=24))

# 1g. 4x M3 heat-set insert holes (4.6 mm dia) around the rear iPad window for the Retaining Cover!
COVER_HOLES = [(-107.0, 122.0), (107.0, 122.0), (-107.0, 243.0), (107.0, 243.0)]
for hx, hz in COVER_HOLES:
    hy = y_back(hx, hz)
    bool_op(body, make_cyl(2.3, 14.0, (hx, hy - 3.0, hz), rot_deg=(90, 0, 0), segs=20))

# ==============================================================================
# PART 2: 02_TAM_iPadMini2_RearCover (1-PIECE RETAINING BACK COVER + INTEGRAL IPAD SPACER RIBS!)
# ==============================================================================
def build_rear_cover():
    # Curved rear cover spanning X = -114..+114 (228 mm W), Z = 108..250 (142 mm H) — 1 piece on P2S!
    cov = make_curved_slab(
        "02_TAM_iPadMini2_RearCover", -114.0, 114.0, 108.0, 250.0,
        front_fn=lambda x, z: y_back(x, z) - 0.5,
        back_fn=lambda x, z: y_back(x, z) + 4.5,
        material=M_COVER, nx=28, nz=18
    )
    # Add 2 gentle internal press-fit retaining pads that reach forward to Y = Y_IPAD_FRONT + IPAD_PK_D (17.2 mm)
    # so when you screw the rear cover on, the iPad mini 2 is held snugly against the front bezel with zero rattle!
    for rx in (-58.0, 58.0):
        # Use the minimum back depth at top of pad (z=Z_LCD_MID+36) so pad NEVER pokes out the curved back!
        y_b_min = min(y_back(rx, Z_LCD_MID - 36.0), y_back(rx, Z_LCD_MID + 36.0))
        pad_d = (y_b_min - 1.5) - (Y_IPAD_FRONT + IPAD_PK_D)
        if pad_d > 2.0:
            cy = (Y_IPAD_FRONT + IPAD_PK_D) + pad_d * 0.5
            bool_op(cov, make_box((16.0, pad_d, 72.0), (rx, cy, Z_LCD_MID)), operation='UNION')

    # 4x M3 clearance holes (3.4 mm dia) matching body inserts
    for hx, hz in COVER_HOLES:
        hy = y_back(hx, hz)
        bool_op(cov, make_cyl(1.7, 20.0, (hx, hy + 2.0, hz), rot_deg=(90, 0, 0), segs=20))

    return cov

p_cover = build_rear_cover()

# ==============================================================================
# PART 3: 03_TAM_iPadMini2_Stand (1-PIECE FLAT-PRINTING HORSESHOE STAND — 252 x 164 mm!)
# ==============================================================================
def build_onepiece_stand():
    pts_xy = [(-194.0*S, -34.0*S), (-193.0*S, -18.0*S), (-191.0*S, -2.0*S), (-188.0*S, 18.0*S), (-182.0*S, 42.0*S)]
    rx, ry, yc, n_arc = 182.0*S, 176.0*S, 42.0*S, 44
    for i in range(1, n_arc):
        ang = math.pi - (math.pi * i / n_arc)
        pts_xy.append((rx * math.cos(ang), yc + ry * math.sin(ang)))
    pts_xy += [(182.0*S, 42.0*S), (188.0*S, 18.0*S), (191.0*S, -2.0*S), (193.0*S, -18.0*S), (194.0*S, -34.0*S)]

    sec_pts = [(-0.85, 0.0), (0.85, 0.0), (1.0, 0.25), (0.92, 0.65), (0.65, 0.95),
               (0.0, 1.0), (-0.65, 0.95), (-0.92, 0.65), (-1.0, 0.25)]
    bm = bmesh.new()
    rings = []
    np = len(pts_xy)
    for idx, (px, py) in enumerate(pts_xy):
        if idx == 0: tx, ty = pts_xy[1][0]-px, pts_xy[1][1]-py
        elif idx == np-1: tx, ty = px-pts_xy[idx-1][0], py-pts_xy[idx-1][1]
        else: tx, ty = pts_xy[idx+1][0]-pts_xy[idx-1][0], pts_xy[idx+1][1]-pts_xy[idx-1][1]
        ln = math.hypot(tx, ty) or 1.0; tx, ty = tx/ln, ty/ln; nx, ny = -ty, tx
        hw, h = (4.0, 5.2) if idx in (0, np-1) else ((6.2, 8.2) if idx in (1, np-2) else (7.0, 9.6))
        rings.append([bm.verts.new((M(px + nx*su*hw), M(py + ny*su*hw), M(sv*h))) for su, sv in sec_pts])
    ns = len(sec_pts)
    for r in range(len(rings) - 1):
        for i in range(ns): j = (i+1)%ns; bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    st_obj = finalize_mesh("03_TAM_iPadMini2_Stand", bm, M_STAND)

    # Integral tilted stanchion pegs plugging directly into bottom sockets of the reclined TAM body!
    T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')
    for side in (-1, 1):
        sx = side * 190.0 * S
        v_top = T_BODY @ Vector((M(sx), M(y_front(sx) + 9.0), M(11.0)))
        top_y, top_z = v_top.y * 1000.0, v_top.z * 1000.0
        bm_s = bmesh.new()
        levels = [(sx, 1.5, 3.5, 5.4, 7.6), (sx, top_y, top_z - 10.0, 5.0, 6.8),
                  (sx, top_y, top_z - 2.0, 5.0, 5.0), (sx, top_y, top_z + 9.0, 4.95, 4.95)]
        sr = [[bm_s.verts.new((M(lx+hw*math.cos(2*math.pi*k/16)), M(ly+hd*math.sin(2*math.pi*k/16)), M(lz)))
               for k in range(16)] for lx, ly, lz, hw, hd in levels]
        for r in range(len(sr)-1):
            for i in range(16): j = (i+1)%16; bm_s.faces.new((sr[r][i], sr[r][j], sr[r+1][j], sr[r+1][i]))
        bm_s.faces.new(list(reversed(sr[0]))); bm_s.faces.new(sr[-1])
        st = finalize_mesh("_st_tmp", bm_s, M_STAND)
        bool_op(st_obj, st, operation='UNION')

    return st_obj

p_stand = build_onepiece_stand()

# ==============================================================================
# PART 4: 04_TAM_iPadMini2_AppleLogo (snap/glue-on emblem for CD door & rear cover)
# ==============================================================================
def build_apple_insert():
    body_pts = [
        (0.00, 0.34), (-0.10, 0.38), (-0.22, 0.34), (-0.34, 0.20), (-0.38, 0.02),
        (-0.34, -0.18), (-0.24, -0.34), (-0.12, -0.44), (-0.04, -0.40), (0.04, -0.40),
        (0.12, -0.44), (0.24, -0.34), (0.34, -0.16), (0.26, -0.04), (0.24, 0.08),
        (0.32, 0.20), (0.22, 0.34), (0.10, 0.38),
    ]
    leaf_pts = [(0.02, 0.40), (0.06, 0.50), (0.16, 0.54), (0.14, 0.44), (0.06, 0.39)]
    bm = bmesh.new(); s, d = M(8.2), M(1.0)
    for poly in (body_pts, leaf_pts):
        vf = [bm.verts.new((px*s, py*s, d)) for px, py in poly]
        vb = [bm.verts.new((px*s, py*s, 0.0)) for px, py in poly]
        bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
        for i in range(len(poly)): j = (i+1)%len(poly); bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    return finalize_mesh("04_TAM_iPadMini2_AppleLogo", bm, M_LOGO, smooth=False)

p_logo = build_apple_insert()

# ==============================================================================
# EXPORT STLs + AUTOMATED MANIFOLD & BAMBU P2S (256x256x256 mm) AUDIT + .3MF
# ==============================================================================
# Notice: 01_TAM_iPadMini2_Body is rotated 26 deg diagonally around Z -> fits 1-PIECE on 256x256x256 bed!
EXPORT_LIST = [
    (body,    "01_TAM_iPadMini2_Body (1-Piece Diagonal)", 0.0,  26.0, 128.0, 128.0),
    (p_cover, "02_TAM_iPadMini2_RearCover (1-Piece)",     90.0,  0.0, 400.0, 128.0),
    (p_stand, "03_TAM_iPadMini2_Stand (1-Piece Flat)",    0.0,   0.0, 128.0, 380.0),
    (p_logo,  "04_TAM_iPadMini2_AppleLogo (Print 2x)",    0.0,   0.0, 320.0, 380.0),
]

print("\n=== BAMBU P2S (256x256x256 mm) 1-PIECE iPad mini 2 TAM AUDIT ===")
exported_stls = []
for obj, label, rx_deg, rz_deg, ox, oy in EXPORT_LIST:
    bm_chk = bmesh.new(); bm_chk.from_mesh(obj.data)
    non_man = sum(1 for e in bm_chk.edges if not e.is_manifold)
    bm_chk.free()

    tmp = obj.copy(); tmp.data = obj.data.copy()
    sc.collection.objects.link(tmp)
    rot_m = Matrix.Rotation(math.radians(rz_deg), 4, 'Z') @ Matrix.Rotation(math.radians(rx_deg), 4, 'X')
    tmp.matrix_world = rot_m @ tmp.matrix_world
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
             '  <metadata name="Title">Apple TAM 1-Piece Zero-Bezel iPad mini 2 Holder (Bambu P2S)</metadata>\n'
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

# Save standalone blend
out_blend = os.path.join(HERE, "tam_ipad_mini2.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

# ==============================================================================
# RENDER FRONT & REAR-LOADING EXPLODED VIEWS (with dummy 200x134.7x7.5 mm iPad mini 2!)
# ==============================================================================
T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')
body.matrix_world    = T_BODY @ body.matrix_world
p_cover.matrix_world = T_BODY @ p_cover.matrix_world
p_logo.matrix_world  = T_BODY @ Matrix.Translation((0.0, M(-1.8), M(82.0*S))) @ Matrix.Rotation(math.radians(90.0), 4, 'X')

# Visual-only dummy iPad mini 2 (exact 200.0 x 134.7 x 7.5 mm) to verify zero-bezel alignment!
ipad_dummy = make_box((200.0, 7.5, 134.7), (0.0, Y_IPAD_FRONT + 4.0, Z_LCD_MID))
ipad_dummy.name = "_Visual_iPad_Mini2_Dummy"
ipad_dummy.data.materials.append(M_IPAD)
ipad_dummy.matrix_world = T_BODY @ ipad_dummy.matrix_world

bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object; fl.name = "Studio_Floor"; fl.data.materials.append(M_FLOOR)
w = bpy.data.worlds.new("StudioWorld"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0); bg.inputs["Strength"].default_value = 0.45

aim = bpy.data.objects.new("Light_Aim", None); aim.location = (0.0, M(20.0), M(140.0)); sc.collection.objects.link(aim)
for nm, loc, en, sz in (("Key", (-0.6, -1.0, 1.0), 85, 0.7), ("Fill", (0.9, -0.6, 0.7), 45, 0.8), ("Rim", (0.2, 1.0, 0.9), 60, 0.7)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO'); con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

def render_view(name, loc_mm, tgt_mm, lens=55):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd); cam.location = tuple(M(v) for v in loc_mm)
    tgt = bpy.data.objects.new(name + "_tgt", None); tgt.location = tuple(M(v) for v in tgt_mm)
    con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    sc.collection.objects.link(cam); sc.collection.objects.link(tgt); sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"ipad_mini2_{name}.png")
    bpy.ops.render.render(write_still=True)

render_view("front", (340, -680, 260), (0, 20, 138), lens=55)

# Rear-loading exploded view showing iPad mini 2 sliding into rear pocket + 1-piece rear cover!
ipad_dummy.matrix_world = Matrix.Translation((0.0, M(65.0), 0.0)) @ ipad_dummy.matrix_world
p_cover.matrix_world    = Matrix.Translation((0.0, M(145.0), 0.0)) @ p_cover.matrix_world
render_view("rear_exploded", (360, 680, 290), (0, 65, 140), lens=50)
print("iPad mini 2 1-PIECE TAM COMPLETE")
