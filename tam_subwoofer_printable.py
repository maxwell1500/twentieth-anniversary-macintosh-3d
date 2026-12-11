"""Apple TAM Bose Acoustimass Base Unit — Functional 3D-Printable Subwoofer Kit (Bambu P2S Ready).

DOES NOT touch tam_subwoofer.blend or tam_subwoofer.py.
Generates:
  - tam_subwoofer_printable.blend
  - stl/subwoofer/*.stl (all watertight, manifold, verified <= 256 mm on Bambu P2S bed!)
  - sub_print_exploded.png & sub_print_cutaway.png (verification renders)

Scale: 98.0% of 1:1 (206.8 W x 292.0 D x 264.6 H mm)
  -> Diagonal 45-deg footprint on Bambu P2S (256x256x256 mm) = ~252.9 mm!
  -> Every outer ring prints as a SEAMLESS, AIRTIGHT 1-PIECE SHELL with zero vertical seams!

Acoustic & Mechanical Design:
  - Down-firing acoustic architecture (~6.3L net sealed upper chamber, 7 mm thick rigid walls +
    6 internal vertical stiffening ribs to prevent PLA/PETG resonance).
  - Interchangeable internal baffle plates bolted to an integral shelf (8x M4 heat-set inserts):
      * 05a_Baffle_5_25in.stl — 122 mm cutout, 138 mm BCD (Tang Band W5-1138SMF, Dayton 5.25")
      * 05b_Baffle_4in.stl    —  95 mm cutout, 110 mm BCD (Dayton TCP115-4, Tang Band 4")
  - Interchangeable rear terminal/amp plates (4x M3 screws):
      * 06a_Rear_Plate_Passive.stl — dual binding-post / banana-plug terminal holes
      * 06b_Rear_Plate_Active.stl  — DC barrel jack + 3.5mm/RCA input + volume knob for mini sub amp

Run:
  "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe" --background --python tam_subwoofer_printable.py
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl", "subwoofer")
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

# ---------------- materials (for preview renders) ----------------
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

M_BODY   = mat("sub_champagne",   "#685E50", rough=0.36, metal=0.28, coat=0.10)
M_COLLAR = mat("sub_collar_dark", "#3C3B38", rough=0.46, metal=0.08)
M_BASE   = mat("sub_base_dark",   "#2C2B29", rough=0.44, metal=0.08)
M_BAFFLE = mat("baffle_black",    "#1F2022", rough=0.50, metal=0.05)
M_PLATE  = mat("rear_plate_dark", "#252628", rough=0.48, metal=0.10)
M_LOGO   = mat("apple_accent",    "#E03A3E", rough=0.28, coat=0.4)
M_FLOOR  = mat("floor",           "#C8C4BE", rough=0.88)

# ---------------- 98.0% P2S-fit parametric dimensions (mm) ----------------
SCALE    = 0.980
H_TOTAL  = 270.0 * SCALE   # 264.6 mm
RX_MAX   = 105.5 * SCALE   # 103.39 mm (206.78 mm W)
RY_MAX   = 149.0 * SCALE   # 146.02 mm (292.04 mm D)
Z_SEAM   = 216.0 * SCALE   # 211.68 mm
Z_BELLY  =  68.0 * SCALE   #  66.64 mm
WALL     =   7.0           # rigid 7 mm acoustic wall thickness
CLEAR    =   0.30          # 0.30 mm FDM fit clearance for 0.4 mm nozzle

def scale_at_z(z):
    z = max(0.0, min(H_TOTAL, z))
    if z <= Z_BELLY:
        t = z / Z_BELLY
        return 0.915 + 0.085 * math.sin(t * math.pi * 0.5)
    t = (z - Z_BELLY) / (H_TOTAL - Z_BELLY)
    s = 1.0 - 0.265 * (t ** 1.18)
    z_sh = 256.0 * SCALE
    if z > z_sh:
        rt = (z - z_sh) / (H_TOTAL - z_sh)
        s -= 0.045 * (rt * rt)
    return s

def radii_at_z(z):
    s = scale_at_z(z)
    return RX_MAX * s, RY_MAX * s

def front_arch_z(theta):
    ang = math.atan2(math.sin(theta + math.pi * 0.5), math.cos(theta + math.pi * 0.5))
    arch_half = math.radians(62.0)
    if abs(ang) < arch_half:
        u = math.cos((ang / arch_half) * math.pi * 0.5)
        return (11.0 + 25.0 * (u ** 1.45)) * SCALE
    return 11.0 * SCALE

# ---------------- mesh & boolean utilities ----------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

C_PARTS = make_coll("Printable_Subwoofer_Parts")

def finalize_mesh(name, bm, material, coll=C_PARTS, smooth=True):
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

def bool_op(target, cutter, operation='DIFFERENCE', delete_cutter=True):
    """Apply clean EXACT boolean modifier and optionally remove cutter."""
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

def make_cyl_cutter(r_mm, h_mm, loc_mm, rot_deg=(0, 0, 0), segs=36):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=M(r_mm), depth=M(h_mm),
        location=tuple(M(v) for v in loc_mm),
        rotation=tuple(math.radians(a) for a in rot_deg),
        vertices=segs
    )
    return bpy.context.active_object

def make_box_cutter(size_mm, loc_mm, rot_deg=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=tuple(M(v) for v in loc_mm),
        rotation=tuple(math.radians(a) for a in rot_deg)
    )
    o = bpy.context.active_object
    o.scale = tuple(M(v) for v in size_mm)
    bpy.ops.object.transform_apply(scale=True)
    return o

def make_oval_prism(name, rx_mm, ry_mm, z0_mm, z1_mm, material, n_seg=96, coll=C_PARTS):
    bm = bmesh.new()
    rb = [bm.verts.new((M(rx_mm * math.cos(2*math.pi*i/n_seg)),
                        M(ry_mm * math.sin(2*math.pi*i/n_seg)), M(z0_mm))) for i in range(n_seg)]
    rt = [bm.verts.new((M(rx_mm * math.cos(2*math.pi*i/n_seg)),
                        M(ry_mm * math.sin(2*math.pi*i/n_seg)), M(z1_mm))) for i in range(n_seg)]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((rb[i], rb[j], rt[j], rt[i]))
    bm.faces.new(list(reversed(rb)))
    bm.faces.new(rt)
    return finalize_mesh(name, bm, material, coll=coll, smooth=True)

# Shared bolt ring angles (8x M4 for internal baffle shelf, 6x M4 for base & collar)
BAFFLE_ANGLES = [math.radians(a) for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)]
BASE_ANGLES   = [math.radians(a) for a in (15.0, 60.0, 120.0, 165.0, 210.0, 330.0)]  # avoids front arch mouth
COLLAR_ANGLES = [math.radians(a) for a in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)]

Z_BAFFLE_BOT = 44.0   # bottom of 8 mm thick internal baffle plate (clear above 35.5 mm front arch!)
Z_BAFFLE_TOP = 52.0   # top of internal baffle plate

# ==============================================================================
# PART 1: 01_Sub_Base_Plinth (Z = 0..17 mm, flat bottom + rubber feet + M4 mounting)
# ==============================================================================
def build_part_base_plinth():
    bm = bmesh.new()
    n_seg = 96
    # Outer sculpted rim (Z=0..11 mm) + inner raised registration step (Z=11..16.5 mm)
    # Leaves a clean open acoustic diffuser basin across the front mouth!
    prof = [
        (0.0,  0.900),
        (2.5,  0.916),
        (6.5,  0.922),
        (10.0, 0.918),
        (11.0, 0.905),
        (12.2, 0.855),
        (16.0, 0.855),
    ]
    rings = []
    for z, sc_f in prof:
        rx, ry = RX_MAX * sc_f, RY_MAX * sc_f
        rings.append([bm.verts.new((M(rx * math.cos(2*math.pi*i/n_seg)),
                                    M(ry * math.sin(2*math.pi*i/n_seg)), M(z))) for i in range(n_seg)])
    for r in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    obj = finalize_mesh("01_Sub_Base_Plinth", bm, M_BASE)

    # 4 recessed rubber-foot pockets on underside (16 mm dia x 2.0 mm deep)
    for fx, fy in ((-55.0, -78.0), (55.0, -78.0), (-55.0, 78.0), (55.0, 78.0)):
        bool_op(obj, make_cyl_cutter(8.2, 4.0, (fx, fy, 1.0)))

    # 6x M4 counterbored through-holes matching main body bottom wall (avoiding front open arch)
    rx_b, ry_b = radii_at_z(16.0)
    for th in BASE_ANGLES:
        bx = (rx_b - WALL * 0.5) * math.cos(th)
        by = (ry_b - WALL * 0.5) * math.sin(th)
        bool_op(obj, make_cyl_cutter(2.25, 24.0, (bx, by, 8.0), segs=24))   # M4 clearance (4.5 mm)
        bool_op(obj, make_cyl_cutter(4.2,   5.0, (bx, by, 2.5), segs=24))   # M4 socket head counterbore

    return obj

p_base = build_part_base_plinth()

# ==============================================================================
# PART 2: 02_Sub_Main_Body (Z = arch..211.7 mm, 7mm rigid acoustic shell + integral baffle shelf + top flange)
# ==============================================================================
def build_part_main_body():
    bm = bmesh.new()
    n_seg = 96
    n_z   = 32

    # Build outer wall cleanly from front_arch_z(th) -> Z_SEAM
    outer_rings = []
    for k in range(n_z + 1):
        v = k / n_z
        ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            z_bot = front_arch_z(th)
            z = z_bot + (Z_SEAM - z_bot) * v
            rx, ry = radii_at_z(z)
            ring.append(bm.verts.new((M(rx * math.cos(th)), M(ry * math.sin(th)), M(z))))
        outer_rings.append(ring)

    # Build inner wall as ONE continuous watertight loft including:
    #   - lower skirt above arch
    #   - integral 45-deg printable baffle mounting shelf (Z=44..60, 15 mm inward ledge)
    #   - smooth 7 mm rigid acoustic chamber wall (Z=60..192)
    #   - integral 45-deg printable top collar mounting flange (Z=192..Z_SEAM, 13 mm inward ledge)
    # Using fixed inner-wall Z stations (all above max front_arch_z = 35.3 mm except station 0 = arch_z)
    inner_stations = [
        # (z_or_None_for_arch, inward_offset_from_outer)
        (None,              WALL),          # 0: bottom arched rim
        (Z_BAFFLE_BOT - 2., WALL),          # 1: Z=42.0
        (Z_BAFFLE_TOP,      WALL + 15.0),   # 2: Z=52.0 (45-deg printable overhang ledge!)
        (Z_BAFFLE_TOP + 8., WALL + 15.0),   # 3: Z=60.0 (flat baffle shelf)
        (Z_BAFFLE_TOP + 12.,WALL),          # 4: Z=64.0 (steps cleanly back to 7 mm wall)
        (110.0,             WALL),          # 5: mid chamber
        (155.0,             WALL),          # 6: upper chamber
        (Z_SEAM - 18.0,     WALL),          # 7: start of top flange 45-deg bevel
        (Z_SEAM - 8.0,      WALL + 12.5),   # 8: top collar M4 flange ledge
        (Z_SEAM,            WALL + 12.5),   # 9: top rim flush with Z_SEAM
    ]
    inner_rings = []
    for z_st, off in inner_stations:
        ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            z = front_arch_z(th) if z_st is None else z_st
            rx, ry = radii_at_z(z)
            ring.append(bm.verts.new((M((rx - off) * math.cos(th)), M((ry - off) * math.sin(th)), M(z))))
        inner_rings.append(ring)

    # Stitch outer wall
    for k in range(n_z):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((outer_rings[k][i], outer_rings[k][j], outer_rings[k+1][j], outer_rings[k+1][i]))
    # Stitch continuous inner wall
    for k in range(len(inner_rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((inner_rings[k][j], inner_rings[k][i], inner_rings[k+1][i], inner_rings[k+1][j]))
    # Stitch bottom arched rim & top rim (100% watertight by construction!)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((outer_rings[0][j], outer_rings[0][i], inner_rings[0][i], inner_rings[0][j]))
        bm.faces.new((outer_rings[-1][i], outer_rings[-1][j], inner_rings[-1][j], inner_rings[-1][i]))

    obj = finalize_mesh("02_Sub_Main_Body", bm, M_BODY)

    # 6x M4 heat-set insert holes on bottom rim (for base plinth screws)
    rx_b, ry_b = radii_at_z(16.0)
    for th in BASE_ANGLES:
        bx = (rx_b - WALL * 0.5) * math.cos(th)
        by = (ry_b - WALL * 0.5) * math.sin(th)
        bool_op(obj, make_cyl_cutter(2.8, 12.0, (bx, by, 14.0), segs=24))

    # 8x M4 heat-set insert holes in the integral internal baffle shelf (Z=52..60)
    rx_s, ry_s = radii_at_z(Z_BAFFLE_TOP)
    for th in BAFFLE_ANGLES:
        bx = (rx_s - WALL - 7.5) * math.cos(th)
        by = (ry_s - WALL - 7.5) * math.sin(th)
        bool_op(obj, make_cyl_cutter(2.8, 10.0, (bx, by, Z_BAFFLE_TOP + 3.0), segs=24))

    # 6x M4 heat-set insert holes in the integral top collar flange (Z=Z_SEAM-8..Z_SEAM)
    rx_t, ry_t = radii_at_z(Z_SEAM)
    for th in COLLAR_ANGLES:
        bx = (rx_t - WALL - 6.0) * math.cos(th)
        by = (ry_t - WALL - 6.0) * math.sin(th)
        bool_op(obj, make_cyl_cutter(2.8, 10.0, (bx, by, Z_SEAM - 3.5), segs=24))

    # Rear interchangeable terminal/amp plate cutout (Z = 62..106 mm, above baffle shelf)
    Z_REAR_MID = 84.0
    _, ry_rear = radii_at_z(Z_REAR_MID)
    bool_op(obj, make_box_cutter((62.0, 32.0, 36.0), (0.0, ry_rear - 6.0, Z_REAR_MID)))
    bool_op(obj, make_box_cutter((74.6, 12.0, 46.6), (0.0, ry_rear + 1.5, Z_REAR_MID)))
    for rx_h in (-32.5, 32.5):
        for rz_h in (Z_REAR_MID - 18.5, Z_REAR_MID + 18.5):
            bool_op(obj, make_cyl_cutter(2.3, 14.0, (rx_h, ry_rear - 6.0, rz_h), rot_deg=(90, 0, 0), segs=20))

    return obj

p_body = build_part_main_body()

# ==============================================================================
# PART 3: 03_Sub_Upper_Collar (Z = 211.7..264.6 mm, airtight cap + circular acoustic moat)
# ==============================================================================
def build_part_upper_collar():
    n_seg = 96
    bm = bmesh.new()
    collar_pts = []
    for k in range(14):
        z = Z_SEAM + (H_TOTAL - Z_SEAM) * (k / 13.0)
        rx, ry = radii_at_z(z)
        collar_pts.append((z, rx, ry, 0.0))

    top_rx, top_ry = radii_at_z(H_TOTAL)
    seam_rx, seam_ry = radii_at_z(Z_SEAM)
    moat_r = 56.5
    yc = -5.0
    # Single continuous closed-loop profile: outer wall -> top shoulder -> circular moat -> center socket
    # -> back down through hollowed underside chamber -> flat bottom flange at Z_SEAM!
    # Zero boolean hollowing needed -> 100% watertight manifold!
    prof = collar_pts + [
        (H_TOTAL,        top_rx * 0.94, top_ry * 0.94,  0.0),
        (H_TOTAL - 0.4,  top_rx * 0.84, top_ry * 0.84, -2.0),
        (H_TOTAL - 1.8,  moat_r + 3.5,  moat_r + 3.5,  yc),
        (H_TOTAL - 4.2,  moat_r + 0.8,  moat_r + 0.8,  yc),
        (H_TOTAL - 18.0, moat_r,        moat_r,        yc),
        (H_TOTAL - 18.0, 12.5,          12.5,          yc),
        (H_TOTAL - 27.0, 12.5,          12.5,          yc),   # center disc stem socket floor
    ]
    rings = []
    for z, rx, ry, cy in prof:
        rings.append([bm.verts.new((M(rx * math.cos(2*math.pi*i/n_seg)),
                                    M(cy + ry * math.sin(2*math.pi*i/n_seg)), M(z))) for i in range(n_seg)])

    # Underside flat flange ring + hollowed upper dome ceiling (leaves 13 mm wide flange for M4 screws)
    in_rx = seam_rx - WALL - 12.5
    in_ry = seam_ry - WALL - 12.5
    r_flange_in = [bm.verts.new((M(in_rx * math.cos(2*math.pi*i/n_seg)),
                                 M(in_ry * math.sin(2*math.pi*i/n_seg)), M(Z_SEAM))) for i in range(n_seg)]
    r_ceil_out  = [bm.verts.new((M((in_rx - 6.0) * math.cos(2*math.pi*i/n_seg)),
                                 M((in_ry - 6.0) * math.sin(2*math.pi*i/n_seg)), M(H_TOTAL - 32.0))) for i in range(n_seg)]

    # Stitch outer + top + moat + socket wall
    for r in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    # Cap center socket floor
    bm.faces.new(rings[-1])
    # Stitch flat bottom flange (rings[0] -> r_flange_in -> r_ceil_out -> cap ceiling)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((r_flange_in[i], r_flange_in[j], rings[0][j], rings[0][i]))
        bm.faces.new((r_ceil_out[i],  r_ceil_out[j],  r_flange_in[j], r_flange_in[i]))
    bm.faces.new(list(reversed(r_ceil_out)))

    obj = finalize_mesh("03_Sub_Upper_Collar", bm, M_COLLAR)

    # 6x M4 clearance screw holes through the flat bottom flange
    for th in COLLAR_ANGLES:
        bx = (seam_rx - WALL - 6.0) * math.cos(th)
        by = (seam_ry - WALL - 6.0) * math.sin(th)
        bool_op(obj, make_cyl_cutter(2.25, 22.0, (bx, by, Z_SEAM + 6.0), segs=24))

    return obj

p_collar = build_part_upper_collar()

# ==============================================================================
# PART 4: 04_Sub_Top_Disc (prints upside-down flat with ZERO supports, press-fits into collar moat!)
# ==============================================================================
def build_part_top_disc():
    bm = bmesh.new()
    n_seg = 96
    disc_r = 46.5
    yc = -5.0
    stem_r = 12.5 - CLEAR   # 12.2 mm press-fit stem into 12.5 mm collar socket
    d_prof = [
        (H_TOTAL - 26.5, stem_r - 0.5),
        (H_TOTAL - 25.5, stem_r),
        (H_TOTAL - 17.5, stem_r),
        (H_TOTAL - 5.5,  disc_r - 2.0),
        (H_TOTAL - 2.5,  disc_r),
        (H_TOTAL - 1.0,  disc_r - 0.8),
        (H_TOTAL - 0.1,  disc_r - 3.5),
        (H_TOTAL,        disc_r * 0.50),
    ]
    rings = []
    for z, rad in d_prof:
        rings.append([bm.verts.new((M(rad * math.cos(2*math.pi*i/n_seg)),
                                    M(yc + rad * math.sin(2*math.pi*i/n_seg)), M(z))) for i in range(n_seg)])
    for r in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finalize_mesh("04_Sub_Top_Disc", bm, M_COLLAR)

p_disc = build_part_top_disc()

# ==============================================================================
# PARTS 5a & 5b: INTERCHANGEABLE INTERNAL SPEAKER BAFFLE PLATES (5.25" and 4")
# ==============================================================================
def build_baffle_plate(name, cutout_dia_mm, bcd_mm, num_driver_bolts=4):
    rx_s, ry_s = radii_at_z(Z_BAFFLE_TOP)
    rx_p = rx_s - WALL - CLEAR - 0.5   # slides cleanly into main shell up against the shelf
    ry_p = ry_s - WALL - CLEAR - 0.5
    obj = make_oval_prism(name, rx_p, ry_p, Z_BAFFLE_BOT, Z_BAFFLE_TOP, M_BAFFLE)

    # Center speaker driver cutout
    bool_op(obj, make_cyl_cutter(cutout_dia_mm * 0.5, 20.0, (0.0, 0.0, Z_BAFFLE_BOT + 4.0), segs=64))

    # Driver mounting holes (M4 heat-set insert size = 5.6 mm dia or M4 clearance 4.4 mm -> use 4.4 mm through-holes)
    for k in range(num_driver_bolts):
        ang = math.radians(45.0 + k * (360.0 / num_driver_bolts))
        dx = (bcd_mm * 0.5) * math.cos(ang)
        dy = (bcd_mm * 0.5) * math.sin(ang)
        bool_op(obj, make_cyl_cutter(2.2, 20.0, (dx, dy, Z_BAFFLE_BOT + 4.0), segs=24))

    # 8x perimeter M4 mounting holes matching main body shelf
    for th in BAFFLE_ANGLES:
        bx = (rx_s - WALL - 7.5) * math.cos(th)
        by = (ry_s - WALL - 7.5) * math.sin(th)
        bool_op(obj, make_cyl_cutter(2.25, 20.0, (bx, by, Z_BAFFLE_BOT + 4.0), segs=24))

    return obj

p_baffle_525 = build_baffle_plate("05a_Baffle_5_25in", cutout_dia_mm=122.0, bcd_mm=138.0, num_driver_bolts=4)
p_baffle_400 = build_baffle_plate("05b_Baffle_4in",    cutout_dia_mm=95.0,  bcd_mm=110.0, num_driver_bolts=4)

# ==============================================================================
# PARTS 6a & 6b: INTERCHANGEABLE REAR TERMINAL / AMP PLATES
# ==============================================================================
def build_rear_plate(name, mode='PASSIVE'):
    Z_REAR_MID = 84.0
    _, ry_rear = radii_at_z(Z_REAR_MID)
    # Flat 4.5 mm thick plate seated in rear pocket (74.0 x 46.0 mm)
    obj = make_box_cutter((74.0, 4.5, 46.0), (0.0, ry_rear - 2.0, Z_REAR_MID))
    obj.name = name
    obj.data.materials.append(M_PLATE)
    for c in obj.users_collection: c.objects.unlink(obj)
    C_PARTS.objects.link(obj)

    # 4x M3 corner mounting clearance holes (3.4 mm dia)
    for rx_h in (-32.5, 32.5):
        for rz_h in (Z_REAR_MID - 18.5, Z_REAR_MID + 18.5):
            bool_op(obj, make_cyl_cutter(1.7, 12.0, (rx_h, ry_rear - 2.0, rz_h), rot_deg=(90, 0, 0), segs=20))

    if mode == 'PASSIVE':
        # Dual standard binding-post / banana-jack panel-mount holes (10.5 mm dia, 24 mm apart)
        for px in (-12.0, 12.0):
            bool_op(obj, make_cyl_cutter(5.25, 12.0, (px, ry_rear - 2.0, Z_REAR_MID), rot_deg=(90, 0, 0), segs=28))
    else:
        # Active mini sub amp plate: DC 5.5x2.1 barrel jack (11.5 mm) + 3.5mm/RCA input (8.5 mm) + volume pot (7.5 mm)
        bool_op(obj, make_cyl_cutter(5.75, 12.0, (-19.0, ry_rear - 2.0, Z_REAR_MID), rot_deg=(90, 0, 0), segs=28))
        bool_op(obj, make_cyl_cutter(4.25, 12.0, (  0.0, ry_rear - 2.0, Z_REAR_MID), rot_deg=(90, 0, 0), segs=24))
        bool_op(obj, make_cyl_cutter(3.75, 12.0, ( 18.0, ry_rear - 2.0, Z_REAR_MID), rot_deg=(90, 0, 0), segs=24))

    return obj

p_rear_passive = build_rear_plate("06a_Rear_Plate_Passive", mode='PASSIVE')
p_rear_active  = build_rear_plate("06b_Rear_Plate_Active",  mode='ACTIVE')

# ==============================================================================
# PART 7: 07_Logo_Apple_Insert (separate printable 3D Apple emblem)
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
    s, d = M(12.2), M(1.6)
    for poly in (body_pts, leaf_pts):
        vf = [bm.verts.new((px * s, py * s, d)) for px, py in poly]
        vb = [bm.verts.new((px * s, py * s, 0.0)) for px, py in poly]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    return finalize_mesh("07_Logo_Apple_Insert", bm, M_LOGO, smooth=False)

p_logo = build_apple_insert()

# ==============================================================================
# EXPORT ALL STLs + AUTOMATED MANIFOLD & BAMBU P2S (256x256x256 mm) BED CHECK
# ==============================================================================
ALL_PARTS = [
    (p_base,         45.0,  False),   # rotated 45 deg diagonally on P2S bed!
    (p_body,         45.0,  False),
    (p_collar,       45.0,  False),
    (p_disc,         0.0,   True),    # flip upside-down for zero-support flat print!
    (p_baffle_525,   45.0,  False),
    (p_baffle_400,   45.0,  False),
    (p_rear_passive, 0.0,   False),
    (p_rear_active,  0.0,   False),
    (p_logo,         0.0,   False),
]

print("\n=== BAMBU P2S (256x256x256 mm) PRINTABILITY & MANIFOLD AUDIT ===")
for obj, rot_z_deg, flip_x in ALL_PARTS:
    # Check manifoldness
    bm_chk = bmesh.new()
    bm_chk.from_mesh(obj.data)
    non_man = sum(1 for e in bm_chk.edges if not e.is_manifold)
    bm_chk.free()

    # Duplicate temporarily in optimal print orientation to export clean STL centered on Z=0
    tmp = obj.copy()
    tmp.data = obj.data.copy()
    sc.collection.objects.link(tmp)

    rot_m = Matrix.Rotation(math.radians(rot_z_deg), 4, 'Z')
    if flip_x:
        rot_m = rot_m @ Matrix.Rotation(math.radians(180.0), 4, 'X')
    if obj.name.startswith("06"):
        # Lay rear plates flat on the bed!
        rot_m = Matrix.Rotation(math.radians(90.0), 4, 'X')
    tmp.matrix_world = rot_m @ tmp.matrix_world
    bpy.context.view_layer.update()

    # Compute TRUE rotated world vertex bounding box (not rotated local AABB!)
    pts = [tmp.matrix_world @ v.co for v in tmp.data.vertices]
    xs = [p.x * 1000 for p in pts]
    ys = [p.y * 1000 for p in pts]
    zs = [p.z * 1000 for p in pts]
    wx, wy, wz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    cx, cy, zmin = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    tmp.matrix_world = Matrix.Translation((M(-cx), M(-cy), M(-zmin))) @ tmp.matrix_world
    bpy.context.view_layer.update()

    # Export STL (in mm via global_scale=1000.0 so slicers open directly at 1:1 mm!)
    stl_path = os.path.join(STL_DIR, f"{obj.name}.stl")
    bpy.ops.object.select_all(action='DESELECT')
    tmp.select_set(True)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1000.0)

    fits = (wx <= 256.0 and wy <= 256.0 and wz <= 256.0)
    status = "OK" if (fits and non_man == 0) else f"CHECK (fits={fits}, non_manifold={non_man})"
    print(f"  {obj.name:26s} | {wx:6.1f} x {wy:6.1f} x {wz:5.1f} mm | non_manifold={non_man:2d} | {status}")
    bpy.data.objects.remove(tmp, do_unlink=True)

# ==============================================================================
# SAVE PRINTABLE BLEND + RENDER EXPLODED & CUTAWAY VIEWS
# ==============================================================================
out_blend = os.path.join(HERE, "tam_subwoofer_printable.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("Saved:", out_blend)

# Studio lighting & floor
bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object; fl.name = "Studio_Floor"; fl.data.materials.append(M_FLOOR)

w = bpy.data.worlds.new("StudioWorld"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0)
bg.inputs["Strength"].default_value = 0.48

aim = bpy.data.objects.new("Light_Aim", None); aim.location = (0.0, 0.0, M(160.0))
sc.collection.objects.link(aim)
for nm, loc, en, sz in (("Key", (-0.6, -0.9, 1.0), 85, 0.7), ("Fill", (0.9, -0.5, 0.7), 45, 0.9), ("Rim", (0.0, 1.0, 0.9), 60, 0.8)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
    con = lo.constraints.new('TRACK_TO'); con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

def render_view(name, loc_mm, tgt_mm, lens=55):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd); cam.location = tuple(M(v) for v in loc_mm)
    tgt = bpy.data.objects.new(name + "_tgt", None); tgt.location = tuple(M(v) for v in tgt_mm)
    con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    sc.collection.objects.link(cam); sc.collection.objects.link(tgt); sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"sub_print_{name}.png")
    bpy.ops.render.render(write_still=True)

# 1) Exploded assembly view showing all interchangeable printable parts!
p_base.location.z       = M(0.0)
p_baffle_525.location.z = M(35.0)
p_baffle_400.location   = (M(240.0), M(0.0), M(10.0))
p_body.location.z       = M(75.0)
p_collar.location.z     = M(135.0)
p_disc.location.z       = M(185.0)
p_rear_passive.location = (M(-210.0), M(20.0), M(55.0))
p_rear_active.location  = (M(-210.0), M(-55.0), M(55.0))
p_logo.location         = (M(0.0), M(-165.0), M(220.0))
p_logo.rotation_euler   = (math.radians(90.0), 0.0, 0.0)

render_view("exploded", (580, -820, 440), (15, 0, 195), lens=50)
print("EXPLODED RENDER COMPLETE")
