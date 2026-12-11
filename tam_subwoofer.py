"""Apple Twentieth Anniversary Macintosh (1997) — 1:1 3D-printable Bose Acoustimass Base Unit.

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_subwoofer.py

References:
  - references/images/vcfb-2019.jpg (straight-on front proportions, arched bass mouth, two-tone collar)
  - references/images/prague-apple-museum.jpg (3/4 silhouette, top floating acoustic disc, Apple/BOSE placement)
  - references/images/flickr-15264075710.jpg, berlin-2014.jpg (top/side elongated oval depth & cable exit)
  - Apple official dimensions: 270 mm H x 211 mm W x 298 mm D (10.63" x 8.31" x 11.75").

Coordinate convention:
  - X: right (+X) / left (-X), symmetric about X=0 (max width 211 mm)
  - Y: back (+Y) / front (-Y), symmetric about Y=0 (max depth 298 mm)
  - Z: up (+Z), desk plane at Z=0 (total height 270 mm)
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
sc.render.resolution_x, sc.render.resolution_y = 1100, 1000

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
            b.inputs["Coat Roughness"].default_value = 0.25
        except KeyError:
            pass
    return m

# Matches TAM main unit palette (warm champagne-bronze body, darker olive-graphite collar & base)
M_BODY     = mat("sub_champagne",   "#685E50", rough=0.36, metal=0.28, coat=0.12)
M_COLLAR   = mat("sub_collar_dark", "#3C3B38", rough=0.46, metal=0.08, coat=0.05)
M_BASE     = mat("sub_base_dark",   "#2C2B29", rough=0.44, metal=0.08, coat=0.10)
M_PORT     = mat("sub_port_shadow", "#0A0A0B", rough=0.75, metal=0.0)
M_BOSE     = mat("bose_wordmark",   "#D5D0C6", rough=0.40, metal=0.18)
M_METAL    = mat("port_metal",      "#A6A29B", rough=0.28, metal=0.85)
M_FLOOR    = mat("floor",           "#C6C2BC", rough=0.88, metal=0.0)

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

C_BASE   = make_coll("01_Sub_Base_Plinth")
C_BODY   = make_coll("02_Sub_Main_Body")
C_COLLAR = make_coll("03_Sub_Upper_Collar")
C_REAR   = make_coll("04_Sub_Rear_Ports")
C_GFX    = make_coll("05_Sub_Logos_Optional")

# ---------------- exact 1:1 parametric profile (mm) ----------------
H_TOTAL   = 270.0   # 10.63"
RX_MAX    = 105.5   # 211.0 mm width (8.31")
RY_MAX    = 149.0   # 298.0 mm depth (11.75")
Z_SEAM    = 216.0   # crisp horizontal seam between champagne body and dark upper collar
Z_BELLY   =  68.0   # height of maximum oval girth

def scale_at_z(z):
    """Smooth sculpted barrel-taper profile from vcfb-2019.jpg & prague-apple-museum.jpg.
    Peaks at 1.000 around z=68 mm, tucks gently toward base, tapers cleanly upward to 0.72 at top rim."""
    z = max(0.0, min(H_TOTAL, z))
    if z <= Z_BELLY:
        # Gentle tuck toward bottom (0.915 at z=0 -> 1.000 at z=68)
        t = z / Z_BELLY
        return 0.915 + 0.085 * math.sin(t * math.pi * 0.5)
    else:
        # Smooth organic convex taper from z=68 (1.000) to z=262 (0.725), rolling slightly at top shoulder
        t = (z - Z_BELLY) / (H_TOTAL - Z_BELLY)
        s = 1.0 - 0.265 * (t ** 1.18)
        if z > 256.0:
            rt = (z - 256.0) / (H_TOTAL - 256.0)
            s -= 0.045 * (rt * rt)
        return s

def radii_at_z(z):
    s = scale_at_z(z)
    return RX_MAX * s, RY_MAX * s

def front_slope_rad(z):
    """Outward front (-Y) surface tilt angle around X at height z."""
    dz = 1.0
    _, ry1 = radii_at_z(max(0.0, z - dz))
    _, ry2 = radii_at_z(min(H_TOTAL, z + dz))
    # Front surface is at y = -ry(z); dy/dz = -(ry2 - ry1) / (2*dz)
    dy_dz = -(ry2 - ry1) / (2.0 * dz)
    return math.atan(dy_dz)

def front_arch_z(theta):
    """Bottom edge height of the champagne main body around circumference theta.
    theta = -pi/2 is dead-front (-Y). Creates the iconic arched front bass-port cutout!"""
    # Angular distance from dead-front (-pi/2)
    ang = math.atan2(math.sin(theta + math.pi * 0.5), math.cos(theta + math.pi * 0.5))
    arch_half = math.radians(62.0)   # spans ~124 degrees across the front
    if abs(ang) < arch_half:
        u = math.cos((ang / arch_half) * math.pi * 0.5)
        return 11.0 + 25.0 * (u ** 1.45)   # sweeps smoothly from 11 mm up to 36 mm at center front!
    return 11.0

# ---------------- mesh helper ----------------
def finalize_mesh(name, bm, material, coll, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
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
            for p in me.polygons:
                p.use_smooth = True
        obj.select_set(False)
    return obj

# ==============================================================================
# 1. RECESSED DARK BASE PLINTH + INTERNAL ACOUSTIC SHADOW CAVITY (Z = 0..38 mm)
# ==============================================================================
def build_base_plinth():
    bm = bmesh.new()
    n_seg = 96
    # Outer sculpted base lip resting flat on desk (Z=0..14 mm), then stepping inward to form the dark recessed mouth
    prof = [
        (0.0,  0.900),
        (2.5,  0.916),
        (6.5,  0.922),
        (10.5, 0.918),
        (12.5, 0.905),
        (14.0, 0.840),   # steps smoothly inward behind the front arched bass mouth!
        (36.0, 0.840),
    ]
    rings = []
    for z, sc_f in prof:
        rx, ry = RX_MAX * sc_f, RY_MAX * sc_f
        ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            ring.append(bm.verts.new((M(rx * math.cos(th)), M(ry * math.sin(th)), M(z))))
        rings.append(ring)

    for r in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    bm.faces.new(list(reversed(rings[0])))   # flat bottom on Z=0
    bm.faces.new(rings[-1])                  # solid top cap inside body
    finalize_mesh("Sub_Base_Plinth", bm, M_BASE, C_BASE, smooth=True)

    # Deep dark recessed shadow wall inside the front arched mouth
    bm_p = bmesh.new()
    r_bot, r_top = [], []
    for i in range(n_seg):
        th = 2.0 * math.pi * i / n_seg
        r_bot.append(bm_p.verts.new((M(RX_MAX * 0.855 * math.cos(th)), M(RY_MAX * 0.855 * math.sin(th)), M(12.5))))
        r_top.append(bm_p.verts.new((M(RX_MAX * 0.855 * math.cos(th)), M(RY_MAX * 0.855 * math.sin(th)), M(42.0))))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm_p.faces.new((r_bot[i], r_bot[j], r_top[j], r_top[i]))
    bm_p.faces.new(list(reversed(r_bot)))
    bm_p.faces.new(r_top)
    finalize_mesh("Sub_BassPort_ShadowCore", bm_p, M_PORT, C_BASE, smooth=True)

build_base_plinth()

# ==============================================================================
# 2. MAIN CHAMPAGNE BODY SHELL (Z = arch(theta) .. Z_SEAM=216 mm, thick watertight wall)
# ==============================================================================
def build_main_body():
    bm = bmesh.new()
    n_seg = 96
    n_z   = 32
    wall  = 5.5   # solid 5.5 mm printable wall thickness (thick enough for crisp arched lip!)

    outer_rings = []
    inner_rings = []
    for k in range(n_z + 1):
        v = k / n_z
        o_ring = []
        i_ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            z_bot = front_arch_z(th)
            z = z_bot + (Z_SEAM - 0.6 - z_bot) * v
            rx, ry = radii_at_z(z)
            # Subtle 0.4 mm inset bevel at top seam (k==n_z) for crisp parting line
            inset = 0.6 if k == n_z else (0.5 if k == 0 else 0.0)
            o_ring.append(bm.verts.new((M((rx - inset) * math.cos(th)), M((ry - inset) * math.sin(th)), M(z))))
            i_ring.append(bm.verts.new((M((rx - wall) * math.cos(th)),  M((ry - wall) * math.sin(th)),  M(z))))
        outer_rings.append(o_ring)
        inner_rings.append(i_ring)

    # Outer wall + inner wall
    for k in range(n_z):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((outer_rings[k][i], outer_rings[k][j], outer_rings[k+1][j], outer_rings[k+1][i]))
            bm.faces.new((inner_rings[k][j], inner_rings[k][i], inner_rings[k+1][i], inner_rings[k+1][j]))
    # Bottom arched rim + top seam rim (closes shell completely watertight!)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((outer_rings[0][j], outer_rings[0][i], inner_rings[0][i], inner_rings[0][j]))
        bm.faces.new((outer_rings[-1][i], outer_rings[-1][j], inner_rings[-1][j], inner_rings[-1][i]))

    finalize_mesh("Sub_Main_Body_Shell", bm, M_BODY, C_BODY, smooth=True)

build_main_body()

# ==============================================================================
# 3. DARK OLIVE-GRAPHITE UPPER COLLAR + FLOATING CIRCULAR TOP DISC (Z = 216..270 mm)
# ==============================================================================
def build_upper_collar_and_disc():
    n_seg = 96
    # 3a. Outer sculpted upper collar sweeping from Z_SEAM (216) over shoulder (270) down into circular moat (252)
    bm = bmesh.new()
    # Ring sequence: (z_mm, rx_mm, ry_mm)
    collar_pts = []
    # Seam lip -> outer curved shoulder
    for k in range(14):
        z = Z_SEAM + (H_TOTAL - Z_SEAM) * (k / 13.0)
        rx, ry = radii_at_z(z)
        if k == 0:
            rx -= 0.5; ry -= 0.5
        collar_pts.append((z, rx, ry))

    # Top flat-crowned shoulder curving smoothly inward to the circular acoustic moat (r=57 mm, centered slightly forward y=-6)
    top_rx, top_ry = radii_at_z(H_TOTAL)
    moat_r = 57.5
    shoulder_steps = [
        (270.0, top_rx * 0.94, top_ry * 0.94, 0.0),
        (269.6, top_rx * 0.84, top_ry * 0.84, -2.0),
        (268.2, moat_r + 3.5,  moat_r + 3.5,  -5.0),
        (265.5, moat_r + 0.8,  moat_r + 0.8,  -5.0),
        (251.0, moat_r,        moat_r,        -5.0),   # bottom of dark circular acoustic moat
    ]

    rings = []
    for z, rx, ry in collar_pts:
        rings.append([bm.verts.new((M(rx * math.cos(2*math.pi*i/n_seg)),
                                    M(ry * math.sin(2*math.pi*i/n_seg)), M(z))) for i in range(n_seg)])
    for z, rx, ry, yc in shoulder_steps:
        rings.append([bm.verts.new((M(rx * math.cos(2*math.pi*i/n_seg)),
                                    M(yc + ry * math.sin(2*math.pi*i/n_seg)), M(z))) for i in range(n_seg)])

    # Bottom inner closing ring at Z_SEAM to keep collar watertight
    seam_rx, seam_ry = radii_at_z(Z_SEAM)
    rings.append([bm.verts.new((M((seam_rx - 6.0) * math.cos(2*math.pi*i/n_seg)),
                                M((seam_ry - 6.0) * math.sin(2*math.pi*i/n_seg)), M(Z_SEAM))) for i in range(n_seg)])

    for r in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    # Stitch inner bottom ring back to outer seam ring
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((rings[-1][i], rings[-1][j], rings[0][j], rings[0][i]))

    finalize_mesh("Sub_Upper_Collar", bm, M_COLLAR, C_COLLAR, smooth=True)

    # Dark acoustic moat floor disc (Z = 250.5..252.0 mm)
    bpy.ops.mesh.primitive_cylinder_add(radius=M(moat_r + 1.0), depth=M(3.0),
                                        location=(0.0, M(-5.0), M(250.5)), vertices=n_seg)
    mf = bpy.context.active_object
    mf.name = "Sub_Moat_Floor"
    mf.data.materials.append(M_PORT)
    for c in mf.users_collection: c.objects.unlink(mf)
    C_COLLAR.objects.link(mf)

    # 3b. Floating circular top acoustic disc (r=47.5 mm, gently domed to Z=269.6 mm, prague-apple-museum.jpg)
    bm_d = bmesh.new()
    disc_r = 47.5
    yc = -5.0
    # Pedestal stem + flared circular floating cap
    d_prof = [
        (251.0, 26.0),   # stem rooted cleanly to moat floor (printable!)
        (262.0, 26.0),
        (263.5, disc_r - 2.0),
        (266.5, disc_r),
        (268.2, disc_r - 0.8),
        (269.2, disc_r - 4.0),
        (269.7, disc_r * 0.55),
        (269.9, 1.5),
    ]
    d_rings = []
    for z, rad in d_prof:
        d_rings.append([bm_d.verts.new((M(rad * math.cos(2*math.pi*i/n_seg)),
                                        M(yc + rad * math.sin(2*math.pi*i/n_seg)), M(z))) for i in range(n_seg)])
    for r in range(len(d_rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm_d.faces.new((d_rings[r][i], d_rings[r][j], d_rings[r+1][j], d_rings[r+1][i]))
    bm_d.faces.new(list(reversed(d_rings[0])))
    bm_d.faces.new(d_rings[-1])
    finalize_mesh("Sub_Top_Floating_Disc", bm_d, M_COLLAR, C_COLLAR, smooth=True)

build_upper_collar_and_disc()

# ==============================================================================
# 4. REAR POWER INLET, UMBILICAL STRAIN RELIEF & COOLING SLOTS
# ==============================================================================
def make_curved_rear_patch(name, ang_half_deg, z0, z1, dy_in, dy_out, material, coll, na=16, nz=4):
    """Watertight curved patch conforming seamlessly to the convex rear oval wall."""
    bm = bmesh.new()
    ah = math.radians(ang_half_deg)
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    angs = [math.pi * 0.5 - ah + 2.0 * ah * i / na for i in range(na + 1)]
    iv, ov = [], []
    for z in zs:
        rx, ry = radii_at_z(z)
        ir, or_ = [], []
        for th in angs:
            ct, st = math.cos(th), math.sin(th)
            ir.append(bm.verts.new((M((rx + dy_in) * ct),  M((ry + dy_in) * st),  M(z))))
            or_.append(bm.verts.new((M((rx + dy_out) * ct), M((ry + dy_out) * st), M(z))))
        iv.append(ir); ov.append(or_)
    for j in range(nz):
        for i in range(na):
            bm.faces.new((ov[j][i], ov[j][i+1], ov[j+1][i+1], ov[j+1][i]))
            bm.faces.new((iv[j][i], iv[j+1][i], iv[j+1][i+1], iv[j][i+1]))
    for i in range(na):
        bm.faces.new((iv[0][i], ov[0][i], ov[0][i+1], iv[0][i+1]))
        bm.faces.new((iv[nz][i], iv[nz][i+1], ov[nz][i+1], ov[nz][i]))
    for j in range(nz):
        bm.faces.new((iv[j][0], iv[j+1][0], ov[j+1][0], ov[j][0]))
        bm.faces.new((iv[j][na], ov[j][na], ov[j+1][na], iv[j+1][na]))
    return finalize_mesh(name, bm, material, coll, smooth=True)

def build_rear_details():
    # Curved lower-rear utility bezel conforming seamlessly to the oval rear wall
    make_curved_rear_patch("Sub_Rear_Utility_Bay", 22.0, 30.0, 72.0, -4.0, 1.8, M_BASE, C_REAR, na=18, nz=6)

    z_mid = 51.0
    _, ry_rear = radii_at_z(z_mid)
    slope_r = -front_slope_rad(z_mid)
    bay_m = Matrix.Translation((0.0, M(ry_rear - 0.5), M(z_mid))) @ Matrix.Rotation(slope_r, 4, 'X')

    # AC IEC C14 power socket (left side of rear bay)
    bpy.ops.mesh.primitive_cube_add(size=1)
    iec = bpy.context.active_object
    iec.name = "Sub_Rear_AC_Socket"
    iec.scale = (M(25.0), M(6.0), M(17.0))
    bpy.ops.object.transform_apply(scale=True)
    iec.matrix_world = bay_m @ Matrix.Translation((M(-14.0), M(0.0), 0.0))
    iec.data.materials.append(M_PORT)
    for c in iec.users_collection: c.objects.unlink(iec)
    C_REAR.objects.link(iec)

    # 3 IEC prongs inside socket
    for px, pz in ((-19.5, -2.0), (-8.5, -2.0), (-14.0, 3.2)):
        bpy.ops.mesh.primitive_cube_add(size=1)
        pr = bpy.context.active_object
        pr.name = f"Sub_AC_Prong_{int(px)}"
        pr.scale = (M(2.0), M(5.0), M(3.8))
        bpy.ops.object.transform_apply(scale=True)
        pr.matrix_world = bay_m @ Matrix.Translation((M(px), M(1.2), M(pz)))
        pr.data.materials.append(M_METAL)
        for c in pr.users_collection: c.objects.unlink(pr)
        C_REAR.objects.link(pr)

    # Main TAM umbilical cable strain-relief grommet (right side of rear bay)
    bpy.ops.mesh.primitive_cylinder_add(radius=M(7.8), depth=M(10.0), vertices=28)
    grom = bpy.context.active_object
    grom.name = "Sub_Umbilical_Grommet"
    grom.matrix_world = bay_m @ Matrix.Translation((M(16.0), M(1.5), 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, 'X')
    grom.data.materials.append(M_BASE)
    for c in grom.users_collection: c.objects.unlink(grom)
    C_REAR.objects.link(grom)

    # Curved horizontal rear cooling louver slots conforming seamlessly to the oval wall (z = 178..199 mm)
    for idx, lz in enumerate((178.0, 185.0, 192.0, 199.0)):
        make_curved_rear_patch(f"Sub_Rear_Vent_{idx}", 19.0, lz - 1.3, lz + 1.3, -3.0, 0.8, M_PORT, C_REAR, na=16, nz=2)

build_rear_details()

# ==============================================================================
# 5. FRONT 6-COLOR 3D APPLE LOGO & BOSE WORDMARK (vcfb-2019.jpg, prague-apple-museum.jpg)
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

# Front 6-color 3D Apple logo (x=0, z=158 mm)
z_logo = 158.0
_, ry_logo = radii_at_z(z_logo)
slope_logo = front_slope_rad(z_logo)
logo_mat = (Matrix.Translation((0.0, M(-ry_logo - 0.35), M(z_logo)))
            @ Matrix.Rotation(math.radians(90.0) - slope_logo, 4, 'X'))
make_apple_logo_3d("Logo_Sub_Apple", 12.5, 1.0, logo_mat, C_GFX)

# Front BOSE italicized wordmark right above the arched bass mouth (x=0, z=48 mm)
z_bose = 48.0
_, ry_bose = radii_at_z(z_bose)
slope_bose = front_slope_rad(z_bose)
cu = bpy.data.curves.new("Sub_BOSE_Wordmark", 'FONT')
cu.body = "BOSE"
FONT_PATH = r"C:\Windows\Fonts\arialbi.ttf"
if os.path.exists(FONT_PATH):
    cu.font = bpy.data.fonts.load(FONT_PATH)
cu.size = M(7.2)
cu.align_x = 'CENTER'
cu.align_y = 'CENTER'
cu.extrude = M(0.25)
cu.shear = 0.22
bose_obj = bpy.data.objects.new("Sub_BOSE_Wordmark", cu)
bose_obj.matrix_world = (Matrix.Translation((0.0, M(-ry_bose - 0.25), M(z_bose)))
                         @ Matrix.Rotation(math.radians(90.0) - slope_bose, 4, 'X'))
cu.materials.append(M_BOSE)
C_GFX.objects.link(bose_obj)

# ==============================================================================
# 6. STUDIO FLOOR, LIGHTING, CAMERAS & RENDERS
# ==============================================================================
bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.0, 0.0, 0.0))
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
aim.location = (0.0, 0.0, M(135.0))
sc.collection.objects.link(aim)

def add_area_light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO')
    con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

add_area_light("Key_Light",  (-0.55, -0.85, 0.95), 75, 0.65)
add_area_light("Fill_Light", ( 0.80, -0.50, 0.65), 35, 0.85)
add_area_light("Rim_Light",  ( 0.15,  0.95, 0.85), 55, 0.75)

out_blend = os.path.join(HERE, "tam_subwoofer.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

def render_view(name, loc_mm, tgt_mm, lens=60):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    cam.location = tuple(M(v) for v in loc_mm)
    tgt = bpy.data.objects.new(name + "_tgt", None)
    tgt.location = tuple(M(v) for v in tgt_mm)
    con = cam.constraints.new('TRACK_TO')
    con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    sc.collection.objects.link(cam); sc.collection.objects.link(tgt)
    sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"sub_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered:", name)

render_view("front", (0, -780, 150),    (0, 0, 138), lens=65)
render_view("34",    (460, -640, 340),  (0, 0, 135), lens=55)
render_view("side",  (860, 0, 150),     (0, 0, 138), lens=70)
render_view("back",  (0, 780, 150),     (0, 0, 138), lens=65)
print("ALL SUBWOOFER RENDERS COMPLETE")
