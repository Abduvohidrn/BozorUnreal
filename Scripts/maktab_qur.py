# Maktab binosi (3 qavat, U shakl) — Blender'da fon rejimida qurish.
# Reja: Docs/Maktab reja rasmi (1-qavat), masshtab chizig'i bo'yicha 1 m = 12 px.
# Ish tartibi PTS CAD kursidagidek: reja -> ustunlar -> plita -> devorlar -> zinapoya ->
# qavatlarni bog'langan nusxa (Alt+D) bilan ko'tarish -> tom/parapet -> fasad detallari.
# Birlik: metr. Reja koordinatasi (x o'ngga, y pastga) -> Blender (X = x, Y = -y).
# Old fasad (asosiy kirish) Blender'da +Y tomonga qaragan.
#
# Ishga tushirish:
#   blender -b --python Scripts/maktab_qur.py -- <chiqish.blend> [render_papka]
import bpy, bmesh, math, sys, os

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT_BLEND = argv[0] if argv else ''
RENDER_DIR = argv[1] if len(argv) > 1 else ''

# ------------------------------------------------------------------ o'lchamlar
FH = 3.6          # qavat balandligi
SLAB = 0.25       # plita qalinligi
PL = 0.6          # cokol (yerdan 1-qavat poli)
EXT_T = 0.4       # tashqi devor
INT_T = 0.2       # ichki devor
WALL_H = FH - SLAB
NFLOOR = 3
RISER = FH / 22   # 22 pog'ona (2 marsh x 11)
TREAD = 0.30

W, D = 82.5, 34.2                 # bino tashqi o'lchami
XL, XR, YC = 16.7, 65.4, 19.3     # hovli (ichki tomonlar)
OUTLINE = [(0, 0), (W, 0), (W, D), (XR, D), (XR, YC), (XL, YC), (XL, D), (0, D)]

def zf(k):  # k-qavat poli balandligi
    return PL + k * FH

# ------------------------------------------------------------------ sahna
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 1.0
sc.unit_settings.length_unit = 'METERS'

root = bpy.data.collections.new('Maktab'); sc.collection.children.link(root)
COL = {}
def coll(name):
    if name not in COL:
        c = bpy.data.collections.new(name); root.children.link(c); COL[name] = c
    return COL[name]

# ------------------------------------------------------------------ materiallar
def mat(name, col, rough=0.8, metal=0.0, trans=0.0):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    m.diffuse_color = (*col, 1)
    return m

M = {
    'devor': mat('M_Maktab_Devor', (0.82, 0.74, 0.60)),
    'ichki': mat('M_Maktab_IchkiDevor', (0.88, 0.87, 0.84)),
    'cokol': mat('M_Maktab_Cokol', (0.33, 0.31, 0.29), 0.9),
    'plita': mat('M_Maktab_Plita', (0.62, 0.61, 0.58), 0.85),
    'ustun': mat('M_Maktab_Ustun', (0.93, 0.92, 0.88), 0.7),
    'rom':   mat('M_Maktab_Rom', (0.94, 0.94, 0.94), 0.4),
    'oyna':  mat('M_Maktab_Oyna', (0.35, 0.48, 0.55), 0.05, 0.0, 0.0),
    'tom':   mat('M_Maktab_Tom', (0.22, 0.22, 0.23), 0.9),
    'zina':  mat('M_Maktab_Zina', (0.56, 0.55, 0.52), 0.8),
    'yer':   mat('M_Maktab_Yer', (0.36, 0.42, 0.28), 1.0),
    'hovli': mat('M_Maktab_Hovli', (0.55, 0.53, 0.50), 0.95),
}

# ------------------------------------------------------------------ bmesh yordamchilari
def box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    """Blender koordinatasida quti."""
    if x1 < x0: x0, x1 = x1, x0
    if y1 < y0: y0, y1 = y1, y0
    if z1 < z0: z0, z1 = z1, z0
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4: return
    v = [bm.verts.new(c) for c in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in f]).material_index = mi

def pbox(bm, x0, x1, y0, y1, z0, z1, mi=0):
    """Reja koordinatasida quti (y pastga)."""
    box(bm, x0, x1, -y1, -y0, z0, z1, mi)

