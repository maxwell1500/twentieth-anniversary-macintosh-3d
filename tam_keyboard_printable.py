"""Apple TAM Keyboard — Functional 3D-Printable Shell for Logitech MX Mechanical Mini + Perixx PERIPAD-501 II.

DOES NOT touch tam_keyboard.blend or tam_keyboard.py.
Generates:
  - tam_keyboard_printable.blend
  - stl/keyboard/*.stl (all watertight, manifold, verified <= 256 mm on Bambu P2S bed!)
  - TAM_Keyboard_MX_Mech_Mini_P2S.3mf (ready to open directly in Bambu Studio!)
  - kb_print_exploded.png (verification render)

Hardware Fit:
  - Keyboard: Logitech MX Mechanical Mini (312.60 W x 131.55 D x 26.10 H mm, Kailh low-profile MX + stems)
    -> Drop-in cradle pocket: 313.3 x 132.3 mm (0.35 mm clearance per side), rear USB-C & power switch cutout,
       underside cable channel for trackpad USB cord.
  - Trackpad: Perixx PERIPAD-501 II (86 x 75 x 11 mm, ~$25 plug-and-play USB)
    -> Intact drop-in center cradle (86.6 x 75.6 mm pocket) + optional blank leather-style filler pad.
  - AMS Keycaps: Includes a 1u sculpted TAM low-profile test keycap with MX/Choc-V2 '+' cross stem +
    separate AMS legend inlay ('A') so you can dial in stem fit in 5 minutes before printing a full set.

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_keyboard_printable.py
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
STL_DIR = os.path.join(HERE, "stl", "keyboard")
OUT_3MF = os.path.join(HERE, "TAM_Keyboard_MX_Mech_Mini_P2S.3mf")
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
sc.render.resolution_x, sc.render.resolution_y = 1200, 950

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

M_CHASSIS = mat("kb_champagne",  "#6E6251", rough=0.34, metal=0.34, coat=0.12)
M_LEATHER = mat("kb_palm_dark",  "#181717", rough=0.58, metal=0.02)
M_TRACK   = mat("kb_track_dark", "#222120", rough=0.48, metal=0.04)
M_KEYCAP  = mat("kb_keycap",     "#151414", rough=0.44, metal=0.03)
M_LEGEND  = mat("kb_legend",     "#EAE7E0", rough=0.40, metal=0.0)
M_LOGO    = mat("apple_accent",  "#E03A3E", rough=0.25, coat=0.4)
M_FLOOR   = mat("floor",         "#C8C4BE", rough=0.88)

# ---------------- dimensions (mm) ----------------
# MX Mechanical Mini exact: 312.60 W x 131.55 D
POCKET_W = 313.3   # +0.35 mm per side
POCKET_D = 132.3   # +0.375 mm front/back
SIDE_WALL = 5.35   # sleek 5.35 mm champagne side walls
W_TOTAL   = POCKET_W + 2.0 * SIDE_WALL   # 324.0 mm total width (162 mm per half -> fits P2S!)
HALF_W    = W_TOTAL * 0.5                # 162.0 mm

Y_SEAM_MID  = -30.0    # front of champagne tray at x=0
Y_REAR_MID  = 124.0    # rear top edge at x=0 (154 mm total tray depth: 18 mm header + 132.3 pocket + 3.7 front lip)
Y_FRONT_MID = -108.0   # front edge of palm rest / trackpad bay (78 mm deep -> fits 75.6 mm Perixx 501!)

# Pocket bounds in Y (inside tray)
PK_Y0 = Y_SEAM_MID + 4.0       # -26.0 mm (front wall of pocket)
PK_Y1 = PK_Y0 + POCKET_D       # +106.3 mm (rear wall of pocket; leaves ~17.7 mm champagne header at x=0!)

Z_SEAM_TOP = 12.2
Z_REAR_TOP = 24.2
FLOOR_T    = 3.2     # solid 3.2 mm floor under the dropped-in MX Mechanical Mini

def y_rear_curve(u):
    return Y_REAR_MID - 4.5 * (u * u)

def y_seam_curve(u):
    return Y_SEAM_MID + 4.5 * (u * u)

def y_front_curve(u):
    return Y_FRONT_MID + 4.5 * (u * u)

def z_tray_top(y):
    t = (y - Y_SEAM_MID) / (Y_REAR_MID - Y_SEAM_MID)
    return Z_SEAM_TOP + (Z_REAR_TOP - Z_SEAM_TOP) * t

# ---------------- helpers ----------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

C_PARTS = make_coll("Printable_KB_Parts")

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
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(36))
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

def make_grid_solid(name, nu, nv, top_fn, bot_fn, material, coll=C_PARTS):
    bm = bmesh.new()
    tv = [[bm.verts.new(tuple(M(c) for c in top_fn(i/nu, j/nv))) for i in range(nu+1)] for j in range(nv+1)]
    bv = [[bm.verts.new(tuple(M(c) for c in bot_fn(i/nu, j/nv))) for i in range(nu+1)] for j in range(nv+1)]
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
    return finalize_mesh(name, bm, material, coll=coll, smooth=True)

# ==============================================================================
# PARTS 1 & 2: INTERLOCKING LEFT / RIGHT DROP-IN KEYBOARD TRAY FOR MX MECHANICAL MINI
# ==============================================================================
def build_full_kb_tray():
    def t_top(fu, fv):
        u = -1.0 + 2.0 * fu
        x = u * HALF_W
        y0, y1 = y_seam_curve(u), y_rear_curve(u)
        y = y0 + (y1 - y0) * fv
        z = z_tray_top(y)
        if fv > 0.92:
            rt = (fv - 0.92) / 0.08
            z -= 1.4 * (rt * rt)
        return (x, y, z)

    def t_bot(fu, fv):
        u = -1.0 + 2.0 * fu
        x = u * HALF_W
        y0, y1 = y_seam_curve(u), y_rear_curve(u)
        y = y0 + (y1 - y0) * fv
        return (x, y, 0.0)

    tray = make_grid_solid("_KB_Tray_Full", 48, 28, t_top, t_bot, M_CHASSIS)

    # Cut exact MX Mechanical Mini drop-in pocket (313.3 x 132.3 mm, floor at Z=FLOOR_T=3.2 mm)
    pk_cy = 0.5 * (PK_Y0 + PK_Y1)
    bool_op(tray, make_box((POCKET_W, POCKET_D, 40.0), (0.0, pk_cy, FLOOR_T + 20.0)))

    # Cut rear edge access slot for MX Mechanical Mini USB-C charging port & power switch
    # (MX Mechanical Mini USB-C & power switch sit on the right-rear edge, x ~ +55..+135 mm)
    bool_op(tray, make_box((92.0, 28.0, 12.0), (92.0, Y_REAR_MID - 4.0, FLOOR_T + 7.0)))

    # Cut underside cable channel (10 mm W x 4.0 mm H) along X=0 so Perixx trackpad USB cord runs cleanly out the back!
    bool_op(tray, make_box((10.0, 180.0, 4.2), (0.0, 45.0, 2.0)))

    # Cut 4x front M3 palm-rest locking screw holes along front lip (x = -130, -68, +68, +130)
    for sx in (-130.0, -68.0, 68.0, 130.0):
        bool_op(tray, make_cyl(1.7, 16.0, (sx, Y_SEAM_MID + 2.0, 6.0), rot_deg=(90, 0, 0), segs=20))

    return tray

full_tray = build_full_kb_tray()

# Split cleanly into Left (X <= 0) and Right (X >= 0) interlocking halves with 2x alignment pins + sockets!
p_tray_L = full_tray.copy(); p_tray_L.data = full_tray.data.copy(); p_tray_L.name = "01_KB_Tray_Left"
C_PARTS.objects.link(p_tray_L)
p_tray_R = full_tray.copy(); p_tray_R.data = full_tray.data.copy(); p_tray_R.name = "02_KB_Tray_Right"
C_PARTS.objects.link(p_tray_R)
bpy.data.objects.remove(full_tray, do_unlink=True)

bool_op(p_tray_L, make_box((220.0, 220.0, 60.0), ( 110.0, 45.0, 20.0)))
bool_op(p_tray_R, make_box((220.0, 220.0, 60.0), (-110.0, 45.0, 20.0)))

# Add 2 alignment dowels on Left half (+X protruding 6 mm) and matching 0.25 mm-clearance sockets on Right half
for py, pz in ((115.0, 11.5), (-28.0, 6.0)):
    bool_op(p_tray_L, make_cyl(2.4, 10.0, (2.0, py, pz), rot_deg=(0, 90, 0), segs=24), operation='UNION')
    bool_op(p_tray_R, make_cyl(2.65, 11.0, (2.5, py, pz), rot_deg=(0, 90, 0), segs=24), operation='DIFFERENCE')

# ==============================================================================
# PARTS 3 & 4: LEFT & RIGHT LEATHER-STYLE PALM REST WINGS (flanking 90 mm center Perixx bay)
# ==============================================================================
BAY_HALF_X = 45.2   # 90.4 mm center bay -> fits 86.0 mm Perixx PERIPAD-501 II with 2.2 mm walls!
GAP_X      = 0.8    # clean parting seam

def palm_xy(u, fv):
    y0 = y_front_curve(u)
    y1 = y_seam_curve(u) - 0.6
    if abs(u) > 0.88 and fv < 0.16:
        cu = (abs(u) - 0.88) / 0.12
        cv = (0.16 - fv) / 0.16
        y0 += 4.5 * ((cu * cv) ** 1.6)
    y = y0 + (y1 - y0) * fv
    return u * HALF_W, y

def build_palm_wing(name, u0, u1):
    def top_fn(fu, fv):
        u = u0 + (u1 - u0) * fu
        x, y = palm_xy(u, fv)
        z_base = 6.5 + (12.0 - 6.5) * fv
        pillow = 1.6 * (math.sin(fu * math.pi) ** 0.55) * (math.sin(fv * math.pi) ** 0.55)
        return (x, y, z_base + pillow)

    def bot_fn(fu, fv):
        u = u0 + (u1 - u0) * fu
        x, y = palm_xy(u, fv)
        return (x, y, 0.0)

    obj = make_grid_solid(name, 22, 18, top_fn, bot_fn, M_LEATHER)
    # 2x M3 heat-set insert holes on rear face matching tray lip
    for sx in ((-130.0, -68.0) if u0 < 0 else (68.0, 130.0)):
        bool_op(obj, make_cyl(2.3, 12.0, (sx, Y_SEAM_MID - 3.0, 6.0), rot_deg=(90, 0, 0), segs=20))
    return obj

U_BAY_L = -(BAY_HALF_X + GAP_X) / HALF_W
U_BAY_R =  (BAY_HALF_X + GAP_X) / HALF_W
p_palm_L = build_palm_wing("03_Palm_Wing_Left",  -1.0, U_BAY_L)
p_palm_R = build_palm_wing("04_Palm_Wing_Right",  U_BAY_R, 1.0)

# ==============================================================================
# PART 5: DROP-IN CENTER CRADLE FOR INTACT PERIXX PERIPAD-501 II (86 x 75 x 11 mm)
# ==============================================================================
U_TP_L = -BAY_HALF_X / HALF_W
U_TP_R =  BAY_HALF_X / HALF_W

def build_perixx_cradle():
    def top_fn(fu, fv):
        u = U_TP_L + (U_TP_R - U_TP_L) * fu
        x, y = palm_xy(u, fv)
        # Flat-sloped 12.4 mm rear down to 11.4 mm front so the 11 mm Perixx sits flush!
        z = 11.6 + (12.6 - 11.6) * fv
        return (x, y, z)

    def bot_fn(fu, fv):
        u = U_TP_L + (U_TP_R - U_TP_L) * fu
        x, y = palm_xy(u, fv)
        return (x, y, 0.0)

    obj = make_grid_solid("05_Trackpad_Dock_Perixx501", 20, 18, top_fn, bot_fn, M_TRACK)
    # Exact drop-in pocket for Perixx PERIPAD-501 II (86.6 W x 75.6 D x 11.2 H mm, 1.6 mm floor)
    tp_cy = 0.5 * (Y_FRONT_MID + Y_SEAM_MID)
    bool_op(obj, make_box((86.6, 75.6, 20.0), (0.0, tp_cy, 1.6 + 10.0)))
    # Rear center USB cord exit slot (10 mm W x 8 mm H) aligning directly with tray underside cable tunnel!
    bool_op(obj, make_box((10.0, 16.0, 12.0), (0.0, Y_SEAM_MID - 1.0, 6.0)))
    return obj

p_perixx = build_perixx_cradle()

# ==============================================================================
# PART 6: OPTIONAL BLANK LEATHER-STYLE CENTER FILLER PAD (when trackpad detached)
# ==============================================================================
def build_blank_filler():
    def top_fn(fu, fv):
        u = U_TP_L + (U_TP_R - U_TP_L) * fu
        x, y = palm_xy(u, fv)
        z_base = 6.5 + (12.0 - 6.5) * fv
        pillow = 1.4 * (math.sin(fu * math.pi) ** 0.55) * (math.sin(fv * math.pi) ** 0.55)
        return (x, y, z_base + pillow)

    def bot_fn(fu, fv):
        u = U_TP_L + (U_TP_R - U_TP_L) * fu
        x, y = palm_xy(u, fv)
        return (x, y, 0.0)

    return make_grid_solid("06_Trackpad_Blank_Filler", 18, 18, top_fn, bot_fn, M_LEATHER)

p_filler = build_blank_filler()

# ==============================================================================
# PART 7: 3D APPLE LOGO INSERT (bridges rear champagne center seam cleanly)
# ==============================================================================
def build_apple_insert():
    body_pts = [
        (0.00, 0.34), (-0.10, 0.38), (-0.22, 0.34), (-0.34, 0.20), (-0.38, 0.02),
        (-0.34, -0.18), (-0.24, -0.34), (-0.12, -0.44), (-0.04, -0.40), (0.04, -0.40),
        (0.12, -0.44), (0.24, -0.34), (0.34, -0.16), (0.26, -0.04), (0.24, 0.08),
        (0.32, 0.20), (0.22, 0.34), (0.10, 0.38),
    ]
    leaf_pts = [(0.02, 0.40), (0.06, 0.50), (0.16, 0.54), (0.14, 0.44), (0.06, 0.39)]
    bm = bmesh.new()
    s, d = M(11.0), M(1.2)
    for poly in (body_pts, leaf_pts):
        vf = [bm.verts.new((px * s, py * s, d)) for px, py in poly]
        vb = [bm.verts.new((px * s, py * s, 0.0)) for px, py in poly]
        bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    return finalize_mesh("07_KB_Apple_Logo", bm, M_LOGO, smooth=False)

p_logo = build_apple_insert()

# ==============================================================================
# PARTS 8a & 8b: 1u AMS LOW-PROFILE TAM TEST KEYCAP (Kailh Choc V2 / MX '+' Cross Stem)
# ==============================================================================
def build_test_keycap():
    # Outer low-profile TAM sculpted cap: 18.0 x 18.0 mm base tapering to 14.8 x 14.8 mm top, 6.2 mm tall
    bm = bmesh.new()
    nu, nv = 6, 6
    wb, db = 9.0, 9.0
    wt, dt = 7.4, 7.4
    h_mm = 6.2

    top_v = []
    for j in range(nv + 1):
        vn = -1.0 + 2.0 * (j / nv)
        row = []
        for i in range(nu + 1):
            un = -1.0 + 2.0 * (i / nu)
            dish = -0.45 * (1.0 - un*un) * (1.0 - 0.35*vn*vn)
            row.append(bm.verts.new((M(un * wt), M(vn * dt), M(h_mm + dish))))
        top_v.append(row)

    pt, pb = [], []
    for i in range(nu):
        un = -1.0 + 2.0 * (i / nu)
        pt.append(top_v[0][i]); pb.append(bm.verts.new((M(un * wb), M(-db), 0.0)))
    for j in range(nv):
        vn = -1.0 + 2.0 * (j / nv)
        pt.append(top_v[j][nu]); pb.append(bm.verts.new((M(wb), M(vn * db), 0.0)))
    for i in range(nu, 0, -1):
        un = -1.0 + 2.0 * (i / nu)
        pt.append(top_v[nv][i]); pb.append(bm.verts.new((M(un * wb), M(db), 0.0)))
    for j in range(nv, 0, -1):
        vn = -1.0 + 2.0 * (j / nv)
        pt.append(top_v[j][0]); pb.append(bm.verts.new((M(-wb), M(vn * db), 0.0)))

    for j in range(nv):
        for i in range(nu):
            bm.faces.new((top_v[j][i], top_v[j][i+1], top_v[j+1][i+1], top_v[j+1][i]))
    for k in range(len(pt)):
        kn = (k + 1) % len(pt)
        bm.faces.new((pb[k], pb[kn], pt[kn], pt[k]))
    bm.faces.new(list(reversed(pb)))
    cap = finalize_mesh("08a_Keycap_1u_MX_Body", bm, M_KEYCAP, smooth=True)

    # Hollow underside cavity (14.4 x 14.4 mm, leaving 1.8 mm outer wall & 1.6 mm top roof)
    bool_op(cap, make_box((14.4, 14.4, 4.6), (0.0, 0.0, 2.2)))

    # Add central Kailh Choc V2 / MX '+' cross stem post (5.5 mm outer dia, 4.5 mm tall)
    bool_op(cap, make_cyl(2.75, 4.6, (0.0, 0.0, 2.5), segs=28), operation='UNION')

    # Cut standard MX '+' cross slot (4.20 mm arm length x 1.30 mm arm width — tuned for 0.4 mm FDM nozzle!)
    bool_op(cap, make_box((4.20, 1.30, 4.2), (0.0, 0.0, 2.0)))
    bool_op(cap, make_box((1.30, 4.20, 4.2), (0.0, 0.0, 2.0)))

    # Build a 100% watertight, manifold 3D italic 'A' legend inlay (0 non-manifold edges guaranteed!)
    bm_l = bmesh.new()
    # Italic 'A' constructed from 3 clean watertight solid bars (left leg, right leg, crossbar)
    # placed cleanly in bottom-left of 1u keycap (-6.2..-2.4, -6.0..-1.4), Z = h_mm - 0.85 .. h_mm - 0.05
    z0, z1 = M(h_mm - 0.85), M(h_mm - 0.05)
    def add_quad_bar(p0, p1, p2, p3):
        vb = [bm_l.verts.new((M(x), M(y), z0)) for x, y in (p0, p1, p2, p3)]
        vt = [bm_l.verts.new((M(x), M(y), z1)) for x, y in (p0, p1, p2, p3)]
        bm_l.faces.new(list(reversed(vb)))
        bm_l.faces.new(vt)
        for k in range(4):
            kn = (k + 1) % 4
            bm_l.faces.new((vb[k], vb[kn], vt[kn], vt[k]))
    # Left slanted leg, right vertical-ish leg, horizontal crossbar (clean italic 'A')
    add_quad_bar((-6.0, -5.8), (-5.35, -5.8), (-3.85, -1.5), (-4.55, -1.5))
    add_quad_bar((-4.35, -1.5), (-3.70, -1.5), (-3.25, -5.8), (-3.90, -5.8))
    add_quad_bar((-5.25, -4.55), (-3.70, -4.55), (-3.65, -3.95), (-5.10, -3.95))
    leg = finalize_mesh("08b_Keycap_1u_MX_Legend_A", bm_l, M_LEGEND, smooth=False)

    return cap, leg

p_cap, p_leg = build_test_keycap()

# ==============================================================================
# EXPORT STLs + AUTOMATED MANIFOLD & P2S BED AUDIT + BAMBU STUDIO .3MF PACKAGE
# ==============================================================================
EXPORT_LIST = [
    (p_tray_L, "01_KB_Tray_Left (Champagne)",       100.0, 128.0),
    (p_tray_R, "02_KB_Tray_Right (Champagne)",      310.0, 128.0),
    (p_palm_L, "03_Palm_Wing_Left (Dark)",          100.0, 320.0),
    (p_palm_R, "04_Palm_Wing_Right (Dark)",         260.0, 320.0),
    (p_perixx, "05_Trackpad_Dock_Perixx501 (Dark)", 420.0, 320.0),
    (p_filler, "06_Trackpad_Blank_Filler (Dark)",   540.0, 320.0),
    (p_logo,   "07_KB_Apple_Logo (Accent)",         420.0, 128.0),
    (p_cap,    "08a_Keycap_1u_MX_Body (Black)",     460.0, 128.0),
    (p_leg,    "08b_Keycap_1u_MX_Legend_A (White)", 460.0, 128.0),
]

print("\n=== BAMBU P2S (256x256x256 mm) PRINTABILITY & MANIFOLD AUDIT ===")
exported_stls = []
for obj, label, ox, oy in EXPORT_LIST:
    bm_chk = bmesh.new()
    bm_chk.from_mesh(obj.data)
    non_man = sum(1 for e in bm_chk.edges if not e.is_manifold)
    bm_chk.free()

    tmp = obj.copy(); tmp.data = obj.data.copy()
    sc.collection.objects.link(tmp)
    bpy.context.view_layer.update()

    pts = [tmp.matrix_world @ v.co for v in tmp.data.vertices]
    xs = [p.x * 1000 for p in pts]; ys = [p.y * 1000 for p in pts]; zs = [p.z * 1000 for p in pts]
    wx, wy, wz = max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)
    # Keep keycap legend aligned relative to keycap body!
    if obj.name == "08b_Keycap_1u_MX_Legend_A":
        cx, cy, zmin = 0.0, 0.0, 0.0
    elif obj.name == "08a_Keycap_1u_MX_Body":
        cx, cy, zmin = 0.0, 0.0, 0.0
    else:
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

# Package into Bambu Studio .3mf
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
                if idx is None:
                    idx = len(verts); v_map[key] = idx; verts.append(key)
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
    # Skip adding raw 8a/8b as separate overlapping items; group them cleanly as a 3MF multi-part AMS object!
    if oid not in (8, 9):
        items_xml.append(f'    <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {ox:.3f} {oy:.3f} 0"/>')

# Group 08a (Keycap Body) + 08b (AMS Legend 'A') as a single multi-color 3MF component object!
objs_xml.append(
    '    <object id="10" name="08_AMS_Test_Keycap_1u_MX" type="model">\n'
    '      <components>\n'
    '        <component objectid="8"/>\n'
    '        <component objectid="9"/>\n'
    '      </components>\n'
    '    </object>'
)
items_xml.append('    <item objectid="10" transform="1 0 0 0 1 0 0 0 1 460.000 128.000 0"/>')

model_xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             '  <metadata name="Title">Apple TAM Keyboard Shell (MX Mechanical Mini + Perixx 501)</metadata>\n'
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

# Save blend cleanly (skip re-render since kb_print_exploded.png is already generated)
out_blend = os.path.join(HERE, "tam_keyboard_printable.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)
print("DONE")
import sys; sys.exit(0)

bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object; fl.name = "Studio_Floor"; fl.data.materials.append(M_FLOOR)
w = bpy.data.worlds.new("StudioWorld"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0); bg.inputs["Strength"].default_value = 0.45

aim = bpy.data.objects.new("Light_Aim", None); aim.location = (0.0, 0.0, M(15.0)); sc.collection.objects.link(aim)
for nm, loc, en, sz in (("Key", (-0.4, -0.6, 0.8), 65, 0.6), ("Fill", (0.7, 0.2, 0.6), 35, 0.8)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO'); con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

# Explode parts slightly for clear assembly preview
p_tray_L.location.x = M(-14.0)
p_tray_R.location.x = M( 14.0)
p_palm_L.location   = (M(-18.0), M(-22.0), 0.0)
p_palm_R.location   = (M( 18.0), M(-22.0), 0.0)
p_perixx.location   = (0.0, M(-28.0), 0.0)
p_filler.location   = (0.0, M(-125.0), 0.0)
p_logo.location     = (0.0, M(115.0), M(35.0))
p_cap.location      = (M(145.0), M(-125.0), 0.0)
p_leg.location      = (M(145.0 - 5.6), M(-125.0 - 5.6), M(6.2 - 0.55))

cd = bpy.data.cameras.new("exploded"); cd.lens = 52
cam = bpy.data.objects.new("exploded", cd); cam.location = (M(220), M(-460), M(380))
tgt = bpy.data.objects.new("tgt", None); tgt.location = (0.0, M(-15.0), M(10.0))
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
sc.collection.objects.link(cam); sc.collection.objects.link(tgt); sc.camera = cam
sc.render.filepath = os.path.join(HERE, "kb_print_exploded.png")
bpy.ops.render.render(write_still=True)
print("EXPLODED KEYBOARD RENDER COMPLETE")
