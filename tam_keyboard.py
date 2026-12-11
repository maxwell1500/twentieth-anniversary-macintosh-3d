"""Apple Twentieth Anniversary Macintosh (1997) — 1:1 3D-printable ADB Keyboard + Trackpad.

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_keyboard.py

References:
  - references/images/crop-kb-berlin.jpg (docked trackpad configuration + proportions)
  - references/images/crop-kb-prague.jpg (exact 76-key ANSI layout + curved bezel + leather grain)
  - references/images/flip-010.jpg, flip-018.jpg (true top-down plan curves)
  - Service Source dimensions: ~292 mm rear width (flaring to ~314 mm at front palm rest)
    x 207 mm total depth x 25 mm rear height.

Coordinate convention:
  - X: right (+X) / left (-X), symmetric about X=0
  - Y: back/toward TAM (+Y) / front/toward user (-Y), palm-rest front edge near Y=-103.5 mm
  - Z: up (+Z), desk plane at Z=0
  - All dimensions in mm, converted to meters via M().
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))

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
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.view_settings.exposure = -0.10
sc.render.resolution_x, sc.render.resolution_y = 1200, 900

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
            b.inputs["Coat Roughness"].default_value = 0.22
        except KeyError:
            pass
    return m

M_CHASSIS   = mat("kb_champagne",   "#6E6251", rough=0.32, metal=0.36, coat=0.14)
M_BASE      = mat("kb_base_dark",   "#100F0F", rough=0.62, metal=0.04)
M_KEYCAP    = mat("kb_keycap",      "#0D0C0C", rough=0.46, metal=0.02, coat=0.0)
M_TRACK_BOD = mat("trackpad_body",  "#121111", rough=0.52, metal=0.03, coat=0.0)
M_TRACK_PAD = mat("trackpad_touch", "#0C0C0C", rough=0.44, metal=0.02, coat=0.0)
M_LEGEND    = mat("key_legend",     "#EAE7E0", rough=0.40, metal=0.0)
M_FLOOR     = mat("floor",          "#C2BEB8", rough=0.88, metal=0.0)

for _dm in (M_KEYCAP, M_TRACK_BOD, M_TRACK_PAD):
    try:
        _dm.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.22
    except KeyError:
        pass

# Pebbled Italian black-charcoal leather shader (procedural micro-bump for renders; mesh stays smooth for printing)
M_LEATHER = bpy.data.materials.new("kb_leather")
M_LEATHER.use_nodes = True
_lnt = M_LEATHER.node_tree
_lb = _lnt.nodes["Principled BSDF"]
_lb.inputs["Base Color"].default_value = (*lin("#0B0A0A"), 1.0)
_lb.inputs["Roughness"].default_value = 0.58
_lb.inputs["Metallic"].default_value = 0.0
try:
    _lb.inputs["Specular IOR Level"].default_value = 0.24
    _lb.inputs["Coat Weight"].default_value = 0.0
except KeyError:
    pass
_ltc = _lnt.nodes.new("ShaderNodeTexCoord")
_lvor = _lnt.nodes.new("ShaderNodeTexVoronoi")
_lvor.inputs["Scale"].default_value = 280.0
_lvor.feature = 'F1'
_lnoi = _lnt.nodes.new("ShaderNodeTexNoise")
_lnoi.inputs["Scale"].default_value = 70.0
_lnoi.inputs["Detail"].default_value = 5.0
_lmix = _lnt.nodes.new("ShaderNodeMix")
_lmix.data_type = 'FLOAT'
_lmix.inputs["Factor"].default_value = 0.45
_lbmp = _lnt.nodes.new("ShaderNodeBump")
_lbmp.inputs["Strength"].default_value = 0.24
_lbmp.inputs["Distance"].default_value = 0.0006
_lnt.links.new(_ltc.outputs["Object"], _lvor.inputs["Vector"])
_lnt.links.new(_ltc.outputs["Object"], _lnoi.inputs["Vector"])
_lnt.links.new(_lvor.outputs["Distance"], _lmix.inputs["A"])
_lnt.links.new(_lnoi.outputs["Fac"], _lmix.inputs["B"])
_lnt.links.new(_lmix.outputs["Result"], _lbmp.inputs["Height"])
_lnt.links.new(_lbmp.outputs["Normal"], _lb.inputs["Normal"])

M_APPLE_BANDS = [
    mat("apple_green",  "#61BB46", rough=0.22, coat=0.5),
    mat("apple_yellow", "#FDB827", rough=0.22, coat=0.5),
    mat("apple_orange", "#F5821F", rough=0.22, coat=0.5),
    mat("apple_red",    "#E03A3E", rough=0.22, coat=0.5),
    mat("apple_purple", "#963D97", rough=0.22, coat=0.5),
    mat("apple_blue",   "#009DDC", rough=0.22, coat=0.5),
]

# ---------------- collections ----------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

C_CHASSIS  = make_coll("01_KB_Chassis")
C_KEYS     = make_coll("02_Keycaps")
C_PALM     = make_coll("03_Palm_Rest_Wings")
C_TRACKPAD = make_coll("04_Trackpad_Module")
C_LOGO     = make_coll("05_Logo_3D")
C_LEGENDS  = make_coll("06_Key_Legends_Optional")

# ---------------- parametric keyboard geometry (mm) ----------------
# Y coordinates (total depth = 207 mm: rear +103.5 -> palm front -103.5)
Y_REAR_EDGE =  103.5   # rear top edge at x=0 (bows back +5 mm vs corners)
Y_SEAM_MID  =  -30.5   # junction between champagne chassis and leather palm rest (134 mm chassis depth)
Y_FRONT_MID = -103.5   # front edge of leather palm rest at x=0 (73 mm palm rest depth)

# Widths: true 1:1 ~292 mm width (nearly parallel sides matching flip-010.jpg, subtle 2 mm taper per side)
W_REAR  = 290.0   # 290 mm at rear edge
W_SEAM  = 292.0   # 292 mm at palm-rest junction (exact Apple spec!)
W_FRONT = 294.0   # 294 mm at front edge of palm rest

def half_width_at_y(y):
    """Smoothly tapered half-width along Y (trapezoidal plan silhouette)."""
    if y >= Y_SEAM_MID:
        t = (Y_REAR_EDGE - y) / (Y_REAR_EDGE - Y_SEAM_MID)
        t = max(0.0, min(1.0, t))
        return 0.5 * (W_REAR + (W_SEAM - W_REAR) * t)
    else:
        t = (Y_SEAM_MID - y) / (Y_SEAM_MID - Y_FRONT_MID)
        t = max(0.0, min(1.0, t))
        return 0.5 * (W_SEAM + (W_FRONT - W_SEAM) * t)

def y_rear_curve(u):
    """Rear edge curve (u in [-1..1]): bows gently backward (+4.5 mm) at center."""
    return Y_REAR_EDGE - 4.5 * (u * u)

def y_seam_curve(u):
    """Chassis/palm-rest seam curve (u in [-1..1]): bows gently forward (-4.5 mm) at center."""
    return Y_SEAM_MID + 4.5 * (u * u)

def y_front_curve(u):
    """Palm-rest front edge curve (u in [-1..1]): bows gently forward (-5.0 mm) at center."""
    return Y_FRONT_MID + 5.0 * (u * u)

# Typing plane slope: rises cleanly from z=11.8 mm at seam (y=-30.5) to z=24.8 mm at rear (exact 25 mm spec!)
Z_SEAM_TOP = 11.8
Z_REAR_TOP = 24.8
SLOPE_RAD = math.atan2(Z_REAR_TOP - Z_SEAM_TOP, Y_REAR_EDGE - Y_SEAM_MID)

def z_chassis_top(y):
    t = (y - Y_SEAM_MID) / (Y_REAR_EDGE - Y_SEAM_MID)
    return Z_SEAM_TOP + (Z_REAR_TOP - Z_SEAM_TOP) * t

# ---------------- mesh helpers ----------------
def finalize_mesh(name, bm, material, coll, smooth=True, bevel_mm=0.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    if bevel_mm > 0.0:
        md = obj.modifiers.new("Bevel", 'BEVEL')
        md.width = M(bevel_mm)
        md.segments = 2
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(38)
    if smooth:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(36))
        except Exception:
            for p in me.polygons:
                p.use_smooth = True
        obj.select_set(False)
    return obj

def make_grid_solid(name, nu, nv, pt_top_fn, pt_bot_fn, material, coll, bevel_mm=0.0):
    """Watertight solid lofted over a (u, v) in [0..1]x[0..1] surface grid."""
    bm = bmesh.new()
    tv = [[bm.verts.new(tuple(M(c) for c in pt_top_fn(i/nu, j/nv))) for i in range(nu+1)] for j in range(nv+1)]
    bv = [[bm.verts.new(tuple(M(c) for c in pt_bot_fn(i/nu, j/nv))) for i in range(nu+1)] for j in range(nv+1)]

    for j in range(nv):
        for i in range(nu):
            bm.faces.new((tv[j][i], tv[j][i+1], tv[j+1][i+1], tv[j+1][i]))
            bm.faces.new((bv[j][i], bv[j+1][i], bv[j+1][i+1], bv[j][i+1]))
    for i in range(nu):
        bm.faces.new((tv[0][i], bv[0][i], bv[0][i+1], tv[0][i+1]))
        bm.faces.new((tv[nv][i], tv[nv][i+1], bv[nv][i+1], bv[nv][i]))
    for j in range(nv):
        bm.faces.new((tv[j][0], tv[j+1][0], bv[j+1][0], bv[j][0]))
        bm.faces.new((tv[j][nu], bv[j][nu], bv[j+1][nu], tv[j+1][nu]))

    return finalize_mesh(name, bm, material, coll, smooth=True, bevel_mm=bevel_mm)

# ==============================================================================
# 1. CHAMPAGNE KEYBOARD CHASSIS (crisp perimeter bezel around rectangular key well)
# ==============================================================================
WELL_X = 140.5    # 281 mm crisp rectangular key-well width -> sleek ~5 mm side bezels!
WELL_Y0 = -19.5   # front edge of key well
WELL_Y1 =  84.0   # back edge of key well (103.5 mm deep)

def chassis_xy(fu, fv):
    u = -1.0 + 2.0 * fu
    y0 = y_seam_curve(u)
    y1 = y_rear_curve(u)
    y = y0 + (y1 - y0) * fv
    hw = half_width_at_y(y)
    return u * hw, y

def build_clean_chassis_frame():
    """Single watertight curved trapezoidal chassis with a razor-sharp rectangular key well."""
    bm = bmesh.new()
    nx_seg = 36
    ny_seg = 22

    # Build matching outer perimeter (curved trapezoid) and inner perimeter (crisp rectangle)
    outer_xy = []
    inner_xy = []
    # Front edge (left -> right)
    for i in range(nx_seg):
        t = i / nx_seg
        u = -1.0 + 2.0 * t
        oy = y_seam_curve(u)
        outer_xy.append((u * half_width_at_y(oy), oy))
        inner_xy.append((-WELL_X + 2.0 * WELL_X * t, WELL_Y0))
    # Right edge (front -> rear)
    for j in range(ny_seg):
        t = j / ny_seg
        oy = y_seam_curve(1.0) + (y_rear_curve(1.0) - y_seam_curve(1.0)) * t
        outer_xy.append((half_width_at_y(oy), oy))
        inner_xy.append((WELL_X, WELL_Y0 + (WELL_Y1 - WELL_Y0) * t))
    # Rear edge (right -> left)
    for i in range(nx_seg):
        t = i / nx_seg
        u = 1.0 - 2.0 * t
        oy = y_rear_curve(u)
        outer_xy.append((u * half_width_at_y(oy), oy))
        inner_xy.append((WELL_X - 2.0 * WELL_X * t, WELL_Y1))
    # Left edge (rear -> front)
    for j in range(ny_seg):
        t = j / ny_seg
        oy = y_rear_curve(-1.0) + (y_seam_curve(-1.0) - y_rear_curve(-1.0)) * t
        outer_xy.append((-half_width_at_y(oy), oy))
        inner_xy.append((-WELL_X, WELL_Y1 - (WELL_Y1 - WELL_Y0) * t))

    n_p = len(outer_xy)
    def top_z_outer(x, y):
        z = z_chassis_top(y)
        # Soft rollover along very rear edge
        if y > 92.0:
            rt = min(1.0, (y - 92.0) / 11.5)
            z -= 1.6 * (rt * rt)
        return z

    r_out_top = [bm.verts.new((M(x), M(y), M(top_z_outer(x, y)))) for x, y in outer_xy]
    r_in_top  = [bm.verts.new((M(x), M(y), M(z_chassis_top(y))))  for x, y in inner_xy]
    r_in_bot  = [bm.verts.new((M(x), M(y), M(z_chassis_top(y) - 4.8))) for x, y in inner_xy]
    r_out_bot = [bm.verts.new((M(x * 0.985), M(y), M(4.0))) for x, y in outer_xy]
    r_mid_bot = [bm.verts.new((M(x), M(y), M(4.0))) for x, y in inner_xy]

    for i in range(n_p):
        j = (i + 1) % n_p
        # Top bezel surface
        bm.faces.new((r_out_top[i], r_out_top[j], r_in_top[j], r_in_top[i]))
        # Crisp vertical inner key-well wall
        bm.faces.new((r_in_top[i], r_in_top[j], r_in_bot[j], r_in_bot[i]))
        # Outer sloped perimeter wall
        bm.faces.new((r_out_bot[i], r_out_bot[j], r_out_top[j], r_out_top[i]))
        # Underside frame ring
        bm.faces.new((r_mid_bot[i], r_mid_bot[j], r_out_bot[j], r_out_bot[i]))
        # Inner cavity bottom connector
        bm.faces.new((r_in_bot[i], r_in_bot[j], r_mid_bot[j], r_mid_bot[i]))

    return finalize_mesh("KB_Top_Chassis", bm, M_CHASSIS, C_CHASSIS, smooth=True, bevel_mm=0.9)

build_clean_chassis_frame()

# Dark key-well floor plate (cleanly visible between keycap gaps)
def well_top(fu, fv):
    x = -WELL_X + 2.0 * WELL_X * fu
    y = WELL_Y0 + (WELL_Y1 - WELL_Y0) * fv
    return (x, y, z_chassis_top(y) - 3.6)

def well_bot(fu, fv):
    x = -WELL_X + 2.0 * WELL_X * fu
    y = WELL_Y0 + (WELL_Y1 - WELL_Y0) * fv
    return (x, y, 4.5)

make_grid_solid("KB_KeyWell_Floor", 24, 16, well_top, well_bot, M_BASE, C_CHASSIS, bevel_mm=0.0)

# Recessed dark under-belly base plate resting flat on desk (Z=0.5..4.5 mm) + rear rubber feet
def base_top(fu, fv):
    x, y = chassis_xy(fu, fv)
    return (x * 0.94, y * 0.95 + 2.0, 5.0)

def base_bot(fu, fv):
    x, y = chassis_xy(fu, fv)
    return (x * 0.91, y * 0.92 + 2.0, 1.2)

make_grid_solid("KB_Base_Tray", 28, 16, base_top, base_bot, M_BASE, C_CHASSIS, bevel_mm=0.8)

# Four low-profile rubber feet touching Z=0
for fx, fy in ((-120.0, 86.0), (120.0, 86.0), (-126.0, -18.0), (126.0, -18.0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=M(7.0), depth=M(2.0), location=(M(fx), M(fy), M(1.0)), vertices=24)
    ft = bpy.context.active_object
    ft.name = f"KB_Foot_{int(fx)}_{int(fy)}"
    ft.data.materials.append(M_BASE)
    for c in ft.users_collection: c.objects.unlink(ft)
    C_CHASSIS.objects.link(ft)

# Rear center ADB cable strain-relief grommet (y=+103.5, z=11)
bpy.ops.mesh.primitive_cylinder_add(radius=M(4.2), depth=M(10.0), location=(0.0, M(Y_REAR_EDGE + 3.0), M(11.0)),
                                    rotation=(math.radians(90.0), 0.0, 0.0), vertices=24)
grom = bpy.context.active_object
grom.name = "KB_ADB_Grommet"
grom.data.materials.append(M_BASE)
for c in grom.users_collection: grom.users_collection[0].objects.unlink(grom)
C_CHASSIS.objects.link(grom)

# Load Apple-like condensed italic font (Arial Narrow Italic ~ Univers 57 Condensed Oblique)
FONT_PATH = r"C:\Windows\Fonts\ARIALNI.TTF"
KB_FONT = bpy.data.fonts.load(FONT_PATH) if os.path.exists(FONT_PATH) else None

# ==============================================================================
# 2. 76 SCULPTED KEYCAPS (exact Apple TAM ANSI layout from crop-kb-prague.jpg)
# ==============================================================================
# Each tuple: (width_in_units, bottom_legend, top_shifted_legend_or_None)
# Special glyph tokens: "@PWR", "@CMD", "@LEFT", "@RIGHT", "@DOWN", "@UP"
KB_ROWS = [
    # Row 0: half-height F-key row + wide Power key (sum = 14.5u)
    (11.0, [
        (1.0, "esc", None), (0.95, "F1", None), (0.95, "F2", None), (0.95, "F3", None),
        (0.95, "F4", None), (0.95, "F5", None), (0.95, "F6", None), (0.95, "F7", None),
        (0.95, "F8", None), (0.95, "F9", None), (0.95, "F10", None), (0.95, "F11", None),
        (0.95, "F12", None), (2.1, "@PWR", None),
    ]),
    # Row 1: Number row with dual-line shifted/unshifted legends (sum = 14.5u)
    (18.0, [
        (1.0, "`", "~"), (1.0, "1", "!"), (1.0, "2", "@"), (1.0, "3", "#"),
        (1.0, "4", "$"), (1.0, "5", "%"), (1.0, "6", "^"), (1.0, "7", "&"),
        (1.0, "8", "*"), (1.0, "9", "("), (1.0, "0", ")"), (1.0, "-", "_"),
        (1.0, "=", "+"), (1.5, "delete", None),
    ]),
    # Row 2: QWERTY row (sum = 14.5u)
    (18.0, [
        (1.5, "tab", None), (1.0, "Q", None), (1.0, "W", None), (1.0, "E", None),
        (1.0, "R", None), (1.0, "T", None), (1.0, "Y", None), (1.0, "U", None),
        (1.0, "I", None), (1.0, "O", None), (1.0, "P", None), (1.0, "[", "{"),
        (1.0, "]", "}"), (1.0, "\\", "|"),
    ]),
    # Row 3: ASDF row (sum = 14.5u)
    (18.0, [
        (1.75, "caps lock", None), (1.0, "A", None), (1.0, "S", None), (1.0, "D", None),
        (1.0, "F", None), (1.0, "G", None), (1.0, "H", None), (1.0, "J", None),
        (1.0, "K", None), (1.0, "L", None), (1.0, ";", ":"), (1.0, "'", '"'),
        (1.75, "return", None),
    ]),
    # Row 4: ZXCV row (sum = 14.5u)
    (18.0, [
        (2.25, "shift", None), (1.0, "Z", None), (1.0, "X", None), (1.0, "C", None),
        (1.0, "V", None), (1.0, "B", None), (1.0, "N", None), (1.0, "M", None),
        (1.0, ",", "<"), (1.0, ".", ">"), (1.0, "/", "?"), (2.25, "shift", None),
    ]),
    # Row 5: Exact TAM bottom row (ctrl 1.35, option 1.45, Apple/cmd 1.85, space 4.60, enter 1.25, 4 arrows = 14.5u)
    (18.0, [
        (1.35, "ctrl", None), (1.45, "option", None), (1.85, "@CMD", None),
        (4.60, "", None), (1.25, "enter", None),
        (1.0, "@LEFT", None), (1.0, "@RIGHT", None), (1.0, "@DOWN", None), (1.0, "@UP", None),
    ]),
]

def make_sculpted_keycap(name, w_mm, d_mm, h_mm, cx, cy, cz, is_space=False):
    """Build a tapered, subtly dished (or convex spacebar) watertight keycap mesh."""
    bm = bmesh.new()
    # 5x5 grid on top for smooth cylindrical dish; straight tapered skirt down to base
    nu, nv = 6, 6
    wb, db = w_mm * 0.5, d_mm * 0.5
    # Top face tapers inward ~1.6 mm on each side (authentic Apple low-profile scissor-key taper)
    wt = max(2.0, wb - 1.55)
    dt = max(2.0, db - 1.55)

    # Top grid vertices (local coords before slope transform)
    top_v = []
    for j in range(nv + 1):
        v_n = -1.0 + 2.0 * (j / nv)
        row = []
        for i in range(nu + 1):
            u_n = -1.0 + 2.0 * (i / nu)
            x = u_n * wt
            y = v_n * dt
            if is_space:
                # Spacebar is gently convex along Y
                dish = 0.65 * (1.0 - v_n * v_n)
            else:
                # Classic Apple cylindrical dish (dipped ~0.55 mm in center)
                dish = -0.55 * (1.0 - u_n * u_n) * (1.0 - 0.35 * v_n * v_n)
            row.append(bm.verts.new((M(x), M(y), M(h_mm + dish))))
        top_v.append(row)

    # Base perimeter ring (matches top perimeter count)
    perim_top = []
    perim_bot = []
    # Bottom edge (j=0, i=0..nu-1)
    for i in range(nu):
        u_n = -1.0 + 2.0 * (i / nu)
        perim_top.append(top_v[0][i])
        perim_bot.append(bm.verts.new((M(u_n * wb), M(-db), 0.0)))
    # Right edge (i=nu, j=0..nv-1)
    for j in range(nv):
        v_n = -1.0 + 2.0 * (j / nv)
        perim_top.append(top_v[j][nu])
        perim_bot.append(bm.verts.new((M(wb), M(v_n * db), 0.0)))
    # Top edge (j=nv, i=nu..1)
    for i in range(nu, 0, -1):
        u_n = -1.0 + 2.0 * (i / nu)
        perim_top.append(top_v[nv][i])
        perim_bot.append(bm.verts.new((M(u_n * wb), M(db), 0.0)))
    # Left edge (i=0, j=nv..1)
    for j in range(nv, 0, -1):
        v_n = -1.0 + 2.0 * (j / nv)
        perim_top.append(top_v[j][0])
        perim_bot.append(bm.verts.new((M(-wb), M(v_n * db), 0.0)))

    # Top faces
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((top_v[j][i], top_v[j][i+1], top_v[j+1][i+1], top_v[j+1][i]))
    # Skirt faces
    n_p = len(perim_top)
    for k in range(n_p):
        kn = (k + 1) % n_p
        bm.faces.new((perim_bot[k], perim_bot[kn], perim_top[kn], perim_top[k]))
    # Bottom cap
    bm.faces.new(list(reversed(perim_bot)))

    obj = finalize_mesh(name, bm, M_KEYCAP, C_KEYS, smooth=True, bevel_mm=0.45)
    # Place on sloped typing plane
    obj.matrix_world = Matrix.Translation((M(cx), M(cy), M(cz))) @ Matrix.Rotation(SLOPE_RAD, 4, 'X')
    return obj

def make_glyph_mesh(name, polys, mat_world):
    """Build crisp 3D extruded vector glyph mesh(es) on a keycap face."""
    bm = bmesh.new()
    d = M(0.14)
    for poly in polys:
        vf = [bm.verts.new((M(px), M(py),  d * 0.5)) for px, py in poly]
        vb = [bm.verts.new((M(px), M(py), -d * 0.5)) for px, py in poly]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(M_LEGEND)
    o = bpy.data.objects.new(name, me)
    C_LEGENDS.objects.link(o)
    o.matrix_world = mat_world
    return o

def add_rect_poly(cx, cy, w, h):
    return [(cx-w/2, cy-h/2), (cx+w/2, cy-h/2), (cx+w/2, cy+h/2), (cx-w/2, cy+h/2)]

def add_key_glyph(name, token, cx, cy, cz, kw, kd, h_mm):
    """Crisp custom Apple keycap symbols: @PWR, @CMD (Apple + cloverleaf), @LEFT/@RIGHT/@DOWN/@UP."""
    key_m = Matrix.Translation((M(cx), M(cy), M(cz))) @ Matrix.Rotation(SLOPE_RAD, 4, 'X')
    z_top = M(h_mm - 0.16)

    if token == "@PWR":
        # Left-pointing hollow-style power triangle on left side of top-right key
        lx = -(kw * 0.5 - 5.0)
        ly = 0.0
        tri = [(-1.8, 0.0), (1.4, -1.5), (1.4, 1.5)]
        make_glyph_mesh(name, [tri], key_m @ Matrix.Translation((M(lx), M(ly), z_top)))

    elif token == "@CMD":
        # Classic 1997 Apple Command key: Apple silhouette on bottom-left + ⌘ cloverleaf on bottom-right!
        lx = -(kw * 0.5 - 5.2)
        rx =  (kw * 0.5 - 5.5)
        ly = -(kd * 0.5 - 4.2)
        s = 4.2
        apple_body = [
            (0.00*s, 0.34*s), (-0.10*s, 0.38*s), (-0.22*s, 0.34*s), (-0.34*s, 0.20*s),
            (-0.38*s, 0.02*s), (-0.34*s, -0.18*s), (-0.24*s, -0.34*s), (-0.12*s, -0.44*s),
            (-0.04*s, -0.40*s), (0.04*s, -0.40*s), (0.12*s, -0.44*s), (0.24*s, -0.34*s),
            (0.34*s, -0.16*s), (0.26*s, -0.04*s), (0.24*s, 0.08*s), (0.32*s, 0.20*s),
            (0.22*s, 0.34*s), (0.10*s, 0.38*s),
        ]
        apple_leaf = [(0.02*s, 0.40*s), (0.06*s, 0.50*s), (0.16*s, 0.54*s), (0.14*s, 0.44*s), (0.06*s, 0.39*s)]
        make_glyph_mesh(name + "_Apple", [apple_body, apple_leaf],
                        key_m @ Matrix.Translation((M(lx), M(ly), z_top)))

        # Crisp ⌘ cloverleaf (4 corner loops + 2 vertical & 2 horizontal cross bars)
        t = 0.42
        a = 0.72
        b = 1.65
        cmd_polys = [
            add_rect_poly(0.0,  a, 2*b, t),   # top bar
            add_rect_poly(0.0, -a, 2*b, t),   # bottom bar
            add_rect_poly( a, 0.0, t, 2*b),   # right bar
            add_rect_poly(-a, 0.0, t, 2*b),   # left bar
            # 4 outer loop caps
            add_rect_poly( b - 0.15,  b - 0.15, 0.9, 0.9),
            add_rect_poly(-b + 0.15,  b - 0.15, 0.9, 0.9),
            add_rect_poly( b - 0.15, -b + 0.15, 0.9, 0.9),
            add_rect_poly(-b + 0.15, -b + 0.15, 0.9, 0.9),
        ]
        make_glyph_mesh(name + "_Clover", cmd_polys,
                        key_m @ Matrix.Translation((M(rx), M(ly), z_top)))

    elif token in ("@LEFT", "@RIGHT", "@DOWN", "@UP"):
        # Clean thin Apple arrow (shaft + sharp arrowhead), rotated per direction
        ang_map = {"@RIGHT": 0.0, "@UP": 90.0, "@LEFT": 180.0, "@DOWN": 270.0}
        ang = math.radians(ang_map[token])
        shaft = [(-2.2, -0.22), (1.2, -0.22), (1.2, 0.22), (-2.2, 0.22)]
        head  = [(0.9, -1.05), (2.4, 0.0), (0.9, 1.05)]
        lx = -(kw * 0.5 - 5.5)
        ly = -(kd * 0.5 - 4.6)
        rot_m = Matrix.Translation((M(lx), M(ly), z_top)) @ Matrix.Rotation(ang, 4, 'Z')
        make_glyph_mesh(name, [shaft, head], key_m @ rot_m)

def make_key_text(name, txt, cx, cy, cz, lx, ly, h_mm, size_mm):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = txt
    if KB_FONT is not None:
        cu.font = KB_FONT
    cu.size = M(size_mm)
    cu.align_x = 'LEFT'
    cu.align_y = 'BOTTOM'
    cu.extrude = M(0.08)
    o = bpy.data.objects.new(name, cu)
    local_m = (Matrix.Translation((M(cx), M(cy), M(cz)))
               @ Matrix.Rotation(SLOPE_RAD, 4, 'X')
               @ Matrix.Translation((M(lx), M(ly), M(h_mm + 0.03))))
    o.matrix_world = local_m
    cu.materials.append(M_LEGEND)
    C_LEGENDS.objects.link(o)

def make_key_legend(name, bot_txt, top_txt, cx, cy, cz, kw, kd, h_mm, is_frow=False):
    if not bot_txt:
        return
    if bot_txt.startswith("@"):
        add_key_glyph(name, bot_txt, cx, cy, cz, kw, kd, h_mm)
        return

    lx = -(kw * 0.5 - 3.3)
    if is_frow:
        # Half-height F-row: crisp 3.1 mm italic at left
        make_key_text(name, bot_txt, cx, cy, cz, lx, -(kd * 0.5 - 2.2), h_mm, 3.1)
    elif top_txt is not None:
        # Dual-line number/punctuation key: top shifted (3.5 mm) + bottom unshifted (3.8 mm)
        make_key_text(name + "_B", bot_txt, cx, cy, cz, lx, -(kd * 0.5 - 2.2), h_mm, 3.8)
        make_key_text(name + "_T", top_txt, cx, cy, cz, lx,  (kd * 0.5 - 6.0), h_mm, 3.5)
    elif len(bot_txt) > 1:
        # Modifier words (tab, caps lock, shift, ctrl, option, delete, return, enter): 3.2 mm italic
        make_key_text(name, bot_txt, cx, cy, cz, lx, -(kd * 0.5 - 2.3), h_mm, 3.2)
    else:
        # Alpha letters (Q..M): bold, crisp 5.1 mm Apple condensed italic at bottom-left!
        make_key_text(name, bot_txt, cx, cy, cz, lx, -(kd * 0.5 - 2.4), h_mm, 5.1)

KEY_SPAN_X = 278.0    # fits cleanly inside 281 mm key well with sleek ~1.5 mm inner margin
KEY_GAP    = 0.65     # tight, bold 1997 Apple key spacing (crop-kb-prague.jpg)
UNIT_MM    = KEY_SPAN_X / 14.5

y_cursor = WELL_Y1 - 1.5
for ri, (row_pitch, keys) in enumerate(KB_ROWS):
    cy = y_cursor - row_pitch * 0.5
    x_cursor = -KEY_SPAN_X * 0.5
    key_h = 6.0 if ri == 0 else 7.8
    for ki, (u_w, lbl_b, lbl_t) in enumerate(keys):
        kw = u_w * UNIT_MM - KEY_GAP
        kd = row_pitch - KEY_GAP
        cx = x_cursor + (u_w * UNIT_MM) * 0.5
        cz = z_chassis_top(cy) - 3.6
        is_sp = (ri == 5 and ki == 3)
        make_sculpted_keycap(f"Key_{ri}_{ki}", kw, kd, key_h, cx, cy, cz, is_space=is_sp)
        make_key_legend(f"Leg_{ri}_{ki}", lbl_b, lbl_t, cx, cy, cz, kw, kd, key_h, is_frow=(ri == 0))
        x_cursor += u_w * UNIT_MM
    y_cursor -= row_pitch

# ==============================================================================
# 3. 3-PIECE LEATHER PALM REST + REMOVABLE CENTER TRACKPAD MODULE
# ==============================================================================
# Tight hairline seams + full edge-to-edge trackpad click button (crop-kb-berlin.jpg)
SPLIT_U_L = -0.275   # ~-40.2 mm
SPLIT_U_R =  0.275   # ~+40.2 mm (~80 mm center trackpad module)
SEAM_GAP_U = 0.004   # tight ~0.6 mm hairline seam

def palm_xy(u, fv):
    """Map normalized (u in [-1..1], fv in [0=front .. 1=rear seam]) to (x, y) mm,
    with softly rounded outer front corners."""
    y0 = y_front_curve(u)
    y1 = y_seam_curve(u) - 0.6   # tight 0.6 mm seam against champagne chassis
    # Soft outer front corner rounding (|u| > 0.90 and fv < 0.14)
    if abs(u) > 0.88 and fv < 0.16:
        cu = (abs(u) - 0.88) / 0.12
        cv = (0.16 - fv) / 0.16
        corner = (cu * cv) ** 1.6
        y0 += 4.5 * corner
    y = y0 + (y1 - y0) * fv
    hw = half_width_at_y(y)
    return u * hw, y

def build_palm_wing(name, u0, u1):
    def top_fn(fu, fv):
        u = u0 + (u1 - u0) * fu
        x, y = palm_xy(u, fv)
        # Slopes gracefully from z=11.6 mm at chassis seam down to z=6.2 mm at front edge
        z_base = 6.2 + (11.6 - 6.2) * fv
        # Subtle soft wrapped-leather pillow crown
        pillow = 1.8 * (math.sin(fu * math.pi) ** 0.55) * (math.sin(fv * math.pi) ** 0.55)
        return (x, y, z_base + pillow)

    def bot_fn(fu, fv):
        u = u0 + (u1 - u0) * fu
        x, y = palm_xy(u, fv)
        return (x * 0.994, y, 0.8)

    return make_grid_solid(name, 22, 18, top_fn, bot_fn, M_LEATHER, C_PALM, bevel_mm=2.0)

build_palm_wing("Palm_Wing_Left",  -1.0, SPLIT_U_L - SEAM_GAP_U)
build_palm_wing("Palm_Wing_Right",  SPLIT_U_R + SEAM_GAP_U, 1.0)

# Removable Center Trackpad Module (upper housing fv=0.27..1.0 + full-width click button fv=0.0..0.258)
TP_U0 = SPLIT_U_L + SEAM_GAP_U
TP_U1 = SPLIT_U_R - SEAM_GAP_U

def trackpad_upper_top(fu, fv):
    u = TP_U0 + (TP_U1 - TP_U0) * fu
    vf = 0.272 + 0.728 * fv
    x, y = palm_xy(u, vf)
    z = 6.2 + (11.5 - 6.2) * vf
    # Crisp recess for the large square touch surface (thin sleek ~6 mm borders)
    if 0.10 < fu < 0.90 and 0.08 < fv < 0.90:
        z -= 1.0
    return (x, y, z)

def trackpad_upper_bot(fu, fv):
    u = TP_U0 + (TP_U1 - TP_U0) * fu
    vf = 0.272 + 0.728 * fv
    x, y = palm_xy(u, vf)
    return (x * 0.994, y, 0.8)

make_grid_solid("Trackpad_Module_Upper", 24, 20, trackpad_upper_top, trackpad_upper_bot, M_TRACK_BOD, C_TRACKPAD, bevel_mm=0.9)

# Distinct matte touch-pad insert plate sitting cleanly in the recess
def touchpad_top(fu, fv):
    u = (TP_U0 + 0.11 * (TP_U1 - TP_U0)) + (0.78 * (TP_U1 - TP_U0)) * fu
    vf = 0.34 + 0.58 * fv
    x, y = palm_xy(u, vf)
    z = 6.2 + (11.5 - 6.2) * vf - 0.65
    return (x, y, z)

def touchpad_bot(fu, fv):
    u = (TP_U0 + 0.11 * (TP_U1 - TP_U0)) + (0.78 * (TP_U1 - TP_U0)) * fu
    vf = 0.34 + 0.58 * fv
    x, y = palm_xy(u, vf)
    return (x, y, 4.0)

make_grid_solid("Trackpad_Touch_Surface", 12, 12, touchpad_top, touchpad_bot, M_TRACK_PAD, C_TRACKPAD, bevel_mm=0.35)

# Full edge-to-edge click button bar along bottom of trackpad module (exact match to crop-kb-berlin.jpg!)
def click_top(fu, fv):
    u = TP_U0 + (TP_U1 - TP_U0) * fu
    vf = 0.0 + 0.258 * fv
    x, y = palm_xy(u, vf)
    z = 6.2 + (11.5 - 6.2) * vf + 0.45 * math.sin(fv * math.pi)
    return (x, y, z)

def click_bot(fu, fv):
    u = TP_U0 + (TP_U1 - TP_U0) * fu
    vf = 0.0 + 0.258 * fv
    x, y = palm_xy(u, vf)
    return (x * 0.994, y, 0.8)

make_grid_solid("Trackpad_Click_Button", 18, 10, click_top, click_bot, M_TRACK_BOD, C_TRACKPAD, bevel_mm=0.9)

# ==============================================================================
# 4. 6-COLOR 3D RAINBOW APPLE LOGO (rear champagne header, x=0, y=+93.5)
# ==============================================================================
def make_apple_logo_3d(name, height_mm, depth_mm, mat_world, coll):
    body_pts = [
        (0.00, 0.34), (-0.10, 0.38), (-0.22, 0.34), (-0.34, 0.20), (-0.38, 0.02),
        (-0.34, -0.18), (-0.24, -0.34), (-0.12, -0.44), (-0.04, -0.40), (0.04, -0.40),
        (0.12, -0.44), (0.24, -0.34), (0.34, -0.16), (0.26, -0.04), (0.24, 0.08),
        (0.32, 0.20), (0.22, 0.34), (0.10, 0.38),
    ]
    leaf_pts = [(0.02, 0.40), (0.06, 0.50), (0.16, 0.54), (0.14, 0.44), (0.06, 0.39)]

    def clip_poly_y(poly, ymin, ymax):
        def clip_half(pts, bound, keep_above):
            if not pts: return []
            out = []
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                ai = (a[1] >= bound) if keep_above else (a[1] <= bound)
                bi = (b[1] >= bound) if keep_above else (b[1] <= bound)
                if ai: out.append(a)
                if ai != bi:
                    t = (bound - a[1]) / (b[1] - a[1])
                    out.append((a[0] + t * (b[0] - a[0]), bound))
            return out
        return clip_half(clip_half(poly, ymin, True), ymax, False)

    bm = bmesh.new()
    s, d = M(height_mm), M(depth_mm)
    def add_poly(poly, mat_idx):
        if len(poly) < 3: return
        vf = [bm.verts.new((px * s, py * s,  d * 0.5)) for px, py in poly]
        vb = [bm.verts.new((px * s, py * s, -d * 0.5)) for px, py in poly]
        f1 = bm.faces.new(vf); f1.material_index = mat_idx
        f2 = bm.faces.new(list(reversed(vb))); f2.material_index = mat_idx
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            fs = bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
            fs.material_index = mat_idx

    add_poly(leaf_pts, 0)
    y_edges = [0.39, 0.20, 0.06, -0.07, -0.20, -0.32, -0.46]
    for bi in range(6):
        add_poly(clip_poly_y(body_pts, y_edges[bi + 1], y_edges[bi]), bi)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for mb in M_APPLE_BANDS:
        me.materials.append(mb)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    obj.matrix_world = mat_world
    return obj

logo_y = 93.5
logo_z = z_chassis_top(logo_y) + 0.15
logo_mat = Matrix.Translation((0.0, M(logo_y), M(logo_z))) @ Matrix.Rotation(SLOPE_RAD, 4, 'X')
make_apple_logo_3d("Logo_KB_Apple", 10.5, 0.7, logo_mat, C_LOGO)

# ==============================================================================
# 5. STUDIO FLOOR, LIGHTING, CAMERAS & RENDERS
# ==============================================================================
bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object
fl.name = "Studio_Floor"
fl.data.materials.append(M_FLOOR)

w = bpy.data.worlds.new("StudioWorld")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.68, 0.67, 0.65, 1.0)
bg.inputs["Strength"].default_value = 0.34

aim = bpy.data.objects.new("Light_Aim", None)
aim.location = (0.0, 0.0, M(12.0))
sc.collection.objects.link(aim)

def add_area_light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO')
    con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

add_area_light("Key_Light",  (-0.35, -0.45, 0.75), 50, 0.55)
add_area_light("Fill_Light", ( 0.55,  0.25, 0.50), 25, 0.70)
add_area_light("Rim_Light",  ( 0.00,  0.60, 0.45), 30, 0.60)

out_blend = os.path.join(HERE, "tam_keyboard.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

def render_view(name, loc_mm, tgt_mm, lens=58):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    cam.location = tuple(M(v) for v in loc_mm)
    tgt = bpy.data.objects.new(name + "_tgt", None)
    tgt.location = tuple(M(v) for v in tgt_mm)
    con = cam.constraints.new('TRACK_TO')
    con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    sc.collection.objects.link(cam); sc.collection.objects.link(tgt)
    sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"kb_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered:", name)

render_view("top",     (0,   -10, 620),  (0, -2, 10), lens=60)
render_view("closeup", (-25, -20, 320),  (-10, 22, 15), lens=65)
render_view("34",      (260, -340, 260), (0, -5, 10), lens=55)
render_view("side",    (560,   0,  65),  (0,  0, 12), lens=75)
print("ALL KEYBOARD RENDERS COMPLETE")