def abox(bm, horiz, u0, u1, v0, v1, z0, z1, mi=0):
    """Devor o'qi bo'yicha: u — devor bo'ylab, v — devor qalinligi bo'yicha (reja)."""
    if horiz: pbox(bm, u0, u1, v0, v1, z0, z1, mi)
    else:     pbox(bm, v0, v1, u0, u1, z0, z1, mi)

def prism(bm, poly, z0, z1, mi=0):
    n = len(poly)
    bot = [bm.verts.new((x, -y, z0)) for x, y in poly]
    top = [bm.verts.new((x, -y, z1)) for x, y in poly]
    bm.faces.new(top).material_index = mi
    bm.faces.new(list(reversed(bot))).material_index = mi
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]]).material_index = mi

def offset_outline(e):
    """OUTLINE ni tashqariga e metr surish (hovli tomonga ham)."""
    return [(-e, -e), (W + e, -e), (W + e, D + e), (XR - e, D + e), (XR - e, YC + e),
            (XL + e, YC + e), (XL + e, D + e), (-e, D + e)]

def uv_box(bm):
    lay = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[lay].uv = (c.x, c.y) if ax == 2 else ((c.y, c.z) if ax == 0 else (c.x, c.z))

def finish(name, bm, mats, collection):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_box(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for k in mats: me.materials.append(M[k])
    ob = bpy.data.objects.new(name, me); collection.objects.link(ob)
    return ob

def linked(ob, name, dz, collection):
    """Alt+D: mesh ma'lumoti umumiy bo'lgan nusxa."""
    n = ob.copy(); n.name = name; n.location.z += dz
    collection.objects.link(n); return n

# ------------------------------------------------------------------ devor + teshiklar
def wall(bm, a, b, t, z0, h, openings=(), mi=0, ext=0.0):
    """a, b — reja nuqtalari (o'qqa parallel). openings: (markaz, en, past, yuqori) devor bo'ylab
    absolyut koordinatada. ext — uchlarini cho'zish (+) yoki qisqartirish (-)."""
    (ax_, ay), (bx, by) = a, b
    horiz = abs(ay - by) < 1e-6
    line = ay if horiz else ax_
    s0 = min(ax_, bx) if horiz else min(ay, by)
    s1 = max(ax_, bx) if horiz else max(ay, by)
    s0 -= ext; s1 += ext
    ops = sorted([(c - w / 2, c + w / 2, zb, zt) for c, w, zb, zt in openings])
    cur = s0
    for o0, o1, zb, zt in ops:
        o0 = max(o0, s0); o1 = min(o1, s1)
        abox(bm, horiz, cur, o0, line - t / 2, line + t / 2, z0, z0 + h, mi)
        abox(bm, horiz, o0, o1, line - t / 2, line + t / 2, z0, z0 + zb, mi)
        if zt < h:
            abox(bm, horiz, o0, o1, line - t / 2, line + t / 2, z0 + zt, z0 + h, mi)
        cur = o1
    abox(bm, horiz, cur, s1, line - t / 2, line + t / 2, z0, z0 + h, mi)
    return horiz, line

def frame(bm, horiz, line, c, w, zb, zt, kind):
    """Rom + shisha (mat 0 = rom, 1 = shisha)."""
    f, d = 0.06, 0.10
    v0, v1 = line - d / 2, line + d / 2
    u0, u1 = c - w / 2, c + w / 2
    abox(bm, horiz, u0, u0 + f, v0, v1, zb, zt)
    abox(bm, horiz, u1 - f, u1, v0, v1, zb, zt)
    abox(bm, horiz, u0, u1, v0, v1, zt - f, zt)
    abox(bm, horiz, u0, u1, v0, v1, zb, zb + f)
    if kind == 'door':
        # eshik: faqat ramka va tepadagi fortochka shishasi; tavaqalarni maktab_eshik.py qo'yadi
        abox(bm, horiz, u0, u1, v0, v1, zt - 0.6, zt - 0.6 + f)
        abox(bm, horiz, u0 + f, u1 - f, line - 0.006, line + 0.006, zt - 0.6 + f, zt - f, 1)
        return
    if w >= 1.3:
        abox(bm, horiz, c - f / 2, c + f / 2, v0, v1, zb, zt)
    if kind in ('room', 'corr', 'stair'):
        zt_ = zb + (zt - zb) * 0.68
        abox(bm, horiz, u0, u1, v0, v1, zt_ - f / 2, zt_ + f / 2)
    abox(bm, horiz, u0 + f, u1 - f, line - 0.006, line + 0.006, zb + f, zt - f, 1)

# ------------------------------------------------------------------ tashqi devorlar rejasi
# har bir segment: (a, b, [(boshlanish, oxir, tur), ...]) — tur xona/zinapoya va h.k.
EXT = [
    ((0, 0), (W, 0), [(0, 5, 'stair'), (5, 12.9, 'room'), (12.9, 21.25, 'room'), (21.25, 29.2, 'room'),
                      (29.2, 36.7, 'wc'), (36.7, 45.4, 'vest'), (45.4, 51.7, 'wc'), (51.7, 57.1, 'room'),
                      (57.1, 65.4, 'room'), (65.4, 77.1, 'room'), (77.1, W, 'stair')]),
    ((W, 0), (W, D), [(0, 8.67, 'none'), (8.67, 11.67, 'corr'), (11.67, 17.25, 'osh'), (17.25, 22, 'room'),
                      (22, 26, 'room'), (26, 30.2, 'room'), (30.2, D, 'room')]),
    ((W, D), (XR, D), [(XR, 68.75, 'corr'), (68.75, 72.1, 'none'), (72.1, 78.75, 'stair'), (78.75, W, 'none')]),
    ((XR, D), (XR, YC), [(YC, D, 'long')]),
    ((XR, YC), (XL, YC), [(XL, 33.75, 'room'), (33.75, 35.8, 'pass'), (35.8, 42.9, 'stair'),
                          (42.9, 47.9, 'none'), (47.9, XR, 'room')]),
    ((XL, YC), (XL, D), [(YC, D, 'long')]),
    ((XL, D), (0, D), [(0, 3.75, 'none'), (3.75, 10.4, 'stair'), (10.4, 13.75, 'none'), (13.75, XL, 'corr')]),
    ((0, D), (0, 0), [(0, 8.67, 'none'), (8.67, 11.67, 'corr'), (11.67, 20.93, 'room'), (20.93, 30.2, 'room'),
                      (30.2, D, 'room')]),   # chap qanot: har qavatda 2 ta keng sinf
]

def ext_openings(spans, floor):
    """Teshiklar ro'yxati: (markaz, en, past, yuqori, rom_turi)."""
    out = []
    for s0, s1, kind in spans:
        L = s1 - s0; c = (s0 + s1) / 2
        if kind == 'room' or (kind == 'vest' and floor > 0) or (kind == 'osh' and floor > 0):
            n = max(1, round(L / 3.3))
            for i in range(n):
                out.append((s0 + (i + 0.5) * L / n, 1.8, 0.9, 2.6, 'room'))
        elif kind == 'wc':
            n = max(1, round(L / 2.6))
            for i in range(n):
                out.append((s0 + (i + 0.5) * L / n, 1.0, 1.7, 2.6, 'wc'))
        elif kind == 'corr' or (kind == 'pass' and floor > 0):
            out.append((c, min(1.5, L - 0.6), 0.9, 2.6, 'corr'))
        elif kind == 'long':
            n = max(1, round(L / 3.8))
            for i in range(n):
                out.append((s0 + (i + 0.5) * L / n, 1.8, 0.9, 2.6, 'room'))
        elif kind == 'stair':
            out.append((c, 1.6, 1.9, 3.2, 'stair'))
        elif kind == 'vest' and floor == 0:
            out.append((c, 3.2, 0.0, 2.8, 'door'))
        elif kind == 'pass' and floor == 0:
            out.append((c, 1.4, 0.0, 2.8, 'door'))
        elif kind == 'osh' and floor == 0:
            out.append((s0 + 1.0, 1.0, 0.0, 2.8, 'door'))
            out.append((s0 + 3.6, 1.8, 0.9, 2.6, 'room'))
    return out

def build_exterior(floor, name, collection):
    bm_w = bmesh.new(); bm_f = bmesh.new()
    z0 = 0.0  # obyekt mahalliy balandligi; obyekt keyin qavatga ko'tariladi
    for a, b, spans in EXT:
        ops = ext_openings(spans, floor)
        horiz = abs(a[1] - b[1]) < 1e-6
        wall(bm_w, a, b, EXT_T, z0, WALL_H, [(c, w, zb, zt) for c, w, zb, zt, _ in ops],
             ext=(EXT_T / 2 if horiz else -EXT_T / 2))
        line = a[1] if horiz else a[0]
        for c, w, zb, zt, kind in ops:
            frame(bm_f, horiz, line, c, w, z0 + zb, z0 + zt, kind)
    ow = finish(name + '_TashqiDevor', bm_w, ['devor'], collection)
    of = finish(name + '_Romlar', bm_f, ['rom', 'oyna'], collection)
    return ow, of

# ------------------------------------------------------------------ ichki devorlar
DOOR = (1.0, 0.0, 2.1)
def door(c, w=1.0):
    return (c, w, 0.0, 2.1)
def gap(s0, s1):
    return ((s0 + s1) / 2, s1 - s0, 0.0, WALL_H + 1)

INT = [
    # old blok koridor devori (xonalar | koridor)
    ((0, 8.67), (W, 8.67), [gap(0.3, 4.7), door(11.9), door(20.25), door(28.2), door(35.7),
                            gap(36.8, 45.3), door(50.7), door(56.1), door(64.4), door(76.1, 1.4),
                            gap(77.4, 82.2)]),
    # koridorning janubiy devori
    ((0, 11.67), (13.75, 11.67), []),
    ((XL, 11.67), (XR, 11.67), [door(31.5, 1.2), gap(33.8, 35.75), gap(35.85, 42.85), door(44.6),
                               gap(46.3, 47.85), door(50.0, 1.4), door(63.0, 1.4)]),
    ((68.75, 11.67), (W, 11.67), [door(70.5)]),
    # chap qanot: sinflar koridori va bo'lmalar
    ((13.75, 11.67), (13.75, D), [door(12.9), door(19.9), door(22.2), door(29.2), gap(30.8, 33.6)]),
    # o'ng qanot
    ((68.75, 11.67), (68.75, D), [door(16.2), door(21.0), door(25.0), door(29.2), gap(30.8, 33.6)]),
    # o'rta blok
    ((33.75, 11.67), (33.75, YC), []), ((35.8, 11.67), (35.8, YC), []),
    ((42.9, 11.67), (42.9, YC), []), ((46.25, 11.67), (46.25, YC), []),
    ((47.9, 11.67), (47.9, YC), []), ((42.9, 16.0), (46.25, 16.0), []),
]
for x in [5.0, 12.9, 21.25, 29.2, 36.7, 45.4, 51.7, 57.1, 65.4, 77.1]:
    INT.append(((x, 0), (x, 8.67), []))
for y in [20.93, 30.2]:          # chap qanot: 2 ta sinf (9.3 x 13.5 m)
    INT.append(((0, y), (13.75, y), []))
for y in [17.25, 22.0, 26.0, 30.2]:
    INT.append(((68.75, y), (W, y), []))

def build_interior(name, collection):
    bm = bmesh.new()
    for a, b, ops in INT:
        wall(bm, a, b, INT_T, 0.0, WALL_H, ops)
    return finish(name + '_IchkiDevor', bm, ['ichki'], collection)

# ------------------------------------------------------------------ zinapoya (zigzag profil -> extrude)
def flight(bm, sx, sy, dx, dy, w, z0, n=11):
    r, t = RISER, TREAD
    prof = [(0, 0), (0, r)]
    for i in range(n):
        prof.append(((i + 1) * t, (i + 1) * r))
        if i < n - 1:
            prof.append(((i + 1) * t, (i + 2) * r))
    th = 0.18
    prof += [(n * t, n * r - th), (th * t / r, 0)]
    px, py = -dy, dx
    def P(s, z, side):
        x = sx + dx * s + px * side * w / 2
        y = sy + dy * s + py * side * w / 2
        return (x, -y, z0 + z)
    A = [bm.verts.new(P(s, z, -1)) for s, z in prof]
    B = [bm.verts.new(P(s, z, 1)) for s, z in prof]
    bm.faces.new(A); bm.faces.new(list(reversed(B)))
    m = len(prof)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new([A[i], A[j], B[j], B[i]])

def stair_set(bm, z0):
    h = 11 * RISER
    # asosiy zinapoya (vestibyul orqasida)
    flight(bm, 37.65, 12.9, 0, 1, 3.3, z0)
    pbox(bm, 36.0, 42.7, 16.2, 19.1, z0 + h - 0.2, z0 + h)
    flight(bm, 41.1, 16.2, 0, -1, 3.2, z0 + h)
    # old burchak zinapoyalari
    flight(bm, 1.375, 7.5, 0, -1, 2.25, z0)
    pbox(bm, 0.25, 4.85, 0.25, 4.2, z0 + h - 0.2, z0 + h)
    flight(bm, 3.725, 4.2, 0, 1, 2.25, z0 + h)
    flight(bm, 78.45, 7.5, 0, -1, 2.3, z0)
    pbox(bm, 77.25, 82.25, 0.25, 4.2, z0 + h - 0.2, z0 + h)
    flight(bm, 81.0, 4.2, 0, 1, 2.3, z0 + h)
    # qanotlar oxiridagi zinapoyalar
    flight(bm, 10.4, 31.225, -1, 0, 1.75, z0)
    pbox(bm, 3.85, 7.1, 30.35, 33.95, z0 + h - 0.2, z0 + h)
    flight(bm, 7.1, 33.075, 1, 0, 1.75, z0 + h)
    flight(bm, 72.1, 31.225, 1, 0, 1.75, z0)
    pbox(bm, 75.4, 78.65, 30.35, 33.95, z0 + h - 0.2, z0 + h)
    flight(bm, 75.4, 33.075, -1, 0, 1.75, z0 + h)

HOLES = [(35.9, 42.8, 12.9, 19.2), (0.2, 4.9, 0.2, 7.5), (77.2, 82.3, 0.2, 7.5),
         (3.8, 10.4, 30.3, 34.0), (72.1, 78.7, 30.3, 34.0)]

# ------------------------------------------------------------------ boolean (plitadagi zinapoya teshiklari)
def apply_bool(ob, cutters):
    cc = bpy.data.collections.new('_kesuvchi'); sc.collection.children.link(cc)
    for c in cutters: cc.objects.link(c)
    md = ob.modifiers.new('Teshik', 'BOOLEAN')
    md.operation = 'DIFFERENCE'; md.operand_type = 'COLLECTION'; md.collection = cc
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=md.name)
    for c in cutters: bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.collections.remove(cc)

