"""Apple Twentieth Anniversary Macintosh (1997) — 1:1 3D-printable main unit + stand.

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_main.py

Geometry calibrated from straight-on, top-down, side, and rear reference photos:
  - references/images/crop-front.jpg, crop-bezel.jpg, crop-panel.jpg
  - references/images/mac27-6900.jpg (top-down curvature + horseshoe stand)
  - references/images/mac27-6890.jpg, mir-side-C.jpg (front 3/4 + CD door crown)
  - references/images/ifixit-step1-rear.jpg, pdfpages/crop_side6.png, render_p64.png
  - references/images/flip-010.jpg, flip-154.jpg, flip-172.jpg (recline + stand)

Coordinate convention:
  - X: right (+X) / left (-X), symmetric about X=0 (width 419 mm)
  - Y: back (+Y) / front (-Y)
  - Z: up (+Z), desk plane at Z=0 (total height ~438 mm)
  - All dimensions in mm, converted to meters via M() for Blender.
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
sc.view_settings.exposure = -0.15
sc.render.resolution_x, sc.render.resolution_y = 1200, 1000

# ---------------- materials ----------------
def mat(name, hexs, rough=0.48, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(hexs), 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat > 0.0:
        try:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Coat Roughness"].default_value = 0.2
        except KeyError:
            pass
    return m

# Authentic TAM palette (warm champagne-bronze satin body/panel, cool charcoal acoustic fabric, dark graphite bezel)
M_BODY      = mat("body_champagne", "#6E6354", rough=0.38, metal=0.28, coat=0.10)
M_PANEL     = mat("panel_front",    "#7A6E5C", rough=0.33, metal=0.34, coat=0.14)
M_BEZEL     = mat("bezel_gray",     "#363735", rough=0.42, metal=0.06)
M_SCREEN    = mat("lcd_glass",      "#05070B", rough=0.10, metal=0.0, coat=0.65)
M_STAND     = mat("stand_metal",    "#7E7568", rough=0.28, metal=0.82)
M_CTRL      = mat("ctrl_rocker",    "#433D36", rough=0.28, metal=0.58, coat=0.12)
M_CHAMP_LIP = mat("champ_highlight","#A89C89", rough=0.26, metal=0.72)
M_DARK      = mat("recess_dark",    "#141312", rough=0.60, metal=0.04)
M_BLACK     = mat("port_black",     "#0A0B0D", rough=0.20, metal=0.0, coat=0.50)
M_METAL     = mat("port_metal",     "#A8A49E", rough=0.25, metal=0.88)
M_GRAPHICS  = mat("front_graphics", "#D4CFC6", rough=0.45, metal=0.10)
M_FLOOR     = mat("floor",          "#C2BEB7", rough=0.88, metal=0.0)

# Fine woven acoustic speaker fabric material (procedural micro-weave bump for realism; mesh stays smooth for printing)
M_SPEAKER = bpy.data.materials.new("speaker_fabric")
M_SPEAKER.use_nodes = True
_snt = M_SPEAKER.node_tree
_sb = _snt.nodes["Principled BSDF"]
_sb.inputs["Base Color"].default_value = (*lin("#3F3D3F"), 1.0)
_sb.inputs["Roughness"].default_value = 0.94
_sb.inputs["Metallic"].default_value = 0.0
try:
    _sb.inputs["Sheen Weight"].default_value = 0.06
    _sb.inputs["Sheen Roughness"].default_value = 0.8
except KeyError:
    pass
_stc = _snt.nodes.new("ShaderNodeTexCoord")
_sn1 = _snt.nodes.new("ShaderNodeTexWave")
_sn1.wave_type = 'BANDS'; _sn1.bands_direction = 'X'; _sn1.inputs["Scale"].default_value = 420.0
_sn2 = _snt.nodes.new("ShaderNodeTexWave")
_sn2.wave_type = 'BANDS'; _sn2.bands_direction = 'Z'; _sn2.inputs["Scale"].default_value = 420.0
_smix = _snt.nodes.new("ShaderNodeMath"); _smix.operation = 'MULTIPLY'
_sbmp = _snt.nodes.new("ShaderNodeBump")
_sbmp.inputs["Strength"].default_value = 0.14
_sbmp.inputs["Distance"].default_value = 0.0004
_snt.links.new(_stc.outputs["Object"], _sn1.inputs["Vector"])
_snt.links.new(_stc.outputs["Object"], _sn2.inputs["Vector"])
_snt.links.new(_sn1.outputs["Fac"], _smix.inputs[0])
_snt.links.new(_sn2.outputs["Fac"], _smix.inputs[1])
_snt.links.new(_smix.outputs["Value"], _sbmp.inputs["Height"])
_snt.links.new(_sbmp.outputs["Normal"], _sb.inputs["Normal"])

# 6-band rainbow Apple logo materials (top -> bottom: green, yellow, orange, red, purple, blue)
M_APPLE_BANDS = [
    mat("apple_green",  "#61BB46", rough=0.22, coat=0.5),
    mat("apple_yellow", "#FDB827", rough=0.22, coat=0.5),
    mat("apple_orange", "#F5821F", rough=0.22, coat=0.5),
    mat("apple_red",    "#E03A3E", rough=0.22, coat=0.5),
    mat("apple_purple", "#963D97", rough=0.22, coat=0.5),
    mat("apple_blue",   "#009DDC", rough=0.22, coat=0.5),
]

M_LED = mat("power_led", "#183818", rough=0.20, coat=0.6)
_lb = M_LED.node_tree.nodes["Principled BSDF"]
try:
    _lb.inputs["Emission Color"].default_value = (0.35, 1.0, 0.25, 1.0)
    _lb.inputs["Emission Strength"].default_value = 8.0
except KeyError:
    pass

# ---------------- collections ----------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

C_SHELL   = make_coll("01_Main_Shell")
C_FRONT   = make_coll("02_Front_Face")
C_SPEAK   = make_coll("03_Speaker_Wings")
C_BACK    = make_coll("04_Rear_Details")
C_STAND   = make_coll("05_Horseshoe_Stand")
C_GFX     = make_coll("06_Front_Graphics_Optional")

# ---------------- core parametric dimensions (mm) ----------------
W_TOTAL   = 419.0   # 16.5" overall width
H_BODY    = 404.0   # body height along reclined face
W_WING    = 70.0    # left/right speaker wing width
W_CENTER  = W_TOTAL - 2.0 * W_WING  # 279.0 mm center bay
HALF_W    = W_TOTAL / 2.0           # 209.5 mm
HALF_CW   = W_CENTER / 2.0          # 139.5 mm

TILT_DEG  = 6.5     # backward recline angle on stand (positive rot_x tilts top toward +Y)
Z_BOTTOM  = 35.0    # bottom center elevation above desk Z=0

# Body-local -> World transform matrix (rotates around X at local z=0, then lifts to Z_BOTTOM)
T_BODY = Matrix.Translation((0.0, 0.0, M(Z_BOTTOM))) @ Matrix.Rotation(math.radians(-TILT_DEG), 4, 'X')

def to_world_mm(x, y, z):
    v = T_BODY @ Vector((M(x), M(y), M(z)))
    return (v.x * 1000.0, v.y * 1000.0, v.z * 1000.0)

def apply_body_transform(obj):
    obj.matrix_world = T_BODY @ obj.matrix_world

# ---------------- parametric surface equations (in body-local mm) ----------------
def y_front(x):
    """Gentle concave front face curve across width (mac27-6900.jpg).
    Center x=0 -> y=0; outer edge x=±209.5 -> y=-13.0 mm (curves slightly forward)."""
    u = max(-1.0, min(1.0, x / HALF_W))
    return -13.0 * (u * u)

def y_front_dy_dx(x):
    u = max(-1.0, min(1.0, x / HALF_W))
    return -26.0 * u / HALF_W

def front_yaw_rad(x):
    """Rotation around Z so local -Y normal aligns with curved front surface."""
    return math.atan(y_front_dy_dx(x))

def thickness_at(x, z):
    """Lenticular compound-curved body thickness (mm) from mac27-6900.jpg & crop_side6.png.
    - Outer edge (|u|=1): thin ~24 mm at top, ~28 mm mid, ~24 mm bottom.
    - Center (u=0): ~32 mm at very top lip (z=404), arching out smoothly across the
      top vent zone (z=365..404) to ~78 mm, peaking at ~86 mm around z=170,
      and tapering cleanly under to ~50 mm at z=0.
    """
    u = max(-1.0, min(1.0, x / HALF_W))
    v = max(0.0, min(1.0, z / H_BODY))

    # Horizontal lens profile: 1 at center, 0 at outer edge (smooth cosine-like bell)
    h_bell = math.cos(u * math.pi * 0.5) ** 1.35

    # Edge thickness profile (thin wing edges)
    t_edge = 24.0 + 4.5 * math.sin(v * math.pi)

    # Center extra belly thickness along height
    if v >= 0.88:
        # Smooth upper arch over the top vent band (v=0.88 -> 1.0)
        tv = (v - 0.88) / 0.12
        # Smooth cosine taper from full belly down to top lip
        belly_v = 0.14 + 0.86 * (0.5 * (1.0 + math.cos(tv * math.pi)))
    elif v <= 0.15:
        # Smooth lower taper toward bottom edge
        tv = v / 0.15
        belly_v = 0.48 + 0.52 * math.sin(tv * math.pi * 0.5)
    else:
        # Gentle convex bulge across mid-back, peaking around v=0.45 (z~182)
        belly_v = 1.0 + 0.10 * math.sin(((v - 0.15) / 0.73) * math.pi)

    center_extra = 56.0 * belly_v
    return t_edge + center_extra * h_bell

def y_back(x, z):
    return y_front(x) + thickness_at(x, z)

def back_normal(x, z):
    """Outward unit normal on the curved back surface in body-local space."""
    dx, dz = 1.0, 1.0
    dy_dx = (y_back(x + dx, z) - y_back(x - dx, z)) / (2.0 * dx)
    dy_dz = (y_back(x, z + dz) - y_back(x, z - dz)) / (2.0 * dz)
    # Surface r(x, z) = (x, y_back(x, z), z)
    # dr/dx = (1, dy_dx, 0), dr/dz = (0, dy_dz, 1)
    # Outward (+Y) normal = dr/dz x dr/dx = (-dy_dx, 1, -dy_dz)
    n = Vector((-dy_dx, 1.0, -dy_dz)).normalized()
    return n

# ---------------- mesh helpers ----------------
def finalize_mesh(name, bm, material, coll, smooth=True, apply_recline=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    if apply_recline:
        apply_body_transform(obj)
    if smooth:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
        except Exception:
            for p in me.polygons:
                p.use_smooth = True
        obj.select_set(False)
    return obj

def make_curved_slab(name, x0, x1, z0, z1, front_fn, back_fn, material, coll,
                     nx=24, nz=20, bevel_mm=0.0):
    """Build a watertight manifold curved slab between front_fn(x,z) and back_fn(x,z)."""
    bm = bmesh.new()
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]

    fv = [[bm.verts.new((M(x), M(front_fn(x, z)), M(z))) for x in xs] for z in zs]
    bv = [[bm.verts.new((M(x), M(back_fn(x, z)),  M(z))) for x in xs] for z in zs]

    # Front face (-Y)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((fv[j][i], fv[j+1][i], fv[j+1][i+1], fv[j][i+1]))
    # Back face (+Y)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((bv[j][i], bv[j][i+1], bv[j+1][i+1], bv[j+1][i]))
    # Bottom edge (j=0)
    for i in range(nx):
        bm.faces.new((fv[0][i], fv[0][i+1], bv[0][i+1], bv[0][i]))
    # Top edge (j=nz)
    for i in range(nx):
        bm.faces.new((fv[nz][i], bv[nz][i], bv[nz][i+1], fv[nz][i+1]))
    # Left edge (i=0)
    for j in range(nz):
        bm.faces.new((fv[j][0], bv[j][0], bv[j+1][0], fv[j+1][0]))
    # Right edge (i=nx)
    for j in range(nz):
        bm.faces.new((fv[j][nx], fv[j+1][nx], bv[j+1][nx], bv[j][nx]))

    obj = finalize_mesh(name, bm, material, coll, smooth=True)
    if bevel_mm > 0.0:
        md = obj.modifiers.new("Bevel", 'BEVEL')
        md.width = M(bevel_mm)
        md.segments = 2
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(40)
    return obj

def make_front_box(name, sx, sy, sz, x, z, y_offset, material, coll, bevel_mm=0.6):
    """Box aligned to the concave front surface at (x, z), protruding toward -Y by y_offset."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (M(sx), M(sy), M(sz))
    bpy.ops.object.transform_apply(scale=True)
    yaw = front_yaw_rad(x)
    local_m = Matrix.Translation((M(x), M(y_front(x) + y_offset), M(z))) @ Matrix.Rotation(yaw, 4, 'Z')
    o.matrix_world = T_BODY @ local_m
    o.data.materials.append(material)
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    if bevel_mm > 0.0:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = M(bevel_mm)
        md.segments = 2
        md.limit_method = 'ANGLE'
    return o

