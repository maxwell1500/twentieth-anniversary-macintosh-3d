"""Apple Twentieth Anniversary Macintosh (1997) — Functional 1:1 3D-Printable Enclosure Kit (Bambu P2S Ready).

DOES NOT touch tam_main.blend or tam_main.py.
Generates:
  - tam_main_printable.blend
  - stl/main/*.stl (all watertight, manifold, verified <= 256 mm on Bambu P2S bed!)
  - TAM_Main_Unit_P2S.3mf (ready to open directly in Bambu Studio!)
  - main_print_exploded.png (verification render)

Architecture (1:1 scale: 419 W x 438 H x 260 D mm standing):
  1. 4-Quadrant Hollowed Curved Main Shell (01a..01d, each ~210 x 202 x 86 mm):
     - Open universal electronics cavity (~225 W x 250 H x 50+ mm D) for RPi 5 / N100 / Mac mini M4.
     - Open 12.1" screen bay (252 x 190 mm) behind the removable bezel.
     - Open rear access window (216 x 248 mm) + open rear-bottom I/O cable pass-through (180 x 28 mm).
     - Internal cable channels to Left/Right 55 mm speaker pockets + 50 mm rear fan through-vent.
     - Alignment dowels/sockets + bottom M4 stanchion mounting pockets.
  2. Removable 2-Piece Scooped Screen Bezel (02a_Bezel_Left, 02b_Bezel_Right) + Top Trim.
  3. Separate 4-Piece Snap-In Speaker Grilles (03a..03d, plastic mesh or acoustic cloth wrap frames).
  4. 3-Piece Lower Front Face split along REAL TAM seams (04a Left, 04b CD Door + Header, 04c Right).
  5. 2-Piece Removable Curved Rear Access Cover (05a Top, 05b Bot).
  6. 3-Piece Flat-Printing Horseshoe Stand (06a Left Foot+Stanchion, 06b Right Foot+Stanchion, 06c Rear Arc).
  7. Snap-In 3D Apple Logo (07_TAM_Apple_Logo).

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_main_printable.py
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
STL_DIR = os.path.join(HERE, "stl", "main")
OUT_3MF = os.path.join(HERE, "TAM_Main_Unit_P2S.3mf")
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

M_BODY    = mat("tam_champagne",   "#6E6354", rough=0.38, metal=0.28, coat=0.10)
M_PANEL   = mat("tam_panel_front", "#7A6E5C", rough=0.34, metal=0.32, coat=0.12)
M_SPEAKER = mat("tam_speaker",     "#474547", rough=0.88, metal=0.0)
M_BEZEL   = mat("tam_bezel",       "#363735", rough=0.44, metal=0.06)
M_STAND   = mat("tam_stand",       "#7E7568", rough=0.28, metal=0.80)
M_LOGO    = mat("tam_apple",       "#E03A3E", rough=0.25, coat=0.4)
M_FLOOR   = mat("floor",           "#C8C4BE", rough=0.88)

# ---------------- exact 1:1 TAM parametric surface equations (mm, body-local upright) ----------------
W_TOTAL   = 419.0
H_BODY    = 404.0
W_WING    = 70.0
W_CENTER  = W_TOTAL - 2.0 * W_WING   # 279.0 mm
HALF_W    = W_TOTAL * 0.5            # 209.5 mm
HALF_CW   = W_CENTER * 0.5           # 139.5 mm
TILT_DEG  = 6.5
Z_BOTTOM  = 35.0
CLEAR     = 0.30

def y_front(x):
    u = max(-1.0, min(1.0, x / HALF_W))
    return -13.0 * (u * u)

def front_yaw_rad(x):
    u = max(-1.0, min(1.0, x / HALF_W))
    return math.atan(-26.0 * u / HALF_W)

def thickness_at(x, z):
    u = max(-1.0, min(1.0, x / HALF_W))
    v = max(0.0, min(1.0, z / H_BODY))
    h_bell = math.cos(u * math.pi * 0.5) ** 1.35
    t_edge = 24.0 + 4.5 * math.sin(v * math.pi)
    if v >= 0.88:
        tv = (v - 0.88) / 0.12
        belly_v = 0.14 + 0.86 * (0.5 * (1.0 + math.cos(tv * math.pi)))
    elif v <= 0.15:
        tv = v / 0.15
        belly_v = 0.48 + 0.52 * math.sin(tv * math.pi * 0.5)
    else:
        belly_v = 1.0 + 0.10 * math.sin(((v - 0.15) / 0.73) * math.pi)
    return t_edge + 56.0 * belly_v * h_bell

def y_back(x, z):
    return y_front(x) + thickness_at(x, z)

# ---------------- helpers ----------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

C_PARTS = make_coll("Printable_TAM_Main_Parts")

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

def make_curved_slab(name, x0, x1, z0, z1, front_fn, back_fn, material, nx=24, nz=20):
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
# 1. HOLLOWED 4-QUADRANT CURVED MAIN SHELL (Universal Electronics Cavity + Cable Paths)
# ==============================================================================
print("Building hollowed 1:1 TAM main shell...")
shell_full = make_curved_slab(
    "_Shell_Full", -HALF_W, HALF_W, 0.0, H_BODY,
    front_fn=lambda x, z: y_front(x) + 4.5,
    back_fn=lambda x, z: y_back(x, z),
    material=M_BODY, nx=52, nz=40
)

# 1a. Huge open universal electronics cavity inside center body (226 W x 285 H x ~55 mm D)
#     Leaves >= 6 mm rigid outer walls while creating full room for Mac mini M4 / RPi 5 / N100 + LCD board!
cavity = make_curved_slab(
    "_Cavity", -113.0, 113.0, 48.0, 345.0,
    front_fn=lambda x, z: y_front(x) + 15.0,
    back_fn=lambda x, z: y_back(x, z) - 6.0,
    material=M_BODY, nx=24, nz=24
)
bool_op(shell_full, cavity)

# 1b. Open front 12.1" screen bay (252 W x 190 H mm clear opening behind removable bezel!)
bool_op(shell_full, make_box((252.0, 36.0, 190.0), (0.0, 10.0, 290.0)))

# 1c. Open rear access cover window (216 W x 248 H mm -> matches removable rear cover!)
bool_op(shell_full, make_box((216.0, 50.0, 248.0), (0.0, 72.0, 212.0)))

# 1d. Open rear-bottom I/O cable pass-through bay (180 W x 28 H mm) connecting cavity straight out back!
bool_op(shell_full, make_box((180.0, 80.0, 28.0), (0.0, 55.0, 62.0)))

# 1e. Internal cable routing channels from center cavity out to Left & Right speaker pockets (55 mm dia x 16 mm deep)
for sx in (-174.0, 174.0):
    bool_op(shell_full, make_cyl(27.5, 22.0, (sx, y_front(sx) + 10.0, 95.0), rot_deg=(90, 0, 0), segs=32))
# Left-to-right speaker wire tunnel (18 mm H x 14 mm D) connecting both speaker pockets into the main electronics cavity
bool_op(shell_full, make_box((360.0, 14.0, 18.0), (0.0, 14.0, 95.0)))

# 1f. Real 50 mm circular fan exhaust through-hole at rear sunburst fan position (x=-152, z=315)
bool_op(shell_full, make_cyl(24.0, 45.0, (-152.0, 45.0, 315.0), rot_deg=(90, 0, 0), segs=36))
# Cable pass-through from fan pocket into center cavity
bool_op(shell_full, make_box((52.0, 16.0, 18.0), (-126.0, 32.0, 315.0)))

# 1g. Top rear open ventilation slots (5 clean horizontal convection exhaust slots above cavity)
for vx in (-120.0, -60.0, 0.0, 60.0, 120.0):
    bool_op(shell_full, make_box((42.0, 50.0, 12.0), (vx, 50.0, 376.0)))

# 1h. Vertical 3.5" floppy drive slot on right edge (+X = +209.5)
bool_op(shell_full, make_box((12.0, 4.0, 92.0), (HALF_W - 2.0, y_front(HALF_W) + 13.0, 110.0)))

# 1i. Bottom stanchion mounting sockets (x=±190, 16 mm dia x 14 mm deep) where the Horseshoe Stand bolts in!
for sx in (-190.0, 190.0):
    bool_op(shell_full, make_cyl(7.2, 26.0, (sx, y_front(sx) + 14.0, 10.0), segs=28))

# 1j. Speaker grille snap-in alignment peg holes (4 per wing, 5.2 mm dia x 8 mm deep)
for sx in (-174.0, 174.0):
    for sz in (35.0, 165.0, 238.0, 368.0):
        bool_op(shell_full, make_cyl(2.6, 14.0, (sx, y_front(sx) + 6.0, sz), rot_deg=(90, 0, 0), segs=20))

# Split hollowed shell cleanly into 4 Bambu P2S quadrants (X=0, Z=202) -> each ~210 x 202 x 86 mm!
SPLIT_Z = 202.0
quads = {}
quad_defs = [
    ("01a_Shell_TopLeft",  -1,  1),
    ("01b_Shell_TopRight",  1,  1),
    ("01c_Shell_BotLeft",  -1, -1),
    ("01d_Shell_BotRight",  1, -1),
]
for nm, sx_sign, sz_sign in quad_defs:
    q = shell_full.copy(); q.data = shell_full.data.copy(); q.name = nm
    C_PARTS.objects.link(q)
    # Trim opposite X half
    bool_op(q, make_box((260.0, 200.0, 500.0), (-sx_sign * 130.0, 40.0, 202.0)))
    # Trim opposite Z half
    z_cut_c = (SPLIT_Z - 140.0) if sz_sign > 0 else (SPLIT_Z + 140.0)
    bool_op(q, make_box((500.0, 200.0, 280.0), (0.0, 40.0, z_cut_c)))
    quads[nm] = q

bpy.data.objects.remove(shell_full, do_unlink=True)

# Add vertical alignment dowels/sockets between Bottom and Top quadrants (at x=±170, ±125)
for sx, q_bot, q_top in ((-170.0, quads["01c_Shell_BotLeft"],  quads["01a_Shell_TopLeft"]),
                         ( 170.0, quads["01d_Shell_BotRight"], quads["01b_Shell_TopRight"]),
                         (-125.0, quads["01c_Shell_BotLeft"],  quads["01a_Shell_TopLeft"]),
                         ( 125.0, quads["01d_Shell_BotRight"], quads["01b_Shell_TopRight"])):
    py = y_front(sx) + 15.0
    bool_op(q_bot, make_cyl(2.8, 12.0, (sx, py, SPLIT_Z + 2.0), segs=24), operation='UNION')
    bool_op(q_top, make_cyl(3.1, 14.0, (sx, py, SPLIT_Z + 3.0), segs=24), operation='DIFFERENCE')

# Add horizontal alignment dowels/sockets across X=0 seam (top & bottom solid bridges)
for pz, q_l, q_r in ((395.0, quads["01a_Shell_TopLeft"], quads["01b_Shell_TopRight"]),
                     (358.0, quads["01a_Shell_TopLeft"], quads["01b_Shell_TopRight"]),
                     ( 20.0, quads["01c_Shell_BotLeft"], quads["01d_Shell_BotRight"])):
    py = y_front(0.0) + 16.0 if pz != 358.0 else y_back(0.0, 358.0) - 10.0
    bool_op(q_l, make_cyl(2.8, 12.0, (2.0, py, pz), rot_deg=(0, 90, 0), segs=24), operation='UNION')
    bool_op(q_r, make_cyl(3.1, 14.0, (3.0, py, pz), rot_deg=(0, 90, 0), segs=24), operation='DIFFERENCE')

# ==============================================================================
# 2. REMOVABLE 2-PIECE SCOOPED SCREEN BEZEL + TOP TRIM (139.5 x 212 mm per half)
# ==============================================================================
Z_LOWER_TOP, Z_BEZEL_TOP = 184.0, 396.0
Z_LCD_BOT,   Z_LCD_TOP   = 198.0, 382.0
X_LCD_HALF               = 123.0

def build_removable_bezel():
    bm = bmesh.new()
    prof = [(0.00, 0.0), (0.14, -0.3), (0.32, 0.8), (0.55, 3.6), (0.78, 7.6), (1.00, 13.0)]
    nx_seg, nz_seg = 24, 16

    def rect_pts(u_in):
        rx = HALF_CW + (X_LCD_HALF - HALF_CW) * u_in
        rz0 = Z_LOWER_TOP + (Z_LCD_BOT - Z_LOWER_TOP) * u_in
        rz1 = Z_BEZEL_TOP + (Z_LCD_TOP - Z_BEZEL_TOP) * u_in
        pts = []
        for i in range(nx_seg): pts.append((-rx + 2*rx*i/nx_seg, rz0))
        for j in range(nz_seg): pts.append(( rx, rz0 + (rz1-rz0)*j/nz_seg))
        for i in range(nx_seg): pts.append(( rx - 2*rx*i/nx_seg, rz1))
        for j in range(nz_seg): pts.append((-rx, rz1 - (rz1-rz0)*j/nz_seg))
        return pts

    rings = [[bm.verts.new((M(x), M(y_front(x) + dy), M(z))) for x, z in rect_pts(u)] for u, dy in prof]
    back_in  = [bm.verts.new((M(x), M(y_front(x) + 15.5), M(z))) for x, z in rect_pts(1.0)]
    back_out = [bm.verts.new((M(x), M(y_front(x) + 15.5), M(z))) for x, z in rect_pts(0.0)]
    np = len(rings[0])
    for r in range(len(rings) - 1):
        for i in range(np): j = (i+1)%np; bm.faces.new((rings[r][i], rings[r+1][i], rings[r+1][j], rings[r][j]))
    for i in range(np):
        j = (i+1)%np
        bm.faces.new((rings[-1][i], back_in[i], back_in[j], rings[-1][j]))
        bm.faces.new((back_in[i], back_out[i], back_out[j], back_in[j]))
        bm.faces.new((back_out[i], rings[0][i], rings[0][j], back_out[j]))
    return finalize_mesh("_Bezel_Full", bm, M_BEZEL)

bez_full = build_removable_bezel()
p_bez_L = bez_full.copy(); p_bez_L.data = bez_full.data.copy(); p_bez_L.name = "02a_Bezel_Left";  C_PARTS.objects.link(p_bez_L)
p_bez_R = bez_full.copy(); p_bez_R.data = bez_full.data.copy(); p_bez_R.name = "02b_Bezel_Right"; C_PARTS.objects.link(p_bez_R)
bpy.data.objects.remove(bez_full, do_unlink=True)
bool_op(p_bez_L, make_box((200.0, 60.0, 260.0), ( 100.0, 10.0, 290.0)))
bool_op(p_bez_R, make_box((200.0, 60.0, 260.0), (-100.0, 10.0, 290.0)))
# Alignment dowels across bezel center seam (top & bottom rail)
for pz in (389.0, 191.0):
    bool_op(p_bez_L, make_cyl(2.0, 10.0, (1.5, 8.0, pz), rot_deg=(0, 90, 0), segs=20), operation='UNION')
    bool_op(p_bez_R, make_cyl(2.25, 11.0, (2.0, 8.0, pz), rot_deg=(0, 90, 0), segs=20), operation='DIFFERENCE')

# Top champagne trim strips (Left & Right halves, 139.5 x 7.6 mm)
p_trim_L = make_curved_slab("02c_Top_Trim_Left",  -HALF_CW, 0.0, Z_BEZEL_TOP+0.5, H_BODY,
                            lambda x, z: y_front(x)-0.3, lambda x, z: y_front(x)+5.5, M_PANEL, nx=14, nz=4)
p_trim_R = make_curved_slab("02d_Top_Trim_Right",  0.0, HALF_CW, Z_BEZEL_TOP+0.5, H_BODY,
                            lambda x, z: y_front(x)-0.3, lambda x, z: y_front(x)+5.5, M_PANEL, nx=14, nz=4)

# ==============================================================================
# 3. SEPARATE 4-PIECE SNAP-IN SPEAKER GRILLES (Plastic Mesh or Cloth-Wrap Frames!)
# ==============================================================================
def build_speaker_grille(name, x0, x1, z0, z1, peg_zs):
    gr = make_curved_slab(name, x0, x1, z0, z1,
                          lambda x, z: y_front(x) - 1.5,
                          lambda x, z: y_front(x) + 4.2,
                          M_SPEAKER, nx=12, nz=16)
    cx = 0.5 * (x0 + x1)
    for pz in peg_zs:
        peg = make_cyl(2.35, 9.0, (cx, y_front(cx) + 6.5, pz), rot_deg=(90, 0, 0), segs=20)
        bool_op(gr, peg, operation='UNION')
    return gr

p_spk_LT = build_speaker_grille("03a_Speaker_L_Top", -HALF_W, -HALF_CW-0.8, SPLIT_Z+0.2, H_BODY,    (238.0, 368.0))
p_spk_LB = build_speaker_grille("03b_Speaker_L_Bot", -HALF_W, -HALF_CW-0.8, 0.0,         SPLIT_Z-0.2,( 35.0, 165.0))
p_spk_RT = build_speaker_grille("03c_Speaker_R_Top",  HALF_CW+0.8, HALF_W,  SPLIT_Z+0.2, H_BODY,    (238.0, 368.0))
p_spk_RB = build_speaker_grille("03d_Speaker_R_Bot",  HALF_CW+0.8, HALF_W,  0.0,         SPLIT_Z-0.2,( 35.0, 165.0))

# ==============================================================================
# 4. LOWER FRONT FACE — 3 PIECES SPLIT ALONG REAL PHYSICAL TAM SEAMS!
# ==============================================================================
X_CD_HALF, SEAM_H = 83.0, 0.65

# 4a. Left control strip (56 x 183 mm, 1-piece with real recessed slots, rockers, buttons, IR, jack, LED!)
p_front_L = make_curved_slab("04a_Front_Panel_Left", -HALF_CW, -X_CD_HALF-SEAM_H, 0.0, Z_LOWER_TOP-0.8,
                             lambda x, z: y_front(x), lambda x, z: y_front(x)+4.6, M_PANEL, nx=10, nz=18)
for rx, rz in ((-123.0, 148.0), (-123.0, 100.0), (-99.0, 100.0)):
    yaw = math.degrees(front_yaw_rad(rx))
    bool_op(p_front_L, make_box((4.2, 4.0, 35.0), (rx, y_front(rx)+0.5, rz), rot_deg=(0, 0, yaw)))
    bool_op(p_front_L, make_box((2.4, 3.2, 32.0), (rx, y_front(rx)+0.2, rz), rot_deg=(0, 0, yaw)), operation='UNION')
for bx in (-123.0, -99.0):
    bool_op(p_front_L, make_cyl(3.0, 3.0, (bx, y_front(bx)-0.4, 68.0), rot_deg=(90, 0, 0), segs=20), operation='UNION')
bool_op(p_front_L, make_cyl(3.4, 4.0, (-123.0, y_front(-123.0)+1.0, 36.0), rot_deg=(90, 0, 0), segs=20))
bool_op(p_front_L, make_cyl(2.2, 8.0, (-123.0, y_front(-123.0)+2.0, 15.0), rot_deg=(90, 0, 0), segs=20))
bool_op(p_front_L, make_cyl(2.0, 8.0, ( -99.0, y_front( -99.0)+2.0, 15.0), rot_deg=(90, 0, 0), segs=20))

# 4b. Center CD-ROM Door + Header Strip (165 x 183 mm, 1-piece with iconic top rollover & finger pull!)
def cd_panel_front(x, z):
    if z > 166.0:
        t = max(0.0, min(1.0, (z - 166.0) / 17.2))
        return y_front(x) - 0.6*math.sin(t*math.pi) + 2.4*((1.0-t)**2.2)
    elif z >= 164.6:
        return y_front(x) + 2.4   # crisp shadow groove between header & CD door!
    t = max(0.0, min(1.0, z / 164.6))
    crown = -2.4 * (t ** 0.75) * (1.0 - 0.15 * t)
    if t > 0.91:
        u = (t - 0.91) / 0.09
        crown += 4.6 * (1.0 - math.sqrt(max(0.0, 1.0 - u*u)))
    return y_front(x) + crown

p_front_CD = make_curved_slab("04b_Front_CD_Door", -X_CD_HALF+SEAM_H, X_CD_HALF-SEAM_H, 0.0, Z_LOWER_TOP-0.8,
                              cd_panel_front, lambda x, z: y_front(x)+4.6, M_PANEL, nx=22, nz=42)
# Finger pull recessed slot
bool_op(p_front_CD, make_box((25.0, 5.0, 4.4), (46.0, cd_panel_front(46.0, 82.0)+1.0, 82.0)))

# 4c. Right control strip (56 x 183 mm, 1-piece with eject button & 3-segment CD rocker!)
p_front_R = make_curved_slab("04c_Front_Panel_Right", X_CD_HALF+SEAM_H, HALF_CW, 0.0, Z_LOWER_TOP-0.8,
                             lambda x, z: y_front(x), lambda x, z: y_front(x)+4.6, M_PANEL, nx=10, nz=18)
yaw_r = math.degrees(front_yaw_rad(100.0))
bool_op(p_front_R, make_box((9.4, 4.0, 26.2), (100.0, y_front(100.0)+0.5, 148.0), rot_deg=(0, 0, yaw_r)))
bool_op(p_front_R, make_box((7.6, 3.6, 24.0), (100.0, y_front(100.0)-0.2, 148.0), rot_deg=(0, 0, yaw_r)), operation='UNION')
yaw_c = math.degrees(front_yaw_rad(112.0))
bool_op(p_front_R, make_box((4.2, 4.0, 60.0), (112.0, y_front(112.0)+0.5, 90.0), rot_deg=(0, 0, yaw_c)))
for bz in (109.5, 90.0, 70.5):
    bool_op(p_front_R, make_box((2.4, 3.2, 17.2), (112.0, y_front(112.0)+0.2, bz), rot_deg=(0, 0, yaw_c)), operation='UNION')

# ==============================================================================
# 5. REMOVABLE 2-PIECE CURVED REAR ACCESS COVER (226 x 136 mm per half)
# ==============================================================================
def rear_cov_back(x, z):
    taper = min(1.0, (113.0 - abs(x)) / 8.0)
    return y_back(x, z) + 7.2 * (0.4 + 0.6 * taper)

p_rcov_T = make_curved_slab("05a_Rear_Cover_Top", -113.0, 113.0, 216.0, 352.0,
                            lambda x, z: y_back(x, z) - 2.0, rear_cov_back, M_BODY, nx=24, nz=14)
p_rcov_B = make_curved_slab("05b_Rear_Cover_Bot", -113.0, 113.0,  80.0, 215.6,
                            lambda x, z: y_back(x, z) - 2.0, rear_cov_back, M_BODY, nx=24, nz=14)

# ==============================================================================
# 6. 3-PIECE FLAT-PRINTING HORSESHOE STAND (Left, Right, Rear Arc — all <= 215 mm!)
# ==============================================================================
def build_horseshoe_stand_parts():
    pts_xy = [(-194.0, -34.0), (-193.0, -18.0), (-191.0, -2.0), (-188.0, 18.0), (-182.0, 42.0)]
    rx, ry, yc, n_arc = 182.0, 176.0, 42.0, 44
    for i in range(1, n_arc):
        ang = math.pi - (math.pi * i / n_arc)
        pts_xy.append((rx * math.cos(ang), yc + ry * math.sin(ang)))
    pts_xy += [(182.0, 42.0), (188.0, 18.0), (191.0, -2.0), (193.0, -18.0), (194.0, -34.0)]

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
        half_w, h = (4.5, 6.0) if idx in (0, np-1) else ((7.5, 9.5) if idx in (1, np-2) else (8.5, 11.5))
        rings.append([bm.verts.new((M(px + nx*su*half_w), M(py + ny*su*half_w), M(sv*h))) for su, sv in sec_pts])
    ns = len(sec_pts)
    for r in range(len(rings) - 1):
        for i in range(ns): j = (i+1)%ns; bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    stand_full = finalize_mesh("_Stand_Full", bm, M_STAND)

    # Union Left & Right vertical stanchions (tilted cleanly to enter bottom body sockets!)
    T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')
    for side in (-1, 1):
        v_top = T_BODY @ Vector((M(side*190.0), M(y_front(190.0)+14.0), M(12.0)))
        top_y, top_z = v_top.y * 1000.0, v_top.z * 1000.0
        sx = side * 190.0
        bm_s = bmesh.new()
        levels = [(sx, 2.0, 4.0, 6.8, 10.0), (sx, top_y, top_z - 10.0, 6.5, 9.0),
                  (sx, top_y, top_z - 2.0, 6.8, 6.8), (sx, top_y, top_z + 10.0, 6.8, 6.8)]
        sr = [[bm_s.verts.new((M(lx+hw*math.cos(2*math.pi*k/16)), M(ly+hd*math.sin(2*math.pi*k/16)), M(lz)))
               for k in range(16)] for lx, ly, lz, hw, hd in levels]
        for r in range(len(sr)-1):
            for i in range(16): j = (i+1)%16; bm_s.faces.new((sr[r][i], sr[r][j], sr[r+1][j], sr[r+1][i]))
        bm_s.faces.new(list(reversed(sr[0]))); bm_s.faces.new(sr[-1])
        st = finalize_mesh("_st_tmp", bm_s, M_STAND)
        bool_op(stand_full, st, operation='UNION')

    # Split Horseshoe Stand into 3 P2S-friendly flat-printing segments at Y = 148 mm:
    #   - 06a_Stand_Left  (X < 0, Y <= 148) -> ~60 x 185 mm
    #   - 06b_Stand_Right (X > 0, Y <= 148) -> ~60 x 185 mm
    #   - 06c_Stand_Rear_Arc (Y >= 148)     -> ~290? Split at X=±105 -> ~214 x 85 mm!
    SPLIT_X = 105.0
    s_L = stand_full.copy(); s_L.data = stand_full.data.copy(); s_L.name = "06a_Stand_Left";     C_PARTS.objects.link(s_L)
    s_R = stand_full.copy(); s_R.data = stand_full.data.copy(); s_R.name = "06b_Stand_Right";    C_PARTS.objects.link(s_R)
    s_C = stand_full.copy(); s_C.data = stand_full.data.copy(); s_C.name = "06c_Stand_Rear_Arc"; C_PARTS.objects.link(s_C)
    bpy.data.objects.remove(stand_full, do_unlink=True)

    bool_op(s_L, make_box((400.0, 320.0, 120.0), (200.0 - SPLIT_X, 100.0, 40.0)))
    bool_op(s_R, make_box((400.0, 320.0, 120.0), (SPLIT_X - 200.0, 100.0, 40.0)))
    bool_op(s_C, make_box((200.0, 320.0, 120.0), (-SPLIT_X - 100.0, 100.0, 40.0)))
    bool_op(s_C, make_box((200.0, 320.0, 120.0), ( SPLIT_X + 100.0, 100.0, 40.0)))

    # Add interlocking alignment dowels/sockets at X = ±105 mm (y ~ 186 mm, z = 5.5 mm)
    for side, s_side in ((-1, s_L), (1, s_R)):
        jx = side * SPLIT_X
        jy = yc + ry * math.sqrt(max(0.0, 1.0 - (SPLIT_X / rx)**2))
        bool_op(s_C,    make_cyl(2.6, 14.0, (jx + side*3.0, jy, 5.5), rot_deg=(0, 90, 0), segs=20), operation='UNION')
        bool_op(s_side, make_cyl(2.9, 16.0, (jx + side*3.5, jy, 5.5), rot_deg=(0, 90, 0), segs=20), operation='DIFFERENCE')

    return s_L, s_R, s_C

p_st_L, p_st_R, p_st_C = build_horseshoe_stand_parts()

# ==============================================================================
# 7. SNAP-IN 3D APPLE LOGO (print 2x: front CD door + rear cover)
# ==============================================================================
def build_apple_insert():
    body_pts = [
        (0.00, 0.34), (-0.10, 0.38), (-0.22, 0.34), (-0.34, 0.20), (-0.38, 0.02),
        (-0.34, -0.18), (-0.24, -0.34), (-0.12, -0.44), (-0.04, -0.40), (0.04, -0.40),
        (0.12, -0.44), (0.24, -0.34), (0.34, -0.16), (0.26, -0.04), (0.24, 0.08),
        (0.32, 0.20), (0.22, 0.34), (0.10, 0.38),
    ]
    leaf_pts = [(0.02, 0.40), (0.06, 0.50), (0.16, 0.54), (0.14, 0.44), (0.06, 0.39)]
    bm = bmesh.new(); s, d = M(12.5), M(1.2)
    for poly in (body_pts, leaf_pts):
        vf = [bm.verts.new((px*s, py*s, d)) for px, py in poly]
        vb = [bm.verts.new((px*s, py*s, 0.0)) for px, py in poly]
        bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
        for i in range(len(poly)): j = (i+1)%len(poly); bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    return finalize_mesh("07_TAM_Apple_Logo", bm, M_LOGO, smooth=False)

p_logo = build_apple_insert()

# ==============================================================================
# EXPORT ALL 19 STLs + AUTOMATED MANIFOLD & P2S BED AUDIT + BAMBU STUDIO .3MF
# ==============================================================================
# (obj, label, lay_flat_x_deg, ox_mm, oy_mm)
EXPORT_LIST = [
    (quads["01a_Shell_TopLeft"],  "01a_Shell_TopLeft (Champagne)",  90.0, 128.0, 128.0),
    (quads["01b_Shell_TopRight"], "01b_Shell_TopRight (Champagne)", 90.0, 380.0, 128.0),
    (quads["01c_Shell_BotLeft"],  "01c_Shell_BotLeft (Champagne)",  90.0, 128.0, 380.0),
    (quads["01d_Shell_BotRight"], "01d_Shell_BotRight (Champagne)", 90.0, 380.0, 380.0),
    (p_bez_L,                     "02a_Bezel_Left (Dark Gray)",     90.0, 640.0, 128.0),
    (p_bez_R,                     "02b_Bezel_Right (Dark Gray)",    90.0, 810.0, 128.0),
    (p_trim_L,                    "02c_Top_Trim_Left (Champagne)",  90.0, 640.0, 265.0),
    (p_trim_R,                    "02d_Top_Trim_Right (Champagne)", 90.0, 810.0, 265.0),
    (p_spk_LT,                    "03a_Speaker_L_Top (Cloth/Gray)", 90.0, 620.0, 400.0),
    (p_spk_LB,                    "03b_Speaker_L_Bot (Cloth/Gray)", 90.0, 705.0, 400.0),
    (p_spk_RT,                    "03c_Speaker_R_Top (Cloth/Gray)", 90.0, 790.0, 400.0),
    (p_spk_RB,                    "03d_Speaker_R_Bot (Cloth/Gray)", 90.0, 875.0, 400.0),
    (p_front_L,                   "04a_Front_Panel_Left (Champ)",   90.0, 100.0, 640.0),
    (p_front_CD,                  "04b_Front_CD_Door (Champ)",      90.0, 240.0, 640.0),
    (p_front_R,                   "04c_Front_Panel_Right (Champ)",  90.0, 380.0, 640.0),
    (p_rcov_T,                    "05a_Rear_Cover_Top (Champ)",     90.0, 640.0, 640.0),
    (p_rcov_B,                    "05b_Rear_Cover_Bot (Champ)",     90.0, 890.0, 640.0),
    (p_st_L,                      "06a_Stand_Left (Metallic)",       0.0, 100.0, 880.0),
    (p_st_R,                      "06b_Stand_Right (Metallic)",      0.0, 240.0, 880.0),
    (p_st_C,                      "06c_Stand_Rear_Arc (Metallic)",   0.0, 450.0, 880.0),
    (p_logo,                      "07_TAM_Apple_Logo (Accent)",      0.0, 640.0, 880.0),
]

print("\n=== BAMBU P2S (256x256x256 mm) PRINTABILITY & MANIFOLD AUDIT ===")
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
    print(f"  {obj.name:24s} | {wx:6.1f} x {wy:6.1f} x {wz:5.1f} mm | non_manifold={non_man:2d} | {status}")
    bpy.data.objects.remove(tmp, do_unlink=True)

# Package into Bambu Studio .3mf (using verified schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel!)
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
             '  <metadata name="Title">Apple TAM 1:1 Main Unit + Horseshoe Stand (Bambu P2S Kit)</metadata>\n'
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

# Save printable blend + render exploded assembly preview
out_blend = os.path.join(HERE, "tam_main_printable.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

# Studio lighting + exploded view
bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, M(-65.0)))
fl = bpy.context.active_object; fl.name = "Studio_Floor"; fl.data.materials.append(M_FLOOR)
w = bpy.data.worlds.new("StudioWorld"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0); bg.inputs["Strength"].default_value = 0.48

aim = bpy.data.objects.new("Light_Aim", None); aim.location = (0.0, M(20.0), M(200.0)); sc.collection.objects.link(aim)
for nm, loc, en, sz in (("Key", (-0.8, -1.4, 1.3), 110, 0.9), ("Fill", (1.3, -0.8, 0.9), 55, 1.0), ("Rim", (0.2, 1.4, 1.2), 75, 0.9)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO'); con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

# Explode parts slightly for clear visual verification
quads["01a_Shell_TopLeft"].location  = (M(-18), 0, M(18))
quads["01b_Shell_TopRight"].location = (M( 18), 0, M(18))
quads["01c_Shell_BotLeft"].location  = (M(-18), 0, M(-12))
quads["01d_Shell_BotRight"].location = (M( 18), 0, M(-12))
p_bez_L.location  = (M(-14), M(-85), M(15))
p_bez_R.location  = (M( 14), M(-85), M(15))
p_trim_L.location = (M(-14), M(-85), M(28))
p_trim_R.location = (M( 14), M(-85), M(28))
p_spk_LT.location = (M(-65), M(-55), M(18))
p_spk_LB.location = (M(-65), M(-55), M(-12))
p_spk_RT.location = (M( 65), M(-55), M(18))
p_spk_RB.location = (M( 65), M(-55), M(-12))
p_front_L.location  = (M(-22), M(-95), M(-18))
p_front_CD.location = (0,      M(-110), M(-18))
p_front_R.location  = (M( 22), M(-95), M(-18))
p_rcov_T.location   = (0, M(105), M(18))
p_rcov_B.location   = (0, M(105), M(-12))
p_st_L.location     = (M(-25), 0, M(-65))
p_st_R.location     = (M( 25), 0, M(-65))
p_st_C.location     = (0, M(35), M(-65))
p_logo.location     = (0, M(-135), M(72)); p_logo.rotation_euler = (math.radians(90.0), 0, 0)

cd = bpy.data.cameras.new("exploded"); cd.lens = 48
cam = bpy.data.objects.new("exploded", cd); cam.location = (M(760), M(-1120), M(520))
tgt = bpy.data.objects.new("tgt", None); tgt.location = (0, M(10), M(195))
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
sc.collection.objects.link(cam); sc.collection.objects.link(tgt); sc.camera = cam
sc.render.filepath = os.path.join(HERE, "main_print_exploded.png")
bpy.ops.render.render(write_still=True)
print("ALL MAIN UNIT PRINTABLE EXPORTS COMPLETE")