def cutter(x0, x1, y0, y1):
    bm = bmesh.new(); pbox(bm, x0, x1, y0, y1, -1, 1)
    me = bpy.data.meshes.new('kes'); bm.to_mesh(me); bm.free()
    return bpy.data.objects.new('kes', me)

# ================================================================== QURISH
C_R = coll('Reja'); C_U = coll('Ustunlar'); C_P = coll('Plitalar'); C_Z = coll('Zinapoyalar')
C_T = coll('Tom'); C_F = coll('Fasad'); C_Y = coll('Atrof')
QC = [coll(f'Qavat_{k + 1}') for k in range(NFLOOR)]

# 1) Reja konturi (faqat ma'lumot uchun, renderda ko'rinmaydi)
bm = bmesh.new()
vs = [bm.verts.new((x, -y, 0.01)) for x, y in OUTLINE]
for i in range(len(vs)):
    bm.edges.new((vs[i], vs[(i + 1) % len(vs)]))
me = bpy.data.meshes.new('Reja_Kontur'); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('Reja_Kontur', me); C_R.objects.link(ob); ob.hide_render = True

# 2) Ustunlar (pilyastrlar) — bitta mesh, Alt+D nusxalar
top_z = zf(NFLOOR) + 0.9
bm = bmesh.new(); box(bm, -0.25, 0.25, -0.175, 0.175, 0, top_z)
col_master = finish('Ustun', bm, ['ustun'], C_U); col_master.location = (0, 0.175, 0)
pts = [(x, 0) for x in [0, 5.0, 12.9, 21.25, 29.2, 36.7, 45.4, 51.7, 57.1, 65.4, 77.1, W]]
for i, (x, y) in enumerate(pts[1:]):
    o = col_master.copy(); o.name = f'Ustun.{i + 1:03d}'; o.location = (x, 0.175, 0); C_U.objects.link(o)