def make_front_cyl(name, r, h, x, z, y_offset, material, coll, segs=32, bevel_mm=0.3):
    """Cylinder with axis along front surface normal at (x, z)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=M(r), depth=M(h), vertices=segs)
    o = bpy.context.active_object
    o.name = name
    yaw = front_yaw_rad(x)
    local_m = (Matrix.Translation((M(x), M(y_front(x) + y_offset), M(z)))
               @ Matrix.Rotation(yaw, 4, 'Z')
               @ Matrix.Rotation(math.radians(90.0), 4, 'X'))
    o.matrix_world = T_BODY @ local_m
    o.data.materials.append(material)
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    if bevel_mm > 0.0:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = M(bevel_mm)
        md.segments = 2
        md.limit_method = 'ANGLE'
    return o

def make_back_obj_matrix(x, z, dy_out=0.0):
    """Return a 4x4 body-local matrix located on back surface (x, z) + dy_out along normal,
    with local +Z aligned to outward back normal and local +Y pointing roughly up."""
    n = back_normal(x, z)
    up_hint = Vector((0.0, 0.0, 1.0))
    right = up_hint.cross(n).normalized()
    up = n.cross(right).normalized()
    # Columns: right (X), up (Y), normal (Z)
    rot = Matrix((
        (right.x, up.x, n.x, 0.0),
        (right.y, up.y, n.y, 0.0),
        (right.z, up.z, n.z, 0.0),
        (0.0,     0.0,  0.0, 1.0),
    ))
    pos = Vector((M(x), M(y_back(x, z)), M(z))) + n * M(dy_out)
    return Matrix.Translation(pos) @ rot

def make_back_box(name, sx, sy_up, sz_thick, x, z, dy_out, material, coll, bevel_mm=0.6):
    """Box placed on the curved back surface, aligned to the local surface normal."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (M(sx), M(sy_up), M(sz_thick))
    bpy.ops.object.transform_apply(scale=True)
    o.matrix_world = T_BODY @ make_back_obj_matrix(x, z, dy_out)
    o.data.materials.append(material)
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    if bevel_mm > 0.0:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = M(bevel_mm)
        md.segments = 2
        md.limit_method = 'ANGLE'
    return o

