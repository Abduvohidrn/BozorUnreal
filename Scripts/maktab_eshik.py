# Maktab eshiklari: har bir ichki eshik ochiqligiga kosyak + tavaqa (sinflarda ko'rish oynachasi bilan),
# tashqi eshiklarga alyumin-shisha tavaqalar va asosiy kirishda shisha tambur (rasmdagidek:
# oq alyumin rom, katta shishalar, pastki qismi qizil g'isht plitka, markazda ikki tavaqali eshik,
# chapda bitta tavaqali ochiq eshik).
# Tavaqalar alohida obyekt, origin — oshiq-moshiqda (Unreal'da ochish animatsiyasi uchun qulay).
#   blender -b Assets/Maktab/Maktab_Reja.blend --python Scripts/maktab_eshik.py -- save
import bpy, bmesh, math, os, sys, random

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else \
    r'D:\Unreal Projects\BozorUnreal\Scripts'
SRC = open(os.path.join(HERE, 'maktab_qur.py'), encoding='utf-8').read()
_g = {}
exec(SRC[SRC.index("# ------------------------------------------------------------------ o'lchamlar"):
         SRC.index('# ------------------------------------------------------------------ sahna')], _g)
exec(SRC[SRC.index('# ------------------------------------------------------------------ tashqi devorlar rejasi'):
         SRC.index('def build_exterior')], _g)
exec(SRC[SRC.index('# ------------------------------------------------------------------ ichki devorlar'):
         SRC.index('def build_interior')], _g)
PL, FH, NFLOOR, INT_T, EXT_T = (_g[k] for k in ('PL', 'FH', 'NFLOOR', 'INT_T', 'EXT_T'))
EXT, INT, ext_openings, zf = _g['EXT'], _g['INT'], _g['ext_openings'], _g['zf']