col_master.location = (pts[0][0], 0.175, 0)
# burchaklar (orqa va yon)
for i, (x, y) in enumerate([(W, D), (0, D), (XL, D), (XR, D)]):
    o = col_master.copy(); o.name = f'Ustun_burchak.{i + 1:03d}'
    o.location = (x, -y - 0.175 * (1 if y == D else 0), 0); C_U.objects.link(o)

# 3) Cokol (1-qavat poli shu ustida)
bm = bmesh.new(); prism(bm, offset_outline(0.25), 0, PL)
finish('Cokol', bm, ['cokol'], C_P)

# 4) Oraliq plitalar (zinapoya teshiklari bilan) — 2-plita Alt+D
bm = bmesh.new(); prism(bm, offset_outline(EXT_T / 2), -SLAB, 0)
slab = finish('Plita_Q2', bm, ['plita'], C_P)
apply_bool(slab, [cutter(*h) for h in HOLES])
slab.location.z = zf(1)
linked(slab, 'Plita_Q3', FH, C_P)

# 5) Qavatlar: 1-qavat alohida (kirish eshiklari), 2-qavat tipik, 3-qavat = 2-qavatning Alt+D nusxasi
w1, f1 = build_exterior(0, 'Q1', QC[0]); w1.location.z = f1.location.z = zf(0)
i1 = build_interior('Q1', QC[0]); i1.location.z = zf(0)
w2, f2 = build_exterior(1, 'Q2', QC[1]); w2.location.z = f2.location.z = zf(1)
i2 = linked(i1, 'Q2_IchkiDevor', FH, QC[1])
for k in range(2, NFLOOR):
    linked(w2, f'Q{k + 1}_TashqiDevor', FH * (k - 1), QC[k])
    linked(f2, f'Q{k + 1}_Romlar', FH * (k - 1), QC[k])
    linked(i1, f'Q{k + 1}_IchkiDevor', FH * k, QC[k])