def make_back_cyl(name, r, h, x, z, dy_out, material, coll, segs=32, bevel_mm=0.3):
    """Cylinder placed on the curved back surface, axis along outward back normal."""
    bpy.ops.mesh.primitive_cylinder_add(radius=M(r), depth=M(h), vertices=segs)
    o = bpy.context.active_object
    o.name = name
    o.matrix_world = T_BODY @ make_back_obj_matrix(x, z, dy_out)
    o.data.materials.append(material)
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    if bevel_mm > 0.0:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = M(bevel_mm)
        md.segments = 2
        md.limit_method = 'ANGLE'
    return o

def make_apple_logo_3d(name, height_mm, depth_mm, mat_world, material, coll, rainbow=True):
    """Real 3D extruded Apple logo silhouette (printable physical relief, 6-band rainbow materials)."""
    body_pts = [
        (0.00, 0.34), (-0.10, 0.38), (-0.22, 0.34), (-0.34, 0.20), (-0.38, 0.02),
        (-0.34, -0.18), (-0.24, -0.34), (-0.12, -0.44), (-0.04, -0.40), (0.04, -0.40),
        (0.12, -0.44), (0.24, -0.34), (0.34, -0.16), (0.26, -0.04), (0.24, 0.08),
        (0.32, 0.20), (0.22, 0.34), (0.10, 0.38),
    ]
    leaf_pts = [
        (0.02, 0.40), (0.06, 0.50), (0.16, 0.54), (0.14, 0.44), (0.06, 0.39),
    ]

    def clip_poly_y(poly, ymin, ymax):
        """Clip 2D polygon to horizontal band [ymin, ymax] using Sutherland-Hodgman."""
        def clip_half(pts, bound, keep_above):
            if not pts:
                return []
            out = []
            for i in range(len(pts)):
                a = pts[i]
                b = pts[(i + 1) % len(pts)]
                a_in = (a[1] >= bound) if keep_above else (a[1] <= bound)
                b_in = (b[1] >= bound) if keep_above else (b[1] <= bound)
                if a_in:
                    out.append(a)
                if a_in != b_in:
                    t = (bound - a[1]) / (b[1] - a[1])
                    out.append((a[0] + t * (b[0] - a[0]), bound))
            return out
        return clip_half(clip_half(poly, ymin, True), ymax, False)

    bm = bmesh.new()
    s = M(height_mm)
    d = M(depth_mm)

    def add_extruded_poly(poly, mat_idx):
        if len(poly) < 3:
            return
        vf = [bm.verts.new((px * s, py * s,  d * 0.5)) for px, py in poly]
        vb = [bm.verts.new((px * s, py * s, -d * 0.5)) for px, py in poly]
        f1 = bm.faces.new(vf); f1.material_index = mat_idx
        f2 = bm.faces.new(list(reversed(vb))); f2.material_index = mat_idx
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            fs = bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
            fs.material_index = mat_idx

    if rainbow:
        # Leaf is green (band 0); body split into 6 classic Apple horizontal stripes
        add_extruded_poly(leaf_pts, 0)
        y_edges = [0.39, 0.20, 0.06, -0.07, -0.20, -0.32, -0.46]
        for b_idx in range(6):
            clipped = clip_poly_y(body_pts, y_edges[b_idx + 1], y_edges[b_idx])
            add_extruded_poly(clipped, b_idx)
    else:
        add_extruded_poly(leaf_pts, 0)
        add_extruded_poly(body_pts, 0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if rainbow:
        for mb in M_APPLE_BANDS:
            me.materials.append(mb)
    else:
        me.materials.append(material)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    obj.matrix_world = mat_world
    return obj

def make_front_text(name, body, size_mm, x, z, y_offset=-0.25, align='CENTER', italic=False):
    """Subtle flush front-panel silk-screen text/symbol in optional graphics collection."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = M(size_mm)
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.extrude = M(0.18)
    if italic:
        cu.shear = 0.28
    o = bpy.data.objects.new(name, cu)
    yaw = front_yaw_rad(x)
    local_m = (Matrix.Translation((M(x), M(y_front(x) + y_offset), M(z)))
               @ Matrix.Rotation(yaw, 4, 'Z')
               @ Matrix.Rotation(math.radians(90.0), 4, 'X'))
    o.matrix_world = T_BODY @ local_m
    cu.materials.append(M_GRAPHICS)
    C_GFX.objects.link(o)
    return o

# ==============================================================================
# 1. MAIN CURVED SHELL (watertight compound-curved lenticular body)
# ==============================================================================
# Front face recessed to +16 mm inside the LCD bezel cavity so the scooped bezel
# and recessed LCD glass sit cleanly with zero shell poke-through.
def shell_front_fn(x, z):
    in_screen_x = abs(x) < 134.0
    in_screen_z = 188.0 < z < 392.0
    if in_screen_x and in_screen_z:
        return y_front(x) + 16.5
    return y_front(x) + 3.0

make_curved_slab(
    "TAM_Main_Shell",
    -HALF_W, HALF_W, 0.0, H_BODY,
    front_fn=shell_front_fn,
    back_fn=lambda x, z: y_back(x, z),
    material=M_BODY, coll=C_SHELL, nx=64, nz=48, bevel_mm=1.6
)

# Vertical 3.5" floppy drive slot on the RIGHT outer edge (+X = +209.5, render_p64.png)
# Located in lower third: z_local = 64..158 (94 mm tall x 3.8 mm wide dark recessed slot)
floppy_x = HALF_W - 0.3
floppy_y = y_front(HALF_W) + 12.5
bpy.ops.mesh.primitive_cube_add(size=1)
fl_slot = bpy.context.active_object
fl_slot.name = "Floppy_Slot_Recess"
fl_slot.scale = (M(1.6), M(3.8), M(94.0))
bpy.ops.object.transform_apply(scale=True)
fl_slot.matrix_world = T_BODY @ Matrix.Translation((M(floppy_x), M(floppy_y), M(111.0)))
fl_slot.data.materials.append(M_BLACK)
for c in fl_slot.users_collection:
    c.objects.unlink(fl_slot)
C_SHELL.objects.link(fl_slot)

# ==============================================================================
# 2. SPEAKER WINGS (left & right acoustic fabric panels, flush with outer edges)
# ==============================================================================
# Slight 0.8 mm gap between inner wing edge and center bay for crisp print parting seam
WING_GAP = 0.8
for side, nm in ((-1, "Speaker_Wing_L"), (1, "Speaker_Wing_R")):
    x0 = -HALF_W if side == -1 else (HALF_CW + WING_GAP)
    x1 = (-HALF_CW - WING_GAP) if side == -1 else HALF_W
    make_curved_slab(
        nm, x0, x1, 0.0, H_BODY,
        front_fn=lambda x, z: y_front(x) - 1.5,   # subtly proud of center bay (~1.5 mm, mac27-6900)
        back_fn=lambda x, z: y_front(x) + 4.5,    # seats cleanly into main shell
        material=M_SPEAKER, coll=C_SPEAK, nx=14, nz=28, bevel_mm=1.8
    )

# ==============================================================================
# 3. FRONT FACE — TOP TRIM, SCOOPED SCREEN BEZEL, LCD
# ==============================================================================
Z_LOWER_TOP = 184.0   # boundary between lower panel and bezel
Z_BEZEL_TOP = 396.0   # top of dark bezel (height = 212 mm)
Z_LCD_BOT   = 198.0   # 14 mm bottom bezel border
Z_LCD_TOP   = 382.0   # 14 mm top bezel border (184 mm LCD height)
X_LCD_HALF  = 123.0   # 246 mm LCD width (16.5 mm side bezel borders)

# Top champagne trim strip (279 x 8 mm, flush with top of body)
make_curved_slab(
    "Front_Top_Trim",
    -HALF_CW, HALF_CW, Z_BEZEL_TOP + 0.6, H_BODY,
    front_fn=lambda x, z: y_front(x) - 0.4,
    back_fn=lambda x, z: y_front(x) + 6.0,
    material=M_PANEL, coll=C_FRONT, nx=28, nz=4, bevel_mm=0.8
)

# Smoothly rolled/scooped 1-piece screen bezel (softly rounded industrial-design inner walls, crop-bezel.jpg)
def build_scooped_bezel():
    bm = bmesh.new()
    # Cross-section from outer front edge (t=0) smoothly rolling inward to recessed LCD edge (t=1)
    prof = [
        (0.00,  0.0),
        (0.12, -0.3),   # subtle forward roll at outer lip
        (0.28,  0.6),
        (0.48,  2.8),
        (0.70,  6.4),
        (0.88, 10.2),
        (1.00, 13.0),
    ]
    # Build 4 loops around the rectangle at each profile step (sampled along X for front curve)
    nx_seg = 24
    nz_seg = 16

    def rect_loop_pts(u_in):
        """Counter-clockwise perimeter points (x, z) interpolated between outer and inner rect."""
        ox, oz0, oz1 = HALF_CW, Z_LOWER_TOP, Z_BEZEL_TOP
        ix, iz0, iz1 = X_LCD_HALF, Z_LCD_BOT, Z_LCD_TOP
        rx = ox + (ix - ox) * u_in
        rz0 = oz0 + (iz0 - oz0) * u_in
        rz1 = oz1 + (iz1 - oz1) * u_in
        pts = []
        # Bottom edge: -rx -> +rx
        for i in range(nx_seg):
            t = i / nx_seg
            pts.append((-rx + 2.0 * rx * t, rz0))
        # Right edge: rz0 -> rz1
        for j in range(nz_seg):
            t = j / nz_seg
            pts.append((rx, rz0 + (rz1 - rz0) * t))
        # Top edge: +rx -> -rx
        for i in range(nx_seg):
            t = i / nx_seg
            pts.append((rx - 2.0 * rx * t, rz1))
        # Left edge: rz1 -> rz0
        for j in range(nz_seg):
            t = j / nz_seg
            pts.append((-rx, rz1 - (rz1 - rz0) * t))
        return pts

    rings = []
    for u_in, dy in prof:
        pts = rect_loop_pts(u_in)
        rings.append([bm.verts.new((M(x), M(y_front(x) + dy), M(z))) for x, z in pts])

    # Back closing rings (flat backing plane at y_front(x) + 15.0 mm) to make bezel watertight
    back_inner = [bm.verts.new((M(x), M(y_front(x) + 15.5), M(z))) for x, z in rect_loop_pts(1.0)]
    back_outer = [bm.verts.new((M(x), M(y_front(x) + 15.5), M(z))) for x, z in rect_loop_pts(0.0)]

    n_perim = len(rings[0])
    # Stitch front scoop profile
    for r in range(len(rings) - 1):
        for i in range(n_perim):
            j = (i + 1) % n_perim
            bm.faces.new((rings[r][i], rings[r+1][i], rings[r+1][j], rings[r][j]))
    # Stitch inner lip to back_inner
    for i in range(n_perim):
        j = (i + 1) % n_perim
        bm.faces.new((rings[-1][i], back_inner[i], back_inner[j], rings[-1][j]))
    # Stitch back_inner to back_outer
    for i in range(n_perim):
        j = (i + 1) % n_perim
        bm.faces.new((back_inner[i], back_outer[i], back_outer[j], back_inner[j]))
    # Stitch back_outer to outer front ring
    for i in range(n_perim):
        j = (i + 1) % n_perim
        bm.faces.new((back_outer[i], rings[0][i], rings[0][j], back_outer[j]))

    return finalize_mesh("Screen_Bezel", bm, M_BEZEL, C_FRONT, smooth=True)

build_scooped_bezel()

# Recessed 12.1" LCD glass panel
make_curved_slab(
    "LCD_Screen_Panel",
    -(X_LCD_HALF + 2.0), (X_LCD_HALF + 2.0), Z_LCD_BOT - 2.0, Z_LCD_TOP + 2.0,
    front_fn=lambda x, z: y_front(x) + 12.6,
    back_fn=lambda x, z: y_front(x) + 16.0,
    material=M_SCREEN, coll=C_FRONT, nx=20, nz=12, bevel_mm=0.0
)

# ==============================================================================
# 4. FRONT FACE — LOWER CONTROL PANELS & CROWNED CD-ROM DOOR
# ==============================================================================
# Crisp dark backing plate directly behind the lower panel seams (y_front + 2.2 mm)
make_curved_slab(
    "Lower_Seam_Backing",
    -HALF_CW, HALF_CW, 0.0, Z_LOWER_TOP,
    front_fn=lambda x, z: y_front(x) + 1.8,
    back_fn=lambda x, z: y_front(x) + 6.0,
    material=M_DARK, coll=C_FRONT, nx=28, nz=16, bevel_mm=0.0
)

X_CD_HALF = 83.0   # 166 mm CD bay; left & right control strips = 56.5 mm each
SEAM_HALF = 0.65   # 1.3 mm crisp vertical parting seams

# Left control strip panel (-139.5 .. -83.65)
make_curved_slab(
    "Lower_Panel_Left",
    -HALF_CW, -X_CD_HALF - SEAM_HALF, 0.0, Z_LOWER_TOP - 0.8,
    front_fn=lambda x, z: y_front(x),
    back_fn=lambda x, z: y_front(x) + 4.0,
    material=M_PANEL, coll=C_FRONT, nx=10, nz=18, bevel_mm=0.5
)

# Right control strip panel (+83.65 .. +139.5)
make_curved_slab(
    "Lower_Panel_Right",
    X_CD_HALF + SEAM_HALF, HALF_CW, 0.0, Z_LOWER_TOP - 0.8,
    front_fn=lambda x, z: y_front(x),
    back_fn=lambda x, z: y_front(x) + 4.0,
    material=M_PANEL, coll=C_FRONT, nx=10, nz=18, bevel_mm=0.5
)

# CD-ROM header strip above door (z = 166.5 .. 183.2) — gently convex pillow roll tucking into top seam (mir-side-C.jpg)
def cd_header_front(x, z):
    t = max(0.0, min(1.0, (z - 166.5) / (183.2 - 166.5)))
    # Smoothly rolls outward in upper-middle and tucks 2.4 mm back at the bottom seam
    roll = -0.6 * math.sin(t * math.pi) + 2.4 * ((1.0 - t) ** 2.2)
    return y_front(x) + roll

make_curved_slab(
    "CD_Header_Strip",
    -X_CD_HALF + SEAM_HALF, X_CD_HALF - SEAM_HALF, 166.5, Z_LOWER_TOP - 0.8,
    front_fn=cd_header_front,
    back_fn=lambda x, z: y_front(x) + 5.0,
    material=M_PANEL, coll=C_FRONT, nx=20, nz=12, bevel_mm=0.5
)

# Crowned CD-ROM door (z = 0.6 .. 164.8) — iconic smooth rollover lip at top + gentle crown (mir-side-C.jpg, crop-panel.jpg)
def cd_door_front(x, z):
    t = max(0.0, min(1.0, (z - 0.6) / (164.8 - 0.6)))
    # Gentle overall forward crown peaking around upper third (~2.4 mm proud)
    crown = -2.4 * (t ** 0.75) * (1.0 - 0.15 * t)
    # Prominent smooth top rollover lip in top ~8 mm (t > 0.92) curving cleanly back into the dark top shadow gap
    if t > 0.91:
        u = (t - 0.91) / 0.09
        roll_back = 4.6 * (1.0 - math.sqrt(max(0.0, 1.0 - u * u)))
        crown += roll_back
    return y_front(x) + crown

make_curved_slab(
    "CD_ROM_Door",
    -X_CD_HALF + SEAM_HALF, X_CD_HALF - SEAM_HALF, 0.6, 164.8,
    front_fn=cd_door_front,
    back_fn=lambda x, z: y_front(x) + 5.0,
    material=M_PANEL, coll=C_FRONT, nx=24, nz=36, bevel_mm=0.7
)

# CD door finger pull slot (right of center, x=+46, z=82) + bright satin bottom highlight lip (crop-panel.jpg)
door_y_pull = cd_door_front(46.0, 82.0)
dy_pull = door_y_pull - y_front(46.0)
make_front_box("CD_Door_Pull_Slot", 25.0, 3.6, 4.2, 46.0, 82.0, dy_pull + 1.0, M_BLACK, C_FRONT, bevel_mm=0.5)
make_front_box("CD_Door_Pull_Lip",  24.2, 1.2, 0.9, 46.0, 79.8, dy_pull - 0.1, M_CHAMP_LIP, C_FRONT, bevel_mm=0.25)

# CD door physical 6-color 3D rainbow Apple logo (centered x=0, z=82)
door_y_logo = cd_door_front(0.0, 82.0)
logo_front_mat = (T_BODY
                  @ Matrix.Translation((M(0.0), M(door_y_logo - 0.35), M(82.0)))
                  @ Matrix.Rotation(math.radians(90.0), 4, 'X'))
make_apple_logo_3d("Logo_Front_CD", 12.5, 1.0, logo_front_mat, M_CTRL, C_FRONT, rainbow=True)

# ---- Left control strip hardware (crop-panel.jpg, mir-side-C.jpg) ----
def add_rocker_bar(name, x, z, slot_h=35.0, bar_h=32.0):
    # Deep crisp dark trough + slender metallic capsule rocker bar
    make_front_box(name + "_Slot", 4.0, 3.0, slot_h, x, z, 0.9, M_DARK, C_FRONT, bevel_mm=0.4)
    make_front_box(name + "_Bar",  2.3, 3.0, bar_h,  x, z, -0.5, M_CTRL, C_FRONT, bevel_mm=0.8)

# Outer column x=-123, inner column x=-99
add_rocker_bar("Ctrl_Brightness", -123.0, 148.0, 35.0, 32.0)
add_rocker_bar("Ctrl_Volume",     -123.0, 100.0, 35.0, 32.0)
add_rocker_bar("Ctrl_TVChan",     -99.0,  100.0, 35.0, 32.0)

# Mute & TV/Mac small domed metallic buttons (z=68)
for nm, bx in (("Btn_Mute", -123.0), ("Btn_TVMac", -99.0)):
    make_front_cyl(nm + "_Collar", 3.5, 2.4, bx, 68.0, 0.7, M_DARK, C_FRONT, segs=24, bevel_mm=0.25)
    make_front_cyl(nm,             2.8, 2.6, bx, 68.0, -0.5, M_CTRL, C_FRONT, segs=24, bevel_mm=0.85)

# IR receiver glossy dark window (x=-123, z=36)
make_front_cyl("IR_Receiver_Ring", 3.8, 2.0, -123.0, 36.0, 0.6, M_DARK,  C_FRONT, segs=24, bevel_mm=0.2)
make_front_cyl("IR_Receiver",      3.4, 2.0, -123.0, 36.0, 0.3, M_BLACK, C_FRONT, segs=24, bevel_mm=0.3)

# Headphone jack with sleek metallic rim (x=-123, z=15)
make_front_cyl("Jack_HP_Outer", 3.4, 2.2, -123.0, 15.0, 0.4, M_DARK,      C_FRONT, segs=24, bevel_mm=0.3)
make_front_cyl("Jack_HP_Rim",   2.7, 2.2, -123.0, 15.0, 0.2, M_CHAMP_LIP, C_FRONT, segs=24, bevel_mm=0.2)
make_front_cyl("Jack_HP_Hole",  1.8, 2.6, -123.0, 15.0, 0.0, M_BLACK,     C_FRONT, segs=20, bevel_mm=0.1)

# Power LED glowing emerald jewel (x=-99, z=15)
make_front_cyl("Power_LED_Ring", 2.3, 1.8, -99.0, 15.0, 0.4, M_DARK, C_FRONT, segs=20, bevel_mm=0.2)
make_front_cyl("Power_LED",      1.8, 2.2, -99.0, 15.0, -0.2, M_LED, C_FRONT, segs=20, bevel_mm=0.5)

# ---- Right control strip hardware (crop-panel.jpg, mir-side-C.jpg) ----
# CD eject tall narrow rectangular button (7.6 x 24 mm, x=+98, z=148)
make_front_box("Btn_Eject_Pocket", 9.4, 3.0, 26.2, 98.0, 148.0, 0.9, M_DARK, C_FRONT, bevel_mm=0.35)
make_front_box("Btn_Eject",        7.6, 3.4, 24.0, 98.0, 148.0, -0.7, M_CTRL, C_FRONT, bevel_mm=0.85)

# 3-segment slender vertical CD transport rocker (x=+112, z=90)
make_front_box("CD_Transport_Slot", 4.0, 3.0, 60.0, 112.0, 90.0, 0.9, M_DARK, C_FRONT, bevel_mm=0.4)
for i, bz in enumerate((109.5, 90.0, 70.5)):
    make_front_box(f"CD_Transport_Bar_{i}", 2.3, 3.0, 17.2, 112.0, bz, -0.5, M_CTRL, C_FRONT, bevel_mm=0.8)

# ---- Optional Front Silk-Screen Graphics & Icons (06_Front_Graphics_Optional) ----
# Left strip: +/- symbols, icon markers, TV/Mac label
make_front_text("Gfx_Bri_Plus",  "+", 4.2, -123.0, 170.5)
make_front_text("Gfx_Bri_Minus", "-", 4.2, -123.0, 126.5)
make_front_text("Gfx_Bri_Icon",  "*", 4.6, -131.5, 148.0)

make_front_text("Gfx_Vol_Plus",  "+", 4.2, -123.0, 122.0)
make_front_text("Gfx_Vol_Minus", "-", 4.2, -123.0,  78.5)
make_front_text("Gfx_Vol_Icon",  "(", 3.8, -131.5, 100.0)

make_front_text("Gfx_TV_Plus",   "+", 4.2,  -99.0, 122.0)
make_front_text("Gfx_TV_Minus",  "-", 4.2,  -99.0,  78.5)
make_front_text("Gfx_TV_Icon",   "o", 3.6, -108.0, 100.0)
make_front_text("Gfx_TVMac_Lbl", "TV/Mac", 2.6, -99.0, 59.5)

# Right strip: Eject symbol, CD transport icons, SOUND BY BOSE logo
make_front_text("Gfx_Eject_Icon", "^",     3.8,  90.0, 152.0)
make_front_text("Gfx_CD_Next",    ">|",    3.2, 112.0, 125.0)
make_front_text("Gfx_CD_Play",    ">||",   3.2, 120.5,  90.0)
make_front_text("Gfx_CD_Prev",    "|<",    3.2, 112.0,  55.5)
make_front_text("Gfx_SoundBy",    "SOUND BY", 2.1,  97.0, 9.5, align='CENTER')
make_front_text("Gfx_Bose",       "BOSE",     4.6, 121.0, 9.8, align='CENTER', italic=True)

# ==============================================================================
# 5. REAR DETAILS (all conforming to the curved back surface, 100% 3D geometry)
# ==============================================================================
# 5a. Top curved ventilation band (z = 368..395, x = -182..+182)
# Recessed dark channel + physical vertical louver ribs (0.4mm-nozzle friendly!)
make_curved_slab(
    "Rear_Top_Vent_Recess",
    -182.0, 182.0, 368.0, 395.0,
    front_fn=lambda x, z: y_back(x, z) - 3.0,
    back_fn=lambda x, z: y_back(x, z) + 0.6,
    material=M_DARK, coll=C_BACK, nx=36, nz=4, bevel_mm=0.4
)
# Physical vent grille bars spanning the top band (finer 5.5 mm pitch)
for i in range(65):
    vx = -176.0 + i * 5.5
    make_back_box(f"Rear_Vent_Rib_{i}", 1.8, 26.0, 1.8, vx, 381.5, 0.3, M_BODY, C_BACK, bevel_mm=0.2)
for vz in (372.5, 377.0, 381.5, 386.0, 390.5):
    make_curved_slab(
        f"Rear_Vent_HBar_{int(vz*10)}",
        -182.0, 182.0, vz - 0.85, vz + 0.85,
        front_fn=lambda x, z: y_back(x, z) - 1.0,
        back_fn=lambda x, z: y_back(x, z) + 1.2,
        material=M_BODY, coll=C_BACK, nx=32, nz=2, bevel_mm=0.15
    )

# 5b. Raised curved central rear access cover (x = -114..+114, z = 78..354, ifixit-step1-rear.jpg)
def rear_cover_back(x, z):
    # Slight chamfer taper near left/right edges so cover blends cleanly
    edge_dist = 114.0 - abs(x)
    taper = min(1.0, edge_dist / 8.0)
    return y_back(x, z) + 7.5 * (0.4 + 0.6 * taper)

make_curved_slab(
    "Rear_Access_Cover",
    -114.0, 114.0, 78.0, 354.0,
    front_fn=lambda x, z: y_back(x, z) - 3.0,
    back_fn=rear_cover_back,
    material=M_BODY, coll=C_BACK, nx=28, nz=28, bevel_mm=1.6
)

# Physical 6-color 3D Apple logo on rear access cover (x=0, z=255)
rear_logo_mat = T_BODY @ make_back_obj_matrix(0.0, 255.0, dy_out=8.0)
make_apple_logo_3d("Logo_Rear_Cover", 12.5, 1.0, rear_logo_mat, M_CTRL, C_BACK, rainbow=True)

# Two release latch notches at bottom corners of rear cover
for sx in (-94.0, 94.0):
    make_back_box(f"Rear_Cover_Latch_{int(sx)}", 22.0, 7.0, 4.0, sx, 82.0, 7.2, M_DARK, C_BACK, bevel_mm=0.5)

# 5c. Real 3D circular sunburst fan vent (viewer top-right from behind = machine-left x=-152, z=315)
FAN_X, FAN_Z = -152.0, 315.0
make_back_cyl("Rear_Fan_OuterRim", 27.0, 3.2, FAN_X, FAN_Z, 0.8, M_BODY, C_BACK, segs=40, bevel_mm=0.8)
make_back_cyl("Rear_Fan_Bowl",     23.0, 2.8, FAN_X, FAN_Z, 1.2, M_DARK, C_BACK, segs=40, bevel_mm=0.2)
make_back_cyl("Rear_Fan_Hub",       7.5, 3.6, FAN_X, FAN_Z, 1.5, M_BODY, C_BACK, segs=28, bevel_mm=0.6)
# 12 physical radial sunburst spokes
fan_base_mat = T_BODY @ make_back_obj_matrix(FAN_X, FAN_Z, dy_out=1.8)
for k in range(12):
    ang = math.radians(k * 30.0)
    bpy.ops.mesh.primitive_cube_add(size=1)
    sp = bpy.context.active_object
    sp.name = f"Rear_Fan_Spoke_{k}"
    sp.scale = (M(2.6), M(17.0), M(2.6))
    bpy.ops.object.transform_apply(scale=True)
    # Offset spoke radially outward from hub
    local_m = Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((0.0, M(14.5), 0.0))
    sp.matrix_world = fan_base_mat @ local_m
    sp.data.materials.append(M_BODY)
    for c in sp.users_collection:
        c.objects.unlink(sp)
    C_BACK.objects.link(sp)

# 5d. Machine-left recessed port bay & cover plate (viewer-right from behind: x=-178..-118)
make_curved_slab(
    "Rear_SidePort_Seam",
    -178.0, -118.0, 112.0, 206.0,
    front_fn=lambda x, z: y_back(x, z) - 3.0,
    back_fn=lambda x, z: y_back(x, z) + 0.8,
    material=M_DARK, coll=C_BACK, nx=10, nz=12, bevel_mm=0.3
)
make_curved_slab(
    "Rear_SidePort_Cover",
    -176.5, -119.5, 113.5, 204.5,
    front_fn=lambda x, z: y_back(x, z) - 2.0,
    back_fn=lambda x, z: y_back(x, z) + 2.2,
    material=M_BODY, coll=C_BACK, nx=10, nz=12, bevel_mm=0.8
)
# Lower cable guide comb teeth (z=86)
make_back_box("Rear_CableGuide_Base", 54.0, 12.0, 4.0, -148.0, 86.0, 1.5, M_BODY, C_BACK, bevel_mm=0.6)
for i in range(6):
    gx = -170.0 + i * 9.0
    make_back_box(f"Rear_CableGuide_Tooth_{i}", 3.0, 9.0, 5.0, gx, 87.0, 3.2, M_DARK, C_BACK, bevel_mm=0.4)

# 5e. Bottom I/O connector recess & physical ports (z=62, x=-114..+114, crop_conn5.png)
make_curved_slab(
    "Rear_IO_Channel",
    -116.0, 116.0, 50.0, 76.0,
    front_fn=lambda x, z: y_back(x, z) - 3.0,
    back_fn=lambda x, z: y_back(x, z) + 3.2,
    material=M_CTRL, coll=C_BACK, nx=24, nz=4, bevel_mm=0.8
)
# Machine +X (left as viewed from behind) -> -X (right as viewed from behind):
# Power button, Bass cable socket, Headphone out, Mic in, DB-25 SCSI, TV coax, FM coax, Security lock
make_back_cyl("IO_Power_Btn",   5.5, 4.5,  104.0, 62.0, 3.5, M_DARK,  C_BACK, segs=24)
make_back_cyl("IO_Bass_Sock",  10.0, 6.0,   84.0, 62.0, 3.5, M_BLACK, C_BACK, segs=28)
make_back_cyl("IO_Audio_Out",   3.8, 4.5,   58.0, 62.0, 3.5, M_BLACK, C_BACK, segs=20)
make_back_cyl("IO_Audio_In",    3.8, 4.5,   40.0, 62.0, 3.5, M_BLACK, C_BACK, segs=20)
make_back_box("IO_SCSI_Shroud", 46.0, 13.0, 5.0,  2.0, 62.0, 4.2, M_METAL, C_BACK, bevel_mm=1.0)
make_back_box("IO_SCSI_Inner",  38.0,  8.0, 4.0,  2.0, 62.0, 5.2, M_BLACK, C_BACK, bevel_mm=0.4)
for nm, cx in (("IO_TV_Coax", -40.0), ("IO_FM_Coax", -60.0)):
    make_back_cyl(nm,          5.5, 9.0, cx, 62.0, 5.2, M_METAL, C_BACK, segs=24)
    make_back_cyl(nm + "_Pin", 2.0, 4.0, cx, 62.0, 8.2, M_BLACK, C_BACK, segs=16)
make_back_cyl("IO_SecLock_Boss", 9.0, 4.5, -96.0, 62.0, 3.5, M_DARK,  C_BACK, segs=24)
make_back_box("IO_SecLock_Slot", 3.0, 8.0, 3.0, -96.0, 62.0, 5.0, M_BLACK, C_BACK, bevel_mm=0.2)

# ==============================================================================
# 6. HORSESHOE / U-RING STAND (continuous horizontal loop on Z=0 + front stanchions)
# ==============================================================================
# Verified from mac27-6900.jpg, ifixit-step1-rear.jpg, flip-154.jpg, crop-legs.jpg, render_p64.png:
# - Two tapered front toes at x=±192 extending forward to y=-34 mm
# - Sweeping smoothly backward in one continuous U-arc resting flat on Z=0 to y=+218 mm
# - Total front-to-back footprint = 252 mm (~10" Apple spec!)
# - Two short vertical stanchions rising from the feet into bottom corners of body

def build_horseshoe_stand():
    # Centerline path in XY plane (from left toe tip -> around rear U-arc -> right toe tip)
    pts_xy = []
    # Left front toe: (-194, -34) -> (-190, 10)
    pts_xy.append((-194.0, -34.0))
    pts_xy.append((-193.0, -18.0))
    pts_xy.append((-191.0,  -2.0))
    pts_xy.append((-188.0,  18.0))
    pts_xy.append((-182.0,  42.0))

    # Smooth elliptical rear U-arc from left (-182, 42) around back (0, 218) to right (+182, 42)
    rx = 182.0
    ry = 176.0
    yc = 42.0
    n_arc = 44
    for i in range(1, n_arc):
        ang = math.pi - (math.pi * i / n_arc)   # pi -> 0
        px = rx * math.cos(ang)
        py = yc + ry * math.sin(ang)
        pts_xy.append((px, py))

    # Right front toe: (+182, 42) -> (+194, -34)
    pts_xy.append((182.0,  42.0))
    pts_xy.append((188.0,  18.0))
    pts_xy.append((191.0,  -2.0))
    pts_xy.append((193.0, -18.0))
    pts_xy.append((194.0, -34.0))

    # Rounded-bottom / flat-base D-profile cross-section (flat on Z=0 for FDM printing!)
    # Normalized (u_width in [-1..1], v_height in [0..1])
    sec_pts = [
        (-0.85, 0.00),
        ( 0.85, 0.00),
        ( 1.00, 0.25),
        ( 0.92, 0.65),
        ( 0.65, 0.95),
        ( 0.00, 1.00),
        (-0.65, 0.95),
        (-0.92, 0.65),
        (-1.00, 0.25),
    ]

    bm = bmesh.new()
    rings = []
    n_pts = len(pts_xy)
    for idx, (px, py) in enumerate(pts_xy):
        # Tangent vector in XY
        if idx == 0:
            tx, ty = pts_xy[1][0] - px, pts_xy[1][1] - py
        elif idx == n_pts - 1:
            tx, ty = px - pts_xy[idx-1][0], py - pts_xy[idx-1][1]
        else:
            tx, ty = pts_xy[idx+1][0] - pts_xy[idx-1][0], pts_xy[idx+1][1] - pts_xy[idx-1][1]
        ln = math.hypot(tx, ty) or 1.0
        tx, ty = tx / ln, ty / ln
        # Normal in XY (perpendicular to tangent)
        nx, ny = -ty, tx

        # Taper width and height gracefully at the very front toe tips
        if idx in (0, n_pts - 1):
            half_w, h = 4.5, 6.0
        elif idx in (1, n_pts - 2):
            half_w, h = 7.5, 9.5
        else:
            half_w, h = 8.5, 11.5

        ring = []
        for su, sv in sec_pts:
            vx = px + nx * (su * half_w)
            vy = py + ny * (su * half_w)
            vz = sv * h
            ring.append(bm.verts.new((M(vx), M(vy), M(vz))))
        rings.append(ring)

    n_sec = len(sec_pts)
    for r in range(len(rings) - 1):
        for i in range(n_sec):
            j = (i + 1) % n_sec
            bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    # Cap both toe tips cleanly
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    finalize_mesh("Stand_Horseshoe_Loop", bm, M_STAND, C_STAND, smooth=True, apply_recline=False)

    # Vertical stanchions rising from front feet (x=±190, y=4, z=6) into bottom corners of TAM body
    for side, nm in ((-1, "Stand_Stanchion_L"), (1, "Stand_Stanchion_R")):
        bm_s = bmesh.new()
        sx = side * 190.0
        # Target point inside bottom corner of reclined TAM body
        top_x, top_y, top_z = to_world_mm(side * 190.0, y_front(190.0) + 14.0, 6.0)
        # Loft 5 cross-sections from foot (z=5) up into body corner (top_z)
        levels = [
            (sx,  2.0,  5.0,  7.5, 11.5),
            (sx,  2.5, 14.0,  7.0, 10.0),
            (sx,  3.2, 24.0,  6.5,  9.5),
            (sx, top_y, top_z - 3.0, 6.5, 9.5),
            (sx, top_y, top_z + 4.0, 6.5, 9.5),
        ]
        s_rings = []
        for lx, ly, lz, hw, hd in levels:
            r = []
            for k in range(12):
                a = 2.0 * math.pi * k / 12
                r.append(bm_s.verts.new((M(lx + hw * math.cos(a)), M(ly + hd * math.sin(a)), M(lz))))
            s_rings.append(r)
        for r in range(len(s_rings) - 1):
            for i in range(12):
                j = (i + 1) % 12
                bm_s.faces.new((s_rings[r][i], s_rings[r][j], s_rings[r+1][j], s_rings[r+1][i]))
        bm_s.faces.new(list(reversed(s_rings[0])))
        bm_s.faces.new(s_rings[-1])
        finalize_mesh(nm, bm_s, M_STAND, C_STAND, smooth=True, apply_recline=False)

build_horseshoe_stand()

# ==============================================================================
# 7. STUDIO FLOOR, LIGHTING, CAMERAS & RENDERS
# ==============================================================================
bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object
fl.name = "Studio_Floor"
fl.data.materials.append(M_FLOOR)

w = bpy.data.worlds.new("StudioWorld")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.72, 0.71, 0.69, 1.0)
bg.inputs["Strength"].default_value = 0.42

aim = bpy.data.objects.new("Light_Aim", None)
aim.location = (0.0, M(40.0), M(220.0))
sc.collection.objects.link(aim)

def add_area_light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO')
    con.target = aim
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    return lo

add_area_light("Key_Light",  (-0.5, -1.1, 1.55), 115, 0.75)
add_area_light("Fill_Light", ( 1.2, -0.9, 0.85),  45, 1.1)
add_area_light("Rim_Light",  ( 0.2,  1.4, 1.20),  70, 1.0)

out_blend = os.path.join(HERE, "tam_main.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

def render_view(name, loc_mm, tgt_mm, lens=55, ortho=False, ortho_scale=0.65):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    cam.location = tuple(M(v) for v in loc_mm)
    tgt = bpy.data.objects.new(name + "_tgt", None)
    tgt.location = tuple(M(v) for v in tgt_mm)
    con = cam.constraints.new('TRACK_TO')
    con.target = tgt
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    sc.collection.objects.link(cam)
    sc.collection.objects.link(tgt)
    sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"main_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered:", name)

render_view("front",         (0, -1350, 230),   (0, 20, 225),   lens=65)
render_view("front_closeup", (0,  -620, 128),   (0, 10, 125),   lens=68)
render_view("34",            (680, -960, 420),  (0, 40, 210),   lens=52)
render_view("side",          (1350, 80, 230),   (0, 80, 220),   lens=75)
render_view("top",           (0, 75, 1300),     (0, 75, 220),   lens=65)
render_view("back",          (0, 1250, 250),    (0, 80, 220),   lens=60)
print("ALL RENDERS COMPLETE")