sc = bpy.context.scene
root = bpy.data.collections.get('Maktab') or sc.collection
old = bpy.data.collections.get('Eshiklar')
if old:
    for ch in list(old.children):
        for o in list(ch.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(ch)
    for o in list(old.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
for me in [m for m in bpy.data.meshes if m.name.startswith('ESH_') and m.users == 0]:
    bpy.data.meshes.remove(me)
ESH = bpy.data.collections.new('Eshiklar'); root.children.link(ESH)
def sub(name):
    c = bpy.data.collections.new(name); ESH.children.link(c); return c


# ---------------------------------------------------------------- materiallar
def mat(name, c0, c1, rough, metal=0.0, kind='noise'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; L = nt.links; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.location = (-1200, 0)
    if kind == 'brick':                         # qizil g'isht plitka (rasmdagi tambur pastki qismi)
        k = nt.nodes.new('ShaderNodeTexBrick'); k.location = (-900, 0); k.offset = 0.5
        k.inputs['Scale'].default_value = 1.0
        k.inputs['Brick Width'].default_value = 0.30; k.inputs['Row Height'].default_value = 0.10
        k.inputs['Mortar Size'].default_value = 0.008
        k.inputs['Color1'].default_value = (*c0, 1); k.inputs['Color2'].default_value = (*c1, 1)
        k.inputs['Mortar'].default_value = (0.16, 0.05, 0.04, 1)
        L.new(uv.outputs['UV'], k.inputs['Vector'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.location = (-900, 300); n.inputs['Scale'].default_value = 1.5
        L.new(uv.outputs['UV'], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.location = (-650, 300)
        r.color_ramp.elements[0].position = 0.45; r.color_ramp.elements[1].position = 0.75
        L.new(n.outputs['Fac'], r.inputs['Fac'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.location = (-400, 100)
        mx.inputs['B'].default_value = (0.65, 0.6, 0.55, 1)
        L.new(k.outputs['Color'], mx.inputs['A']); L.new(r.outputs['Color'], mx.inputs['Factor'])
        L.new(mx.outputs['Result'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.location = (-300, -300); bp.inputs['Strength'].default_value = 0.4
        L.new(k.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    else:                                       # yog'och / bo'yoq: noise -> ramp (cho'zilgan tola)
        mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-1050, 0); mp.inputs['Scale'].default_value = (2, 2, 30)
        L.new(uv.outputs['UV'], mp.inputs['Vector'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.location = (-900, 0); n.inputs['Scale'].default_value = 3.0
        L.new(mp.outputs['Vector'], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.location = (-650, 0)
        r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
        L.new(n.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
    m.diffuse_color = (*c0, 1)
    return m

M = {
    'eshik': mat('M_Maktab_Eshik', (0.55, 0.36, 0.20), (0.66, 0.46, 0.27), 0.45),
    'kosyak': mat('M_Maktab_Kosyak', (0.88, 0.87, 0.84), (0.93, 0.92, 0.89), 0.5),
    'alyumin': bpy.data.materials['M_Maktab_Rom'],
    'oyna': bpy.data.materials['M_Maktab_Oyna'],
    'metall': bpy.data.materials.get('M_Maktab_Metall') or mat('M_Maktab_Metall', (0.5, 0.5, 0.5), (0.6, 0.6, 0.6), 0.4, 0.9),
    'gisht': mat('M_Maktab_QizilGisht', (0.26, 0.045, 0.035), (0.33, 0.065, 0.045), 0.8, kind='brick'),
    'pol': bpy.data.materials['M_Maktab_Zina'],
}


# ---------------------------------------------------------------- geometriya
def box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4: return
    v = [bm.verts.new(c) for c in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in f]).material_index = mi


def mesh(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lay = bm.loops.layers.uv.verify(); bm.normal_update()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[lay].uv = (c.x, c.y) if ax == 2 else ((c.y, c.z) if ax == 0 else (c.x, c.z))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for k in mats: me.materials.append(M[k])
    return me


def obj(col, name, me, loc, rot=0.0):
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = (0, 0, rot)
    col.objects.link(o); return o


_LEAF = {}
def leaf_wood(w, h=2.07, t=0.042):
    """Ichki eshik tavaqasi: yog'och, ko'rish oynachasi va dastagi bilan. Origin — oshiq-moshiq, +X bo'ylab."""
    key = ('w', round(w, 3))
    if key in _LEAF: return _LEAF[key]
    bm = bmesh.new(); y0, y1 = -t / 2, t / 2
    wx0, wx1, wz0, wz1 = w / 2 - 0.11, w / 2 + 0.11, 1.25, 1.85
    box(bm, 0, w, y0, y1, 0, wz0); box(bm, 0, w, y0, y1, wz1, h)
    box(bm, 0, wx0, y0, y1, wz0, wz1); box(bm, wx1, w, y0, y1, wz0, wz1)
    box(bm, wx0, wx1, -0.003, 0.003, wz0, wz1, 1)                       # oynacha
    for s in (-1, 1):                                                   # shtapik va dastak ikki tomonda
        yy = s * t / 2
        for (a0, a1, b0, b1) in ((wx0 - 0.03, wx1 + 0.03, wz0 - 0.03, wz0), (wx0 - 0.03, wx1 + 0.03, wz1, wz1 + 0.03),
                                 (wx0 - 0.03, wx0, wz0, wz1), (wx1, wx1 + 0.03, wz0, wz1)):
            box(bm, a0, a1, yy, yy + s * 0.012, b0, b1)
        box(bm, w - 0.115, w - 0.065, yy, yy + s * 0.012, 0.92, 1.12, 2)           # rozetka
        box(bm, w - 0.20, w - 0.08, yy + s * 0.045, yy + s * 0.065, 1.00, 1.03, 2)  # dastak
        box(bm, w - 0.10, w - 0.08, yy, yy + s * 0.065, 1.00, 1.03, 2)
    _LEAF[key] = mesh(f'ESH_Tavaqa_Yogoch_{w:.2f}', bm, ['eshik', 'oyna', 'metall'])
    return _LEAF[key]


def leaf_alu(w, h, handle=True, t=0.06):
    """Alyumin-shisha tavaqa (oq rom, pastda yaxlit panel, katta shisha, tik dastak)."""
    key = ('a', round(w, 3), round(h, 3), handle)
    if key in _LEAF: return _LEAF[key]
    bm = bmesh.new(); y0, y1 = -t / 2, t / 2; f = 0.09
    box(bm, 0, f, y0, y1, 0, h); box(bm, w - f, w, y0, y1, 0, h)
    box(bm, f, w - f, y0, y1, h - f, h)
    box(bm, f, w - f, y0, y1, 0, 0.32)                                  # pastki yaxlit panel
    box(bm, f, w - f, y0, y1, 0.32, 0.40)                               # o'rta to'sin
    box(bm, f, w - f, -0.004, 0.004, 0.40, h - f, 1)                    # shisha
    if handle:
        for s in (-1, 1):
            yy = s * t / 2
            box(bm, w - 0.16, w - 0.13, yy + s * 0.045, yy + s * 0.07, 0.80, 1.25, 2)   # tik tutqich
            for z in (0.84, 1.21):
                box(bm, w - 0.16, w - 0.13, yy, yy + s * 0.045, z - 0.015, z + 0.015, 2)
    _LEAF[key] = mesh(f'ESH_Tavaqa_Alyumin_{w:.2f}_{h:.2f}{"" if handle else "_qotirilgan"}', bm,
                      ['alyumin', 'oyna', 'metall'])
    return _LEAF[key]


def place_leaves(col, name, horiz, line, c, w, z, kind, open_deg=0.0, alu_h=2.14):
    """Ochiqlikka tavaqa(lar): w — ochiqlik kengligi (ramkasiz). Gorizontal devor: +X; tik: reja +y = Blender -Y."""
    base = 0.0 if horiz else -math.pi / 2
    def P(u):  return (u, -line, z) if horiz else (line, -u, z)
    gapw = 0.006
    if kind == 'yogoch':
        mk = lambda ww: leaf_wood(ww)
    else:
        mk = lambda ww: leaf_alu(ww, alu_h)
    u0, u1 = c - w / 2, c + w / 2
    out = []
    if w <= 1.25:
        o = obj(col, name, mk(w - 2 * gapw), P(u0 + gapw), base + math.radians(open_deg)); out.append(o)
    else:
        lw = w / 2 - 1.5 * gapw
        out.append(obj(col, name + '_Chap', mk(lw), P(u0 + gapw), base + math.radians(open_deg)))
        out.append(obj(col, name + "_O'ng", mk(lw), P(u1 - gapw), base + math.pi - math.radians(open_deg * 0.6)))
    return out


# ================================================================ 1) ichki eshiklar (har qavat)
rng = random.Random(11)
bmK = bmesh.new()                                                       # kosyaklar (Q1), keyin Alt+D
doors = []
for a, b, ops in INT:
    (ax, ay), (bx, by) = a, b
    horiz = abs(ay - by) < 1e-6
    line = ay if horiz else ax
    for c, w, zb, zt in ops:
        if zt > 2.5: continue                                           # gap() — eshik emas
        doors.append((horiz, line, c, w))
        u0, u1 = c - w / 2, c + w / 2; tt = INT_T / 2 + 0.02; k = 0.07
        def kb(a0, a1, b0, b1, z0, z1):
            if horiz: box(bmK, a0, a1, -(b0), -(b1), z0, z1, 0)
            else:     box(bmK, b0, b1, -a0, -a1, z0, z1, 0)
        kb(u0 - k, u0, line - tt, line + tt, 0, zt + k)                 # chap kosyak + nalichnik
        kb(u1, u1 + k, line - tt, line + tt, 0, zt + k)                 # o'ng
        kb(u0 - k, u1 + k, line - tt, line + tt, zt, zt + k)            # tepa
kos_me = mesh('ESH_Kosyaklar', bmK, ['kosyak'])
for k in range(NFLOOR):
    col = sub(f'Eshik_Q{k + 1}')
    obj(col, f'Kosyaklar_Q{k + 1}', kos_me, (0, 0, zf(k)))
    for i, (horiz, line, c, w) in enumerate(doors):
        ang = rng.choice((0, 0, 0, 75, -75, 30))                        # ayrimlari ochiq
        place_leaves(col, f'Eshik_Q{k + 1}_{i + 1:02d}', horiz, line, c, w - 0.01, zf(k), 'yogoch', ang)

# ================================================================ 2) tashqi eshiklar (1-qavat): alyumin-shisha
col = sub('Eshik_Tashqi')
for a, b, spans in EXT:
    horiz = abs(a[1] - b[1]) < 1e-6
    line = a[1] if horiz else a[0]
    for c, w, zb, zt, kind in ext_openings(spans, 0):
        if kind != 'door': continue
        inner = w - 0.12; h = (zt - 0.6) - 0.06 - 0.01                  # fortochka ostigacha
        if inner > 2.5:                                                 # asosiy kirish: 2 tavaqa + yon qotirilgan shisha
            side = (inner - 1.8) / 2
            place_leaves(col, 'Kirish_Ichki', horiz, line, c, 1.8, PL, 'alu', 0, h)
            for sgn in (-1, 1):
                cc = c + sgn * (0.9 + side / 2)
                obj(col, 'Kirish_Ichki_Yon', leaf_alu(side - 0.01, h, handle=False),
                    (cc - side / 2 + 0.005, -line, PL) if horiz else (line, -(cc - side / 2 + 0.005), PL),
                    0.0 if horiz else -math.pi / 2)
        else:
            place_leaves(col, f'Eshik_Tashqi_{kind}', horiz, line, c, inner, PL, 'alu', 0, h)

# ================================================================ 3) kirish tambur (rasmdagidek)
bm = bmesh.new()                                                        # 0 alyumin, 1 shisha, 2 g'isht, 3 pol
X0, X1, Yw, Yf = 36.70, 45.35, 0.2, 2.5                                 # chap/o'ng, devor yuzi, old tekislik (Blender Y)
Z0, ZT, ZP, ZTOP = PL, PL + 2.22, PL + 0.95, PL + 3.0                   # pol, fortochka to'sini, g'isht balandligi, tepa
f, d = 0.07, 0.09                                                       # profil eni, chuqurligi
def fv(x, z0=Z0, z1=ZTOP): box(bm, x - f / 2, x + f / 2, Yf - d / 2, Yf + d / 2, z0, z1, 0)   # old tik profil
def fh(x0, x1, z):         box(bm, x0, x1, Yf - d / 2, Yf + d / 2, z - f / 2, z + f / 2, 0)    # old yotiq profil
def gl(x0, x1, z0, z1):    box(bm, x0, x1, Yf - 0.004, Yf + 0.004, z0, z1, 1)
def plinth_front(x0, x1):
    box(bm, x0, x1, Yf - 0.07, Yf + 0.07, Z0, ZP, 2)
    box(bm, x0 - 0.01, x1 + 0.01, Yf - 0.09, Yf + 0.10, ZP, ZP + 0.04, 0)          # oq podokonnik
# old tomon (tashqaridan qaraganda chapdan o'ngga): [vitraj 45.35-42.85][bitta tavaqa 42.85-41.90]
# [yon shisha 41.90-41.10][ikki tavaqa 41.10-39.50][vitraj 39.50-36.70]  (Blender +X tashqaridan qaraganda chapda)
for x0_, x1_ in ((X0, 39.50), (42.85, X1)):
    plinth_front(x0_, x1_)
    xm = (x0_ + x1_) / 2
    fh(x0_, x1_, ZP + 0.07); fh(x0_, x1_, ZT)
    gl(x0_, x1_, ZP + 0.1, ZT); gl(x0_, x1_, ZT, ZTOP)
    fv(xm, ZP + 0.04)
for x in (X0, 39.50, 41.10, 41.90, 42.85, X1):
    fv(x)
fh(X0, X1, ZTOP - f / 2); fh(39.5, 42.85, ZT)
gl(39.5, 42.85, ZT, ZTOP)                                               # eshiklar ustidagi shisha
box(bm, 41.10, 41.90, Yf - 0.03, Yf + 0.03, Z0, Z0 + 0.32, 0)           # yon shisha pastki paneli
gl(41.10, 41.90, Z0 + 0.32, ZT)
fh(41.10, 41.90, Z0 + 0.32)
# yon tomonlar (x = X0 va X1), devordan old tekislikkacha
for x in (X0, X1):
    box(bm, x - 0.07, x + 0.07, Yw, Yf, Z0, ZP, 2)
    box(bm, x - 0.09, x + 0.10, Yw, Yf + 0.05, ZP, ZP + 0.04, 0)
    for y in (Yw + 0.04, (Yw + Yf) / 2):
        box(bm, x - d / 2, x + d / 2, y - f / 2, y + f / 2, Z0, ZTOP, 0)
    for z in (ZP + 0.07, ZT, ZTOP - f / 2):
        box(bm, x - d / 2, x + d / 2, Yw, Yf, z - f / 2, z + f / 2, 0)
    box(bm, x - 0.004, x + 0.004, Yw, Yf, ZP + 0.1, ZTOP, 1)
# pol (bej plitka) va eshik ostonasi
box(bm, X0 - 0.3, X1 + 0.3, Yw, Yf + 0.2, PL - 0.03, PL + 0.005, 3)
box(bm, 39.5, 42.85, Yf - 0.06, Yf + 0.06, PL, PL + 0.015, 0)
tambur = obj(col, 'Kirish_Tambur', mesh('ESH_Kirish_Tambur', bm, ['alyumin', 'oyna', 'gisht', 'pol']), (0, 0, 0))
# tambur eshiklari: chapdagi bitta tavaqa tashqariga ochiq (rasmdagidek), markazdagi ikki tavaqa yopiq
lh = ZT - f / 2 - Z0 - 0.01
obj(col, 'Kirish_Eshik_Chap', leaf_alu(0.95 - f - 0.01, lh), (42.85 - f / 2 - 0.005, Yf, Z0), math.pi - math.radians(62))
lw = (41.10 - 39.50 - f) / 2 - 0.008
obj(col, 'Kirish_Eshik_Markaz_Chap', leaf_alu(lw, lh), (41.10 - f / 2 - 0.004, Yf, Z0), math.pi)
obj(col, "Kirish_Eshik_Markaz_O'ng", leaf_alu(lw, lh), (39.50 + f / 2 + 0.004, Yf, Z0), 0.0)

n_leaf = sum(1 for o in ESH.all_objects if o.name.startswith(('Eshik_Q1_',)))
print('ESHIK ichki eshiklar/qavat', len(doors), 'tavaqa Q1', n_leaf, 'obyektlar', len(ESH.all_objects))
if '--' in sys.argv and 'save' in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.save_mainfile(); print('SAQLANDI', bpy.data.filepath)