# 6) Zinapoyalar: 1->2 va 2->3 (bir xil mesh, Alt+D)
bm = bmesh.new(); stair_set(bm, 0.0)
st = finish('Zinapoya_Q1', bm, ['zina'], C_Z); st.location.z = zf(0)
for k in range(1, NFLOOR - 1):
    linked(st, f'Zinapoya_Q{k + 1}', FH * k, C_Z)

# 7) Tom: plita + karniz, parapet, zinapoya/lift chiqishlari
bm = bmesh.new(); prism(bm, offset_outline(0.45), zf(NFLOOR) - SLAB, zf(NFLOOR))
finish('Tom_Plita', bm, ['plita'], C_T)
bm = bmesh.new()
inner = offset_outline(EXT_T / 2 - 0.15)
for i in range(len(OUTLINE)):
    a = OUTLINE[i]; b = OUTLINE[(i + 1) % len(OUTLINE)]
    horiz = abs(a[1] - b[1]) < 1e-6
    wall(bm, a, b, 0.3, zf(NFLOOR), 0.9, ext=(0.15 if horiz else -0.15))
finish('Tom_Parapet', bm, ['devor'], C_T)
bm = bmesh.new()
pbox(bm, XL + 0.3, XR - 0.3, 0.5, YC - 0.3, zf(NFLOOR), zf(NFLOOR) + 0.04, 1)  # tom qoplamasi (o'rta)
pbox(bm, 0.3, XL + 0.3, 0.5, D - 0.3, zf(NFLOOR), zf(NFLOOR) + 0.04, 1)
pbox(bm, XR - 0.3, W - 0.3, 0.5, D - 0.3, zf(NFLOOR), zf(NFLOOR) + 0.04, 1)
pbox(bm, XL + 0.3, XR - 0.3, 0.3, 0.5, zf(NFLOOR), zf(NFLOOR) + 0.04, 1)
pbox(bm, 35.6, 43.1, 11.5, 19.5, zf(NFLOOR), zf(NFLOOR) + 3.0)   # asosiy zinapoya chiqishi
pbox(bm, 42.9, 46.45, 11.5, 16.2, zf(NFLOOR), zf(NFLOOR) + 3.6)  # lift mashina xonasi
pbox(bm, 35.4, 46.65, 11.3, 19.7, zf(NFLOOR) + 3.0, zf(NFLOOR) + 3.15)
finish('Tom_Chiqishlar', bm, ['devor', 'tom'], C_T)

