"""Apple Twentieth Anniversary Macintosh (1997) — Multi-Color Separate-Parts iPad 9th Gen Holder (Bambu P2S Ready).

DOES NOT touch any existing .blend files.
Designed so every distinct TAM material/color prints SEPARATELY in its own matching filament
and glues/screws together cleanly — zero single-color look, zero foam required!

Color-Separated Parts (15 STLs + TAM_iPad_9thGen_MultiColor_P2S.3mf, all <= 256 mm for Bambu P2S):
  1. CHAMPAGNE GOLD / WARM TAUPE (#9C8E7A):
     - 01a_Body_TopLeft, 01b_Body_TopRight, 01c_Body_BotLeft, 01d_Body_BotRight
       (4-quadrant shell with tuned dual-wing acoustic waveguides, labyrinth glue collars,
        recessed front pockets for the separate bezel, speaker grilles, and dark buttons)
     - 02a_RearCover_Left, 02b_RearCover_Right
       (2-piece curved rear cover with integrated zero-foam mechanical acoustic seals)
  2. GUNMETAL METALLIC GRAY (#5C5E62):
     - 03_Bezel_OnePiece_Gunmetal (228 x 173 mm -> prints in ONE SEAMLESS PIECE!)
  3. COOL SLATE GRAY (#6F7175):
     - 04a_Grille_TopLeft_Gray, 04b_Grille_TopRight_Gray (39 acoustic port holes per side!)
     - 04c_Grille_BotLeft_Gray, 04d_Grille_BotRight_Gray (matching lower full-height wings)
  4. MATTE CHARCOAL / BLACK (#2C2C2E):
     - 05_Buttons_DarkCharcoal (all 9 front tactile buttons arranged flat on 1 plate)
  5. METALLIC SILVER / TITANIUM (#8C8579):
     - 06a_Stand_Left_Silver, 06b_Stand_Right_Silver (2-piece flat-printing horseshoe stand)
  6. APPLE LOGO:
     - 07_AppleLogo_2x (front CD door + rear cover)

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_ipad_9thgen_multipart.py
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
STL_DIR = os.path.join(HERE, "stl", "ipad_9thgen_multicolor")
OUT_3MF = os.path.join(HERE, "TAM_iPad_9thGen_MultiColor_P2S.3mf")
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
sc.cycles.samples = 32
sc.cycles.use_denoising = True
sc.view_settings.exposure = -0.10
sc.render.resolution_x, sc.render.resolution_y = 1200, 1000

# ---------------- authentic 1997 TAM multi-material palette ----------------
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

M_CHAMP  = mat("tam_champagne", "#9C8E7A", rough=0.38, metal=0.22, coat=0.08)
M_BEZEL  = mat("tam_gunmetal",  "#5C5E62", rough=0.34, metal=0.38, coat=0.12)
M_GRILLE = mat("tam_slategray", "#6F7175", rough=0.68, metal=0.05)
M_BTN    = mat("tam_charcoal",  "#2A2A2D", rough=0.42, metal=0.10)
M_STAND  = mat("tam_silver",    "#8C8579", rough=0.26, metal=0.82)
M_COVER  = mat("tam_rearcover", "#8B7E6C", rough=0.42, metal=0.20)
M_LOGO   = mat("tam_apple",     "#E03A3E", rough=0.25, coat=0.40)
M_IPAD   = mat("ipad_dummy",    "#14161A", rough=0.18, metal=0.20, coat=0.50)
M_FLOOR  = mat("floor",         "#C8C4BE", rough=0.88)

# ---------------- 82.6% scale TAM parameters (mm, upright body-local) ----------------
S           = 0.826
W_TOTAL     = 419.0 * S    # 346.09 mm
H_BODY      = 404.0 * S    # 333.70 mm
W_WING      =  70.0 * S    #  57.82 mm
W_CENTER    = W_TOTAL - 2.0 * W_WING   # 230.45 mm
HALF_W      = W_TOTAL * 0.5            # 173.05 mm
HALF_CW     = W_CENTER * 0.5           # 115.23 mm
TILT_DEG    = 6.5
Z_BOTTOM    = 35.0 * S     #  28.91 mm

Z_LOWER_TOP = 184.0 * S    # 151.98 mm
Z_BEZEL_TOP = 396.0 * S    # 327.10 mm
Z_LCD_BOT   = 198.0 * S    # 163.55 mm
Z_LCD_TOP   = 382.0 * S    # 315.53 mm  (LCD window H = 151.98 mm vs 155.5 mm lit -> ZERO bezel!)
X_LCD_HALF  = 123.0 * S    # 101.60 mm  (LCD window W = 203.20 mm vs 207.3 mm lit -> ZERO bezel!)
Z_LCD_MID   = 0.5 * (Z_LCD_BOT + Z_LCD_TOP)   # 239.54 mm
X_CD_HALF   = 83.0 * S

# iPad 9th Gen outer body: 250.6 x 174.1 x 7.5 mm -> precision zero-foam pocket!
IPAD_PK_W    = 252.0
IPAD_PK_H    = 175.5
IPAD_PK_D    =   7.75   # 7.5 mm iPad + 0.25 mm print tolerance -> zero foam!
Y_IPAD_FRONT =  10.5
Y_BEZEL_BACK =   7.5    # 3.0 mm solid champagne backstop ledge (Y=7.5..10.5) for 1-piece gunmetal bezel!
SPLIT_Z      = 151.6    # hides cleanly in the flat lower-panel / bezel seam!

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

C_PARTS = make_coll("MultiColor_iPad9thGen_TAM")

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
    md.use_hole_tolerant = True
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

def make_curved_slab(name, x0, x1, z0, z1, front_fn, back_fn, material, nx=32, nz=28, smooth=True):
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
    return finalize_mesh(name, bm, material, smooth=smooth)

def make_duct_loft(name, rings_pts, material=M_CHAMP):
    bm = bmesh.new()
    v_rings = [[bm.verts.new((M(x), M(y), M(z))) for (x, y, z) in ring] for ring in rings_pts]
    n = len(v_rings[0])
    for r in range(len(v_rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((v_rings[r][i], v_rings[r][j], v_rings[r+1][j], v_rings[r+1][i]))
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    return finalize_mesh(name, bm, material, smooth=False)

def rect_peak_ring_x(x, y0, y1, z0, z1, peak=0.0):
    ym = y1 + peak; zm = 0.5 * (z0 + z1)
    return [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, ym, zm), (x, y1, z0)]

def rect_peak_ring_z(z, x0, x1, y0, y1, peak=0.0):
    ym = y1 + peak; xm = 0.5 * (x0 + x1)
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (xm, ym, z), (x0, y1, z)]

# ==============================================================================
# 1. CHAMPAGNE 4-QUADRANT MAIN BODY (with recesses for separate Bezel, Grilles & Buttons!)
# ==============================================================================
print("Building Multi-Color iPad 9th Gen TAM body (Champagne shell)...")

def champagne_body_front(x, z):
    yf = y_front(x)
    # Keep mesh smooth across wings (wing recesses for Slate Gray grilles are cut cleanly by boolean slabs!)
    if z < Z_LOWER_TOP - 0.6 and abs(x) < HALF_CW - 0.6:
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
    front_fn=champagne_body_front,
    back_fn=lambda x, z: y_back(x, z),
    material=M_CHAMP, nx=64, nz=52
)

# 1a-wings. Cut clean 4.2 mm deep curved front recesses on BOTH wings to seat the separate Slate Gray Speaker Grilles!
for sgn in (-1.0, 1.0):
    xa, xb = (sgn * (HALF_CW + 0.55), sgn * (HALF_W + 4.0))
    w_cut = make_curved_slab(
        "_Wing_Recess", min(xa, xb), max(xa, xb), -4.0, H_BODY + 4.0,
        front_fn=lambda x, z: y_front(x) - 12.0,
        back_fn=lambda x, z: y_front(x) + 4.2,
        material=M_CHAMP, nx=14, nz=16, smooth=False
    )
    bool_op(body_full, w_cut)

# 1a. Cut front mounting pocket for the SEPARATE 1-Piece Gunmetal Bezel (bottoms out cleanly at Y_BEZEL_BACK=7.5!)
BEZ_X0, BEZ_Z0, BEZ_Z1 = HALF_CW - 0.9, Z_LOWER_TOP + 0.7, Z_BEZEL_TOP - 0.7
bool_op(body_full, make_box((2.0*(BEZ_X0 + 0.35), 24.0, (BEZ_Z1 - BEZ_Z0) + 0.7),
                            (0.0, Y_BEZEL_BACK - 12.0, 0.5*(BEZ_Z0 + BEZ_Z1))))
#     Punch exact zero-bezel LCD opening (203.2 x 152.0 mm) through the 3.0 mm champagne backstop ledge (Y=7.5..10.5)
bool_op(body_full, make_box((2.0*X_LCD_HALF, 14.0, Z_LCD_TOP - Z_LCD_BOT), (0.0, Y_BEZEL_BACK + 2.5, Z_LCD_MID)))

# 1b. Cut precision zero-foam rear-loading iPad 9th Gen pocket (252.0 x 175.5 mm, Y=10.5..back)
bool_op(body_full, make_box((IPAD_PK_W, 92.0, IPAD_PK_H), (0.0, Y_IPAD_FRONT + 46.0, Z_LCD_MID)))

# 1c. Isolated 90-deg Lightning cable channel (overlapping X=126 by 0.8 mm -> zero coplanar edges!)
bool_op(body_full, make_box((17.0, 26.0, 21.0), (IPAD_PK_W*0.5 + 7.2, Y_IPAD_FRONT + 12.5, Z_LCD_MID)))
bool_op(body_full, make_box((13.0, 14.0, 196.0), (IPAD_PK_W*0.5 + 5.7, 28.5, 145.0)))
bool_op(body_full, make_box((150.0, 60.0, 20.0), (62.0, 56.0, 46.0)))

# 1d. Lower hollow weight-saving cavity (kept cleanly behind Y=25 & below Z=122)
bool_op(body_full, make_box((174.0, 38.0, 78.0), (0.0, 45.0, 82.0)))

# 1e. TUNED DUAL-WING ACOUSTIC WAVEGUIDES (opening cleanly through the recessed wing fronts into the Slate Gray grilles!)
print("Carving tuned dual-wing acoustic waveguides...")
# Right wing horn + open-front plenum (reaches Y=-4.5 so it opens cleanly through the recessed champagne wing face at yf+4.2!)
bool_op(body_full, make_duct_loft("_r_throat", [
    rect_peak_ring_x(124.2, 10.2, 18.2, 256.0, 296.0, peak=2.5),
    rect_peak_ring_x(132.0,  6.5, 17.5, 250.0, 298.0, peak=3.2),
    rect_peak_ring_x(139.0,  1.2, 15.0, 236.0, 299.0, peak=3.2),
    rect_peak_ring_x(146.0, -2.8, 12.2, 212.0, 299.5, peak=2.8),
    rect_peak_ring_x(154.0, -3.0, 10.2, 187.0, 299.5, peak=2.0),
]))
bool_op(body_full, make_duct_loft("_r_plenum", [
    rect_peak_ring_z(183.2, 135.2, 156.2, -12.0, 10.0, peak=3.4),
    rect_peak_ring_z(242.5, 135.2, 156.6, -12.0, 11.8, peak=3.8),
    rect_peak_ring_z(301.8, 135.2, 156.2, -12.0, 10.0, peak=3.4),
]))

# Left wing flared crossover waveguide + open-front plenum
bool_op(body_full, make_duct_loft("_l_intake", [
    rect_peak_ring_x(124.2, 10.2, 18.2, 183.0, 223.0, peak=2.0),
    rect_peak_ring_x(132.0,  8.0, 17.0, 180.0, 216.0, peak=2.4),
    rect_peak_ring_x(141.0,  5.6, 15.2, 173.0, 200.0, peak=2.6),
    rect_peak_ring_x(150.5,  4.8, 14.2, 169.0, 185.0, peak=2.2),
]))
bool_op(body_full, make_duct_loft("_l_drop", [
    rect_peak_ring_z(186.0, 139.2, 153.2, 3.8, 15.2, peak=2.8),
    rect_peak_ring_z(162.0, 139.2, 153.5, 3.8, 15.2, peak=2.8),
    rect_peak_ring_z(134.5, 137.8, 153.5, 4.6, 16.0, peak=3.2),
]))
bool_op(body_full, make_duct_loft("_l_cross", [
    rect_peak_ring_x( 149.0, 5.4, 15.2, 130.0, 144.0, peak=3.0),
    rect_peak_ring_x(  95.0, 6.0, 16.8, 129.5, 144.5, peak=3.6),
    rect_peak_ring_x(   0.0, 6.4, 17.8, 129.0, 145.0, peak=4.0),
    rect_peak_ring_x( -95.0, 6.0, 17.2, 128.5, 145.5, peak=4.0),
    rect_peak_ring_x(-149.0, 4.8, 14.8, 129.2, 144.8, peak=3.2),
]))
bool_op(body_full, make_duct_loft("_l_rise", [
    rect_peak_ring_z(134.5, -153.5, -137.5,  3.8, 15.4, peak=3.2),
    rect_peak_ring_z(162.0, -154.0, -138.2,  2.2, 14.2, peak=3.2),
    rect_peak_ring_z(190.0, -154.8, -136.6, -2.8, 10.6, peak=3.0),
]))
bool_op(body_full, make_duct_loft("_l_plenum", [
    rect_peak_ring_z(183.2, -156.2, -135.2, -12.0, 10.0, peak=3.4),
    rect_peak_ring_z(242.5, -156.6, -135.2, -12.0, 11.8, peak=3.8),
    rect_peak_ring_z(301.8, -156.2, -135.2, -12.0, 10.0, peak=3.4),
]))

# 1f. Front TAM tactile button POCKETS ONLY (separate Dark Charcoal buttons drop & glue right in!)
for rx, rz in ((-123.0*S, 148.0*S), (-123.0*S, 100.0*S), (-99.0*S, 100.0*S)):
    yaw = math.degrees(front_yaw_rad(rx))
    bool_op(body_full, make_box((3.8, 4.2, 29.2), (rx, y_front(rx)+0.8, rz), rot_deg=(0, 0, yaw)))
for bx in (-123.0*S, -99.0*S):
    bool_op(body_full, make_cyl(2.8, 4.2, (bx, y_front(bx)+0.8, 68.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body_full, make_cyl(3.0, 3.6, (-123.0*S, y_front(-123.0*S)+0.7, 36.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body_full, make_cyl(2.0, 4.0, (-123.0*S, y_front(-123.0*S)+0.7, 15.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body_full, make_cyl(1.7, 4.0, ( -99.0*S, y_front( -99.0*S)+0.7, 15.0*S), rot_deg=(90, 0, 0), segs=20))
bool_op(body_full, make_box((21.0, 4.5, 3.8), (46.0*S, y_front(46.0*S)+0.5, 82.0*S)))
yaw_r = math.degrees(front_yaw_rad(100.0*S))
bool_op(body_full, make_box((8.2, 4.2, 22.2), (100.0*S, y_front(100.0*S)+0.8, 148.0*S), rot_deg=(0, 0, yaw_r)))
yaw_c = math.degrees(front_yaw_rad(112.0*S))
bool_op(body_full, make_box((3.8, 4.2, 50.2), (112.0*S, y_front(112.0*S)+0.8, 90.0*S), rot_deg=(0, 0, yaw_c)))
bool_op(body_full, make_box((8.0, 3.4, 76.0), (HALF_W - 1.5, y_front(HALF_W) + 10.5, 110.0*S)))

# 1g. Bottom stanchion sockets & 4x M3 rear cover heat-set holes
for sx in (-190.0*S, 190.0*S):
    bool_op(body_full, make_cyl(6.5, 28.0, (sx, y_front(sx) + 11.5, 10.0), segs=24))
COVER_HOLES = [(-132.0, 160.0), (132.0, 160.0), (-132.0, 318.0), (132.0, 318.0)]
for hx, hz in COVER_HOLES:
    hy = y_back(hx, hz)
    bool_op(body_full, make_cyl(2.3, 16.0, (hx, hy - 4.0, hz), rot_deg=(90, 0, 0), segs=20))

# Split Champagne body into 4 clean watertight quadrants at X=0 and Z=SPLIT_Z=151.6
quads = {}
for nm, sx_s, sz_s in (("01a_Body_TopLeft", -1, 1), ("01b_Body_TopRight", 1, 1),
                       ("01c_Body_BotLeft", -1, -1), ("01d_Body_BotRight", 1, -1)):
    q = body_full.copy(); q.data = body_full.data.copy(); q.name = nm; C_PARTS.objects.link(q)
    bool_op(q, make_box((240.0, 160.0, 420.0), (-sx_s * 120.0, 30.0, 170.0)))
    z_cut = (SPLIT_Z - 120.0) if sz_s > 0 else (SPLIT_Z + 120.0)
    bool_op(q, make_box((420.0, 160.0, 240.0), (0.0, 30.0, z_cut)))
    quads[nm] = q
bpy.data.objects.remove(body_full, do_unlink=True)

# Contour-matched Interlocking Acoustic Labyrinth Collars at SPLIT_Z=151.6!
for (x0, x1, y0, y1, pk, qb, qt) in (
    ( 139.2,  153.4, 3.8, 15.2, 2.8, quads["01d_Body_BotRight"], quads["01b_Body_TopRight"]),
    (-153.8, -137.8, 3.4, 14.8, 3.2, quads["01c_Body_BotLeft"],  quads["01a_Body_TopLeft"]),
):
    t_out = make_duct_loft("_t_out", [
        rect_peak_ring_z(SPLIT_Z - 2.4, x0 - 1.8, x1 + 1.8, y0 - 1.8, y1 + 1.4, peak=pk),
        rect_peak_ring_z(SPLIT_Z + 2.4, x0 - 1.8, x1 + 1.8, y0 - 1.8, y1 + 1.4, peak=pk),
    ], material=M_CHAMP)
    t_in = make_duct_loft("_t_in", [
        rect_peak_ring_z(SPLIT_Z - 3.6, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, peak=pk),
        rect_peak_ring_z(SPLIT_Z + 3.6, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, peak=pk),
    ], material=M_CHAMP)
    bool_op(t_out, t_in, operation='DIFFERENCE')
    bool_op(qb, t_out, operation='UNION')
    g_out = make_duct_loft("_g_out", [
        rect_peak_ring_z(SPLIT_Z - 2.8, x0 - 2.15, x1 + 2.15, y0 - 2.15, y1 + 1.75, peak=pk),
        rect_peak_ring_z(SPLIT_Z + 2.8, x0 - 2.15, x1 + 2.15, y0 - 2.15, y1 + 1.75, peak=pk),
    ], material=M_CHAMP)
    g_in = make_duct_loft("_g_in", [
        rect_peak_ring_z(SPLIT_Z - 3.8, x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.45, peak=pk),
        rect_peak_ring_z(SPLIT_Z + 3.8, x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.45, peak=pk),
    ], material=M_CHAMP)
    bool_op(g_out, g_in, operation='DIFFERENCE')
    bool_op(qt, g_out, operation='DIFFERENCE')

# Vertical & Horizontal alignment dowels
for sx, py_off, qb, qt in ((-163.0, 11.5, quads["01c_Body_BotLeft"],  quads["01a_Body_TopLeft"]),
                           ( 163.0, 11.5, quads["01d_Body_BotRight"], quads["01b_Body_TopRight"]),
                           (-105.0, 28.0, quads["01c_Body_BotLeft"],  quads["01a_Body_TopLeft"]),
                           ( 105.0, 28.0, quads["01d_Body_BotRight"], quads["01b_Body_TopRight"])):
    py = y_front(sx) + py_off
    bool_op(qb, make_cyl(2.6, 12.0, (sx, py, SPLIT_Z + 2.0), segs=20), operation='UNION')
    bool_op(qt, make_cyl(2.9, 14.0, (sx, py, SPLIT_Z + 3.0), segs=20), operation='DIFFERENCE')

for pz, ql, qr in ((330.0, quads["01a_Body_TopLeft"], quads["01b_Body_TopRight"]),
                   ( 18.0, quads["01c_Body_BotLeft"], quads["01d_Body_BotRight"])):
    py = y_front(0.0) + 12.0
    bool_op(ql, make_cyl(2.4, 12.0, (2.0, py, pz), rot_deg=(0, 90, 0), segs=20), operation='UNION')
    bool_op(qr, make_cyl(2.7, 14.0, (3.0, py, pz), rot_deg=(0, 90, 0), segs=20), operation='DIFFERENCE')

# ==============================================================================
# 2. 2-PIECE CURVED REAR COVER WITH ZERO-FOAM MECHANICAL ACOUSTIC SEALS
# ==============================================================================
def build_rear_covers():
    cov_full = make_curved_slab(
        "_Cover_Full", -140.0, 140.0, 152.0, 326.0,
        front_fn=lambda x, z: y_back(x, z) - 0.5,
        back_fn=lambda x, z: y_back(x, z) + 5.0,
        material=M_COVER, nx=32, nz=20
    )
    for rx in (-68.0, 68.0):
        y_b_min = min(y_back(rx, Z_LCD_MID - 46.0), y_back(rx, Z_LCD_MID + 46.0))
        pad_d = (y_b_min - 1.5) - (Y_IPAD_FRONT + IPAD_PK_D)
        if pad_d > 2.0:
            cy = (Y_IPAD_FRONT + IPAD_PK_D) + pad_d * 0.5
            bool_op(cov_full, make_box((20.0, pad_d, 92.0), (rx, cy, Z_LCD_MID)), operation='UNION')
    for z_mid in (203.0, 276.0):
        y_b_min = min(y_back(126.5, z_mid - 20.0), y_back(126.5, z_mid + 20.0))
        dam_d = (y_b_min - 1.0) - (Y_IPAD_FRONT + IPAD_PK_D)
        if dam_d > 2.0:
            cy = (Y_IPAD_FRONT + IPAD_PK_D) + dam_d * 0.5
            bool_op(cov_full, make_box((5.0, dam_d, 40.0), (124.5, cy, z_mid)), operation='UNION')
    y_b_left = min(y_back(-125.5, 198.0), y_back(-125.5, 281.0))
    bm_w = bmesh.new()
    w_pts = [(-126.0, 14.8), (-125.3, 14.8), (-124.8, 18.2), (-124.8, y_b_left - 0.8), (-126.0, y_b_left - 0.8)]
    vb = [bm_w.verts.new((M(x), M(y), M(198.0))) for x, y in w_pts]
    vt = [bm_w.verts.new((M(x), M(y), M(281.0))) for x, y in w_pts]
    bm_w.faces.new(list(reversed(vb))); bm_w.faces.new(vt)
    for i in range(len(w_pts)): j = (i + 1) % len(w_pts); bm_w.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bool_op(cov_full, finalize_mesh("_Left_Bias_Wedge", bm_w, M_COVER, smooth=False), operation='UNION')
    for hx, hz in COVER_HOLES:
        hy = y_back(hx, hz)
        bool_op(cov_full, make_cyl(1.7, 22.0, (hx, hy + 2.0, hz), rot_deg=(90, 0, 0), segs=20))

    cL = cov_full.copy(); cL.data = cov_full.data.copy(); cL.name = "02a_RearCover_Left";  C_PARTS.objects.link(cL)
    cR = cov_full.copy(); cR.data = cov_full.data.copy(); cR.name = "02b_RearCover_Right"; C_PARTS.objects.link(cR)
    bpy.data.objects.remove(cov_full, do_unlink=True)
    bool_op(cL, make_box((200.0, 160.0, 260.0), ( 100.0, 50.0, 240.0)))
    bool_op(cR, make_box((200.0, 160.0, 260.0), (-100.0, 50.0, 240.0)))
    for pz in (175.0, 305.0):
        py = y_back(0.0, pz) + 2.2
        bool_op(cL, make_cyl(1.5, 10.0, (1.5, py, pz), rot_deg=(0, 90, 0), segs=18), operation='UNION')
        bool_op(cR, make_cyl(1.8, 11.0, (2.0, py, pz), rot_deg=(0, 90, 0), segs=18), operation='DIFFERENCE')
    return cL, cR

p_cov_L, p_cov_R = build_rear_covers()

# ==============================================================================
# 3. 1-PIECE SEAMLESS GUNMETAL SCREEN BEZEL (228 x 173 mm -> prints in 1 piece!)
# ==============================================================================
print("Building 1-piece seamless Gunmetal screen bezel...")
p_bezel = make_curved_slab(
    "03_Bezel_OnePiece_Gunmetal", -BEZ_X0, BEZ_X0, BEZ_Z0, BEZ_Z1,
    front_fn=lambda x, z: y_front(x),
    back_fn=lambda x, z: Y_BEZEL_BACK - 0.15,
    material=M_BEZEL, nx=32, nz=20, smooth=True
)
# Cut the iconic scooped bevel window through the 1-piece gunmetal bezel!
bm_sc = bmesh.new()
ox, oz0, oz1 = BEZ_X0 - 2.0, BEZ_Z0 + 2.0, BEZ_Z1 - 2.0
ix, iz0, iz1 = X_LCD_HALF, Z_LCD_BOT, Z_LCD_TOP
r_front = [bm_sc.verts.new((M(x), M(-14.0), M(z))) for x, z in ((-ox, oz0), (ox, oz0), (ox, oz1), (-ox, oz1))]
r_outer = [bm_sc.verts.new((M(x), M(y_front(x)), M(z))) for x, z in ((-ox, oz0), (ox, oz0), (ox, oz1), (-ox, oz1))]
r_inner = [bm_sc.verts.new((M(x), M(Y_BEZEL_BACK), M(z))) for x, z in ((-ix, iz0), (ix, iz0), (ix, iz1), (-ix, iz1))]
r_back  = [bm_sc.verts.new((M(x), M(Y_BEZEL_BACK + 4.0), M(z))) for x, z in ((-ix, iz0), (ix, iz0), (ix, iz1), (-ix, iz1))]
for r0, r1 in ((r_front, r_outer), (r_outer, r_inner), (r_inner, r_back)):
    for i in range(4): j = (i + 1) % 4; bm_sc.faces.new((r0[i], r0[j], r1[j], r1[i]))
bm_sc.faces.new(list(reversed(r_front))); bm_sc.faces.new(r_back)
bool_op(p_bezel, finalize_mesh("_Bezel_Scoop", bm_sc, M_BEZEL, smooth=False))

# ==============================================================================
# 4. 4-PIECE COOL SLATE GRAY FULL-HEIGHT SPEAKER GRILLES (with 39 acoustic ports/side!)
# ==============================================================================
print("Building 4-piece Cool Slate Gray speaker grilles with 39 acoustic ports per wing...")
grilles = {}
for nm, sgn, z0, z1, has_ports in (
    ("04a_Grille_TopLeft_Gray",  -1.0, SPLIT_Z + 0.15, H_BODY,         True),
    ("04b_Grille_TopRight_Gray",  1.0, SPLIT_Z + 0.15, H_BODY,         True),
    ("04c_Grille_BotLeft_Gray",  -1.0, 0.0,            SPLIT_Z - 0.15, False),
    ("04d_Grille_BotRight_Gray",  1.0, 0.0,            SPLIT_Z - 0.15, False),
):
    xa, xb = (sgn * (HALF_CW + 0.8), sgn * HALF_W)
    x_lo, x_hi = min(xa, xb), max(xa, xb)
    g = make_curved_slab(
        nm, x_lo, x_hi, z0, z1,
        front_fn=lambda x, z: y_front(x) - 1.4,
        back_fn=lambda x, z: y_front(x) + 3.9,
        material=M_GRILLE, nx=14, nz=20, smooth=True
    )
    if has_ports:
        bm_p = bmesh.new()
        cols = [sgn * c for c in (139.0, 146.0, 153.0)]
        rows = [189.0 + r * 9.0 for r in range(13)]
        segs = 14; r_port = M(2.2)
        for px in cols:
            yf = y_front(px)
            y_in, y_out = M(yf - 4.0), M(yf + 7.0)
            for pz in rows:
                ring0 = [bm_p.verts.new((M(px) + r_port*math.cos(2*math.pi*k/segs), y_in,
                                         M(pz) + r_port*math.sin(2*math.pi*k/segs))) for k in range(segs)]
                ring1 = [bm_p.verts.new((M(px) + r_port*math.cos(2*math.pi*k/segs), y_out,
                                         M(pz) + r_port*math.sin(2*math.pi*k/segs))) for k in range(segs)]
                for k in range(segs): kn = (k + 1) % segs; bm_p.faces.new((ring0[k], ring0[kn], ring1[kn], ring1[k]))
                bm_p.faces.new(list(reversed(ring0))); bm_p.faces.new(ring1)
        bool_op(g, finalize_mesh(f"_Ports_{nm}", bm_p, M_GRILLE, smooth=False))
    grilles[nm] = g

# ==============================================================================
# 5. SEPARATE MATTE CHARCOAL FRONT TACTILE BUTTONS (9 buttons in-place + flat print plate!)
# ==============================================================================
print("Building separate Dark Charcoal tactile front buttons...")
btn_specs = []   # (kind, size_tuple, loc_mm, yaw_deg)
for rx, rz in ((-123.0*S, 148.0*S), (-123.0*S, 100.0*S), (-99.0*S, 100.0*S)):
    btn_specs.append(('box', (3.2, 3.6, 28.4), (rx, y_front(rx) + 0.2, rz), math.degrees(front_yaw_rad(rx))))
for bx in (-123.0*S, -99.0*S):
    btn_specs.append(('cyl', (2.5, 3.6), (bx, y_front(bx) + 0.1, 68.0*S), 0.0))
btn_specs.append(('box', (7.4, 3.8, 21.4), (100.0*S, y_front(100.0*S) + 0.1, 148.0*S), math.degrees(front_yaw_rad(100.0*S))))
for bz in (109.5*S, 90.0*S, 70.5*S):
    btn_specs.append(('box', (3.2, 3.6, 15.2), (112.0*S, y_front(112.0*S) + 0.2, bz), math.degrees(front_yaw_rad(112.0*S))))

# Build assembled visual buttons (for front render) AND a clean flat print-plate mesh for STL/.3mf!
bm_btn_assembled = bmesh.new()
bm_btn_plate     = bmesh.new()
plate_x = 0.0
for kind, sz, loc, yaw in btn_specs:
    if kind == 'box':
        w, d, h = sz
        bmesh.ops.create_cube(bm_btn_assembled, size=1.0,
                              matrix=Matrix.Translation(tuple(M(v) for v in loc))
                                     @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
                                     @ Matrix.Diagonal((M(w), M(d), M(h), 1.0)))
        bmesh.ops.create_cube(bm_btn_plate, size=1.0,
                              matrix=Matrix.Translation((M(plate_x), 0.0, M(d * 0.5)))
                                     @ Matrix.Diagonal((M(w), M(h), M(d), 1.0)))
        plate_x += w + 6.0
    else:
        r, d = sz
        bmesh.ops.create_cone(bm_btn_assembled, cap_ends=True, cap_tris=False, segments=20,
                              radius1=M(r), radius2=M(r), depth=M(d),
                              matrix=Matrix.Translation(tuple(M(v) for v in loc))
                                     @ Matrix.Rotation(math.radians(90.0), 4, 'X'))
        bmesh.ops.create_cone(bm_btn_plate, cap_ends=True, cap_tris=False, segments=20,
                              radius1=M(r), radius2=M(r), depth=M(d),
                              matrix=Matrix.Translation((M(plate_x), 0.0, M(d * 0.5))))
        plate_x += 2*r + 6.0

p_btns_vis   = finalize_mesh("_Buttons_Assembled_Vis", bm_btn_assembled, M_BTN, smooth=False)
p_btns_plate = finalize_mesh("05_Buttons_DarkCharcoal", bm_btn_plate, M_BTN, smooth=False)

# ==============================================================================
# 6. 2-PIECE FLAT-PRINTING METALLIC SILVER HORSESHOE STAND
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

    sL = st_full.copy(); sL.data = st_full.data.copy(); sL.name = "06a_Stand_Left_Silver";  C_PARTS.objects.link(sL)
    sR = st_full.copy(); sR.data = st_full.data.copy(); sR.name = "06b_Stand_Right_Silver"; C_PARTS.objects.link(sR)
    bpy.data.objects.remove(st_full, do_unlink=True)
    bool_op(sL, make_box((220.0, 300.0, 100.0), ( 110.0, 80.0, 30.0)))
    bool_op(sR, make_box((220.0, 300.0, 100.0), (-110.0, 80.0, 30.0)))
    jy = yc + ry
    bool_op(sL, make_cyl(2.6, 16.0, (2.5, jy, 5.2), rot_deg=(0, 90, 0), segs=20), operation='UNION')
    bool_op(sR, make_cyl(2.9, 18.0, (3.0, jy, 5.2), rot_deg=(0, 90, 0), segs=20), operation='DIFFERENCE')
    return sL, sR

p_st_L, p_st_R = build_twopiece_stand()

# ==============================================================================
# 7. SNAP-IN 3D APPLE LOGO (print 2x)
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
    return finalize_mesh("07_AppleLogo_2x", bm, M_LOGO, smooth=False)

p_logo = build_apple_insert()

# ==============================================================================
# EXPORT ALL 15 COLOR-SEPARATED STLs + P2S AUDIT + BAMBU STUDIO .3MF
# ==============================================================================
EXPORT_LIST = [
    # Plate group 1: Champagne Gold
    (quads["01a_Body_TopLeft"],           "01a_Body_TopLeft (Champagne)",       90.0, 128.0, 128.0),
    (quads["01b_Body_TopRight"],          "01b_Body_TopRight (Champagne)",      90.0, 350.0, 128.0),
    (quads["01c_Body_BotLeft"],           "01c_Body_BotLeft (Champagne)",       90.0, 128.0, 350.0),
    (quads["01d_Body_BotRight"],          "01d_Body_BotRight (Champagne)",      90.0, 350.0, 350.0),
    (p_cov_L,                             "02a_RearCover_Left (Champagne)",     90.0, 580.0, 128.0),
    (p_cov_R,                             "02b_RearCover_Right (Champagne)",    90.0, 760.0, 128.0),
    # Plate group 2: Gunmetal 1-Piece Bezel
    (p_bezel,                             "03_Bezel_OnePiece (Gunmetal)",       90.0, 660.0, 350.0),
    # Plate group 3: Cool Slate Gray Speaker Grilles
    (grilles["04a_Grille_TopLeft_Gray"],  "04a_Grille_TopLeft (Slate Gray)",    90.0, 920.0, 128.0),
    (grilles["04b_Grille_TopRight_Gray"], "04b_Grille_TopRight (Slate Gray)",   90.0, 995.0, 128.0),
    (grilles["04c_Grille_BotLeft_Gray"],  "04c_Grille_BotLeft (Slate Gray)",    90.0, 920.0, 330.0),
    (grilles["04d_Grille_BotRight_Gray"], "04d_Grille_BotRight (Slate Gray)",   90.0, 995.0, 330.0),
    # Plate group 4: Dark Charcoal Buttons
    (p_btns_plate,                        "05_Buttons_Set (Dark Charcoal)",      0.0, 820.0, 480.0),
    # Plate group 5: Metallic Silver Stand
    (p_st_L,                              "06a_Stand_Left (Metallic Silver)",    0.0, 128.0, 580.0),
    (p_st_R,                              "06b_Stand_Right (Metallic Silver)",   0.0, 340.0, 580.0),
    # Plate group 6: Apple Logo
    (p_logo,                              "07_AppleLogo_2x (Red / Multi)",       0.0, 540.0, 520.0),
]

print("\n=== BAMBU P2S (256x256x256 mm) MULTI-COLOR iPad 9th Gen TAM AUDIT ===")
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
             '  <metadata name="Title">Apple TAM Multi-Color iPad 9th Gen Holder (Bambu P2S)</metadata>\n'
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

# Remove temporary visual-only assembled buttons before saving clean printable .blend
p_btns_plate.hide_render = True
out_blend = os.path.join(HERE, "tam_ipad_9thgen_multicolor.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

# ==============================================================================
# RENDER COLOR-SEPARATED FRONT & EXPLODED ASSEMBLY VIEWS!
# ==============================================================================
T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')
for o in list(quads.values()) + list(grilles.values()) + [p_cov_L, p_cov_R, p_bezel, p_btns_vis]:
    o.matrix_world = T_BODY @ o.matrix_world
p_logo.matrix_world = T_BODY @ Matrix.Translation((0.0, M(-2.2), M(82.0*S))) @ Matrix.Rotation(math.radians(90.0), 4, 'X')

ipad_dummy = make_box((250.6, 7.5, 174.1), (0.0, Y_IPAD_FRONT + 3.85, Z_LCD_MID))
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
    sc.render.filepath = os.path.join(HERE, f"ipad_9thgen_multicolor_{name}.png")
    bpy.ops.render.render(write_still=True)

# 1. Assembled Multi-Color Front View!
render_view("front", (360, -860, 310), (0, 25, 180), lens=55)

# 2. Front Exploded Multi-Color Assembly View (shows 1-piece Gunmetal Bezel, 4 Slate Grilles, Charcoal Buttons popping off Champagne Body!)
p_bezel.matrix_world    = Matrix.Translation((0.0, M(-65.0), 0.0)) @ p_bezel.matrix_world
p_btns_vis.matrix_world = Matrix.Translation((0.0, M(-50.0), 0.0)) @ p_btns_vis.matrix_world
p_logo.matrix_world     = Matrix.Translation((0.0, M(-50.0), 0.0)) @ p_logo.matrix_world
for nm, dx in (("04a_Grille_TopLeft_Gray", -35.0), ("04c_Grille_BotLeft_Gray", -35.0),
               ("04b_Grille_TopRight_Gray", 35.0), ("04d_Grille_BotRight_Gray", 35.0)):
    grilles[nm].matrix_world = Matrix.Translation((M(dx), M(-45.0), 0.0)) @ grilles[nm].matrix_world
render_view("exploded", (460, -940, 340), (0, 0, 180), lens=50)
print("Multi-Color iPad 9th Gen TAM COMPLETE")