# 8) Fasad: kirish zinasi, soyabon, hovli eshigi zinasi, oshxona zinasi
bm = bmesh.new()
box(bm, 36.9, 45.2, 0.2, 2.6, 0, PL)                         # kirish maydonchasi
for k in range(1, 4):
    box(bm, 36.9 - k * 0.35, 45.2 + k * 0.35, 2.6, 2.6 + k * 0.35, 0, PL - k * 0.15)
box(bm, 36.2, 45.9, 0.2, 3.2, PL + 3.0, PL + 3.25, 1)         # soyabon
for x in (36.6, 45.5):
    box(bm, x - 0.15, x + 0.15, 2.7, 3.0, PL, PL + 3.0, 1)    # soyabon ustunlari
pbox(bm, 33.9, 35.7, YC + 0.2, YC + 1.7, 0, PL)               # hovli eshigi maydonchasi
for k in range(1, 4):
    pbox(bm, 33.9, 35.7, YC + 1.7, YC + 1.7 + k * 0.35, 0, PL - k * 0.15)
pbox(bm, W + 0.2, W + 1.6, 11.9, 13.4, 0, PL)                 # oshxona eshigi
finish('Fasad_Kirish', bm, ['zina', 'ustun'], C_F)

# 9) Atrof: yer va hovli
bm = bmesh.new(); box(bm, -60, 140, -110, 70, -0.02, 0)
finish('Yer', bm, ['yer'], C_Y)
bm = bmesh.new(); pbox(bm, XL + 0.2, XR - 0.2, YC + 0.2, D + 8, 0, 0.02)
pbox(bm, -6, W + 6, -12, -0.2, 0, 0.02)
finish('Hovli_Maydon', bm, ['hovli'], C_Y)

# ------------------------------------------------------------------ yorug'lik, kamera
world = bpy.data.worlds.new('Osmon'); sc.world = world
try: world.use_nodes = True
except Exception: pass
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.55, 0.68, 0.85, 1); bg.inputs['Strength'].default_value = 0.55
sun = bpy.data.objects.new('Quyosh', bpy.data.lights.new('Quyosh', 'SUN'))
sun.data.energy = 5.5; sun.data.color = (1.0, 0.94, 0.85); sun.data.angle = math.radians(1.5)
import mathutils
sun.rotation_euler = mathutils.Vector((0.45, -0.75, -0.75)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(sun)  # nur old fasad (+Y) va chap yonga tushadi

def camera(name, loc, target, lens=30):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); cam.data.lens = lens
    cam.location = loc; sc.collection.objects.link(cam)
    import mathutils
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_end = 1000
    return cam

cam_front = camera('Kamera_Old', (-22, 48, 28), (41, -14, 4), 28)
cam_back = camera('Kamera_Hovli', (41, -88, 30), (41, -18, 5), 32)
cam_top = bpy.data.objects.new('Kamera_Tepa', bpy.data.cameras.new('Kamera_Tepa'))
cam_top.data.type = 'ORTHO'; cam_top.data.ortho_scale = 92; cam_top.data.clip_end = 1000
cam_top.location = (W / 2, -D / 2, 80); sc.collection.objects.link(cam_top)
sc.camera = cam_front

for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        continue
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

# ------------------------------------------------------------------ hisobot, saqlash, render
tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
print('OBYEKTLAR', len([o for o in bpy.data.objects if o.type == 'MESH']), 'UCHBURCHAKLAR', tris)

if OUT_BLEND:
    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print('SAQLANDI', OUT_BLEND)
if RENDER_DIR:
    os.makedirs(RENDER_DIR, exist_ok=True)
    for cam, fn in ((cam_front, 'maktab_old.png'), (cam_back, 'maktab_hovli.png'), (cam_top, 'maktab_tepa.png')):
        sc.camera = cam
        sc.render.filepath = os.path.join(RENDER_DIR, fn)
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    sc.camera = cam_front
