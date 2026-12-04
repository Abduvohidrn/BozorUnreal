# Maktab fasadini boyitish: deraza podokonnik va sandriklari, ganch panellar, karniz,
# kirish peshtoqi (ko'k koshin + "MAKTAB" yozuvi), zinapoya derazalarida panjara, vodostoklar,
# bayroq ustunlari, old tomonda gulzor/buta qatori.
# Ochiq Blender'da (MCP) yoki fon rejimida ishlaydi; qayta ishga tushirilsa eski 'Fasad_Boy' o'chiriladi.
#   blender -b Assets/Maktab/Maktab_Reja.blend --python Scripts/maktab_fasad.py -- save
import bpy, bmesh, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else \
    r'D:\Unreal Projects\BozorUnreal\Scripts'
SRC = open(os.path.join(HERE, 'maktab_qur.py'), encoding='utf-8').read()
# maktab_qur.py dan faqat o'lchamlar va tashqi devor rejasini olamiz (bitta manba)
_g = {}
exec(SRC[SRC.index('# ------------------------------------------------------------------ o\'lchamlar'):
         SRC.index('# ------------------------------------------------------------------ sahna')], _g)
exec(SRC[SRC.index('# ------------------------------------------------------------------ tashqi devorlar rejasi'):
         SRC.index('def build_exterior')], _g)
FH, PL, EXT_T, W, D, XL, XR, YC, NFLOOR = (_g[k] for k in ('FH', 'PL', 'EXT_T', 'W', 'D', 'XL', 'XR', 'YC', 'NFLOOR'))
EXT, ext_openings, zf = _g['EXT'], _g['ext_openings'], _g['zf']
OUT = EXT_T / 2                     # tashqi yuz devor o'qidan 0.2 m
ROOF = zf(NFLOOR)                   # tom plitasi ustki sathi

# ---------------------------------------------------------------- kolleksiya (qayta qurish)
sc = bpy.context.scene
root = bpy.data.collections.get('Maktab') or sc.collection
old = bpy.data.collections.get('Fasad_Boy')
if old:
    for o in list(old.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
COL = bpy.data.collections.new('Fasad_Boy'); root.children.link(COL)


# ---------------------------------------------------------------- materiallar (videodagi usul: noise -> ramp)
def mat(name, c0, c1=None, rough=0.8, metal=0.0, nscale=3.0, brick=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; L = nt.links
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.location = (-1200, 0)
    if brick:                                   # koshin plitkalar: Brick, Scale=1 (metr)
        w, h, c2, mort = brick
        k = nt.nodes.new('ShaderNodeTexBrick'); k.location = (-900, 0); k.offset = 0.0
        k.inputs['Scale'].default_value = 1.0
        k.inputs['Brick Width'].default_value = w; k.inputs['Row Height'].default_value = h
        k.inputs['Mortar Size'].default_value = 0.006
        k.inputs['Color1'].default_value = (*c0, 1); k.inputs['Color2'].default_value = (*c2, 1)
        k.inputs['Mortar'].default_value = (*mort, 1)
        L.new(uv.outputs['UV'], k.inputs['Vector']); col = k.outputs['Color']
        # chok -> roughness (chok xira, koshin yaltiroq)
        r = nt.nodes.new('ShaderNodeValToRGB'); r.location = (-600, -300)
        r.color_ramp.elements[0].color = (rough, rough, rough, 1)
        r.color_ramp.elements[1].position = 0.5; r.color_ramp.elements[1].color = (0.9, 0.9, 0.9, 1)
        L.new(k.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Roughness'])
    else:
        col = None
    n = nt.nodes.new('ShaderNodeTexNoise'); n.location = (-900, 300)
    n.inputs['Scale'].default_value = nscale; n.inputs['Detail'].default_value = 3.0
    L.new(uv.outputs['UV'], n.inputs['Vector'])
    if col is None:
        r = nt.nodes.new('ShaderNodeValToRGB'); r.location = (-600, 300)
        r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[0].color = (*c0, 1)
        r.color_ramp.elements[1].position = 0.7; r.color_ramp.elements[1].color = (*(c1 or c0), 1)
        L.new(n.outputs['Fac'], r.inputs['Fac']); col = r.outputs['Color']
    else:                                       # koshin ustiga chang (Multiply, kir maskasi)
        mr = nt.nodes.new('ShaderNodeValToRGB'); mr.location = (-600, 500)
        mr.color_ramp.elements[0].position = 0.5; mr.color_ramp.elements[1].position = 0.8
        L.new(n.outputs['Fac'], mr.inputs['Fac'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.location = (-300, 200); mx.inputs['B'].default_value = (0.7, 0.68, 0.64, 1)
        L.new(col, mx.inputs['A']); L.new(mr.outputs['Color'], mx.inputs['Factor']); col = mx.outputs['Result']
    L.new(col, b.inputs['Base Color'])
    m.diffuse_color = (*c0, 1)
    return m

M = {
    'oq': bpy.data.materials['M_Maktab_Ustun'],
    'beton': bpy.data.materials['M_Maktab_Plita'],
    'koshin': mat('M_Maktab_Koshin', (0.04, 0.20, 0.50), rough=0.15, nscale=0.6,
                  brick=(0.15, 0.15, (0.06, 0.36, 0.58), (0.85, 0.84, 0.80))),
    'feruza': mat('M_Maktab_Feruza', (0.10, 0.48, 0.58), (0.14, 0.55, 0.64), rough=0.2, nscale=6),
    'metall': mat('M_Maktab_Metall', (0.48, 0.49, 0.50), (0.60, 0.61, 0.62), rough=0.45, metal=0.8, nscale=4),
    'oltin': mat('M_Maktab_Oltin', (0.85, 0.62, 0.22), (0.95, 0.75, 0.35), rough=0.25, metal=1.0),
    'buta': mat('M_Maktab_Buta', (0.03, 0.08, 0.02), (0.07, 0.15, 0.04), rough=0.9, nscale=4),
    'tuproq': mat('M_Maktab_Tuproq', (0.20, 0.14, 0.09), (0.28, 0.20, 0.13), rough=1.0, nscale=8),
    'b_kok': mat('M_Bayroq_Kok', (0.0, 0.45, 0.70), rough=0.7),
    'b_oq': mat('M_Bayroq_Oq', (0.92, 0.92, 0.92), rough=0.7),
    'b_yashil': mat('M_Bayroq_Yashil', (0.12, 0.62, 0.22), rough=0.7),
    'b_qizil': mat('M_Bayroq_Qizil', (0.80, 0.08, 0.08), rough=0.7),
}


# ---------------------------------------------------------------- geometriya yordamchilari
def box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    """Blender koordinatasida quti."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4: return
    v = [bm.verts.new(c) for c in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in f]).material_index = mi


class Seg:
    """Tashqi devor segmenti: u — devor bo'ylab (reja koordinatasi), o — devordan tashqariga (m)."""
    def __init__(self, a, b):
        (ax, ay), (bx, by) = a, b
        self.horiz = abs(ay - by) < 1e-6
        dx, dy = bx - ax, by - ay; l = math.hypot(dx, dy)
        self.nx, self.ny = dy / l, -dx / l          # tashqi normal (reja)
        self.line = ay if self.horiz else ax
        self.s0, self.s1 = (min(ax, bx), max(ax, bx)) if self.horiz else (min(ay, by), max(ay, by))

    def box(self, bm, u0, u1, o0, o1, z0, z1, mi=0):
        if self.horiz:
            y0, y1 = self.line + self.ny * o0, self.line + self.ny * o1
            box(bm, u0, u1, -y0, -y1, z0, z1, mi)
        else:
            x0, x1 = self.line + self.nx * o0, self.line + self.nx * o1
            box(bm, x0, x1, -u0, -u1, z0, z1, mi)

    def point(self, u, o):
        """Reja nuqtasi -> Blender (x, y)."""
        return (u, -(self.line + self.ny * o)) if self.horiz else (self.line + self.nx * o, -u)


def cyl(bm, x, y, z0, z1, r, seg=8, mi=0, r_top=None):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r_top or r,
                                depth=z1 - z0)
    for v in res['verts']:
        v.co.x += x; v.co.y += y; v.co.z += (z0 + z1) / 2
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.material_index = mi


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lay = bm.loops.layers.uv.verify(); bm.normal_update()
    for f in bm.faces:                                   # box UV, 1 birlik = 1 m
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[lay].uv = (c.x, c.y) if ax == 2 else ((c.y, c.z) if ax == 0 else (c.x, c.z))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for k in mats: me.materials.append(M[k])
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob)
    return ob


SEGS = [(Seg(a, b), spans) for a, b, spans in EXT]

# ================================================================ 1) Derazalar: podokonnik, sandrik, ganch panel
bm = bmesh.new()
nwin = 0
for s, spans in SEGS:
    front = s.horiz and s.line == 0
    for k in range(NFLOOR):
        z0 = zf(k)
        for c, w, zb, zt, kind in ext_openings(spans, min(k, 1)):
            if kind == 'door':
                continue
            u0, u1 = c - w / 2, c + w / 2
            # podokonnik (tashqi deraza tokchasi) — barcha derazalarda
            s.box(bm, u0 - 0.08, u1 + 0.08, OUT - 0.02, OUT + 0.14, z0 + zb - 0.06, z0 + zb, 0)
            if kind in ('room', 'corr'):
                # sandrik: deraza ustidagi profil (ikki pog'ona)
                s.box(bm, u0 - 0.15, u1 + 0.15, OUT - 0.02, OUT + 0.12, z0 + zt + 0.10, z0 + zt + 0.22, 0)
                s.box(bm, u0 - 0.10, u1 + 0.10, OUT - 0.02, OUT + 0.07, z0 + zt + 0.02, z0 + zt + 0.10, 0)
                # yon tasmalar (nalichnik)
                s.box(bm, u0 - 0.10, u0, OUT - 0.02, OUT + 0.04, z0 + zb, z0 + zt + 0.02, 0)
                s.box(bm, u1, u1 + 0.10, OUT - 0.02, OUT + 0.04, z0 + zb, z0 + zt + 0.02, 0)
                # ganch panel deraza ostida (2-3 qavat, old va hovli fasadlari)
                if k > 0 and s.horiz:
                    pu0, pu1, pz0, pz1 = c - w * 0.42, c + w * 0.42, z0 + zb - 0.62, z0 + zb - 0.16
                    t = 0.05
                    s.box(bm, pu0, pu1, OUT - 0.02, OUT + 0.03, pz1 - t, pz1, 0)
                    s.box(bm, pu0, pu1, OUT - 0.02, OUT + 0.03, pz0, pz0 + t, 0)
                    s.box(bm, pu0, pu0 + t, OUT - 0.02, OUT + 0.03, pz0, pz1, 0)
                    s.box(bm, pu1 - t, pu1, OUT - 0.02, OUT + 0.03, pz0, pz1, 0)
                    # o'rtadagi romb (girih uslubidagi oddiy naqsh) — feruza
                    cz = (pz0 + pz1) / 2; dd = 0.13
                    if s.horiz:
                        y = -(s.line + s.ny * (OUT + 0.02))
                        vs = [bm.verts.new(p) for p in [(c - dd, y, cz), (c, y, cz + dd), (c + dd, y, cz), (c, y, cz - dd)]]
                        f = bm.faces.new(vs if s.ny < 0 else list(reversed(vs))); f.material_index = 1
            nwin += 1
finish('Fasad_Derazalar', bm, ['oq', 'feruza'])

# ================================================================ 2) Karniz (tom ostida ikki pog'ona) va 1-qavat belbog'i
bm = bmesh.new()
for s, _ in SEGS:
    for (o, z0, z1) in ((0.30, ROOF - 0.30, ROOF + 0.05), (0.18, ROOF - 0.55, ROOF - 0.30),
                        (0.10, ROOF - 0.70, ROOF - 0.55)):
        s.box(bm, s.s0 - o - OUT, s.s1 + o + OUT, OUT - 0.05, OUT + o, z0, z1, 0)
    # tishli frizi (karniz ostida mayda kvadratlar)
    u = s.s0 + 0.4
    while u < s.s1 - 0.4:
        s.box(bm, u, u + 0.14, OUT - 0.02, OUT + 0.08, ROOF - 0.88, ROOF - 0.74, 0); u += 0.45
    # 1-qavat ustidagi belbog' (tokcha)
    s.box(bm, s.s0 - OUT - 0.08, s.s1 + OUT + 0.08, OUT - 0.02, OUT + 0.10, zf(1) - 0.12, zf(1) + 0.02, 0)
finish('Fasad_Karniz', bm, ['oq'])

# ================================================================ 3) Zinapoya derazalariga panjara (feruza)
bm = bmesh.new()
for s, spans in SEGS:
    for k in range(NFLOOR):
        z0 = zf(k)
        for c, w, zb, zt, kind in ext_openings(spans, min(k, 1)):
            if kind != 'stair':
                continue
            u0, u1 = c - w / 2 - 0.25, c + w / 2 + 0.25
            za, zb_ = z0 + zb - 0.25, z0 + zt + 0.25
            # koshin ramka
            for (a0, a1, b0, b1) in ((u0, u1, za, za + 0.18), (u0, u1, zb_ - 0.18, zb_),
                                     (u0, u0 + 0.18, za, zb_), (u1 - 0.18, u1, za, zb_)):
                s.box(bm, a0, a1, OUT - 0.02, OUT + 0.06, b0, b1, 1)
            # panjara: tik va yotiq tayoqchalar
            st = 0.22; u = u0 + 0.18 + st
            while u < u1 - 0.18 - 0.05:
                s.box(bm, u - 0.02, u + 0.02, OUT + 0.02, OUT + 0.06, za + 0.18, zb_ - 0.18, 0); u += st
            z = za + 0.18 + st
            while z < zb_ - 0.18 - 0.05:
                s.box(bm, u0 + 0.18, u1 - 0.18, OUT + 0.02, OUT + 0.06, z - 0.02, z + 0.02, 0); z += st
finish('Fasad_Panjara', bm, ['feruza', 'koshin'])

# ================================================================ 4) Kirish peshtoqi
bm = bmesh.new()
cx = 41.05; xa0, xa1, xb0, xb1 = 36.05, 36.65, 45.4, 46.0   # yon WC derazalariga tegmaydi
top = ROOF + 2.2
for x0, x1 in ((xa0, xa1), (xb0, xb1)):
    box(bm, x0, x1, 0.2, 1.1, 0, top, 0)                       # pylon (oq)
    box(bm, x0 + 0.12, x1 - 0.12, 1.1, 1.14, 1.2, top - 1.6, 1)   # koshin qoplama
    box(bm, x0 - 0.1, x1 + 0.1, 0.15, 1.25, 0, 0.9, 0)          # pylon poydevori
    box(bm, x0 - 0.12, x1 + 0.12, 0.1, 1.3, top, top + 0.18, 0) # pylon qalpog'i
box(bm, xa0, xb1, 0.2, 1.1, ROOF + 0.9, top, 0)                 # ustki to'sin
box(bm, xa1 + 0.15, xb0 - 0.15, 1.1, 1.14, ROOF + 1.05, top - 0.15, 1)  # yozuv foni (koshin)
box(bm, xa0 - 0.15, xb1 + 0.15, 0.1, 1.3, top + 0.18, top + 0.35, 0)    # yuqori karniz
# peshtoq ichidagi ark ko'rinishi: to'sin ostida pog'onali "sharafa"
for i, h in enumerate((0.35, 0.25, 0.15)):
    box(bm, xa1, xb0, 0.2, 1.1 - i * 0.25, ROOF + 0.9 - (i + 1) * h, ROOF + 0.9 - i * h, 0)
finish('Fasad_Peshtoq', bm, ['oq', 'koshin'])

# "MAKTAB" yozuvi
cu = bpy.data.curves.new('Yozuv_Maktab', 'FONT')
cu.body = 'MAKTAB'; cu.size = 0.85; cu.extrude = 0.03; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
cu.space_character = 1.15
tx = bpy.data.objects.new('Fasad_Yozuv', cu); COL.objects.link(tx)
tx.location = (cx, 1.18, (ROOF + 1.05 + top - 0.15) / 2); tx.rotation_euler = (math.radians(90), 0, math.radians(180))  # +Y tomondan o'qiladi
cu.materials.append(M['oltin'])

# ================================================================ 5) Vodostoklar (tarnov quvurlari)
bm = bmesh.new()
for s, _ in SEGS:
    L_ = s.s1 - s.s0
    us = [s.s0 + 0.9, s.s1 - 0.9] + ([s.s0 + L_ / 2 + 1.4] if L_ > 30 else [])
    for u in us:
        if s.horiz and s.line == 0 and 34.5 < u < 47.5:
            continue                                            # peshtoq oldida emas
        x, y = s.point(u, OUT + 0.12)
        cyl(bm, x, y, 0.15, ROOF - 0.75, 0.055, 8, 0)
        cyl(bm, x, y, ROOF - 0.95, ROOF - 0.70, 0.14, 8, 0, r_top=0.20)   # voronka
        x2, y2 = s.point(u, OUT + 0.30)
        box(bm, x2 - 0.06, x2 + 0.06, y2 - 0.06, y2 + 0.06, 0.05, 0.17, 0)  # pastki tirsak
        for z in (2.0, 5.6, 9.2):                               # devorga mahkamlagich
            a, b_ = s.point(u, OUT), s.point(u, OUT + 0.12)
            box(bm, min(a[0], b_[0]) - 0.03, max(a[0], b_[0]) + 0.03, min(a[1], b_[1]) - 0.03,
                max(a[1], b_[1]) + 0.03, z, z + 0.05, 0)
finish('Fasad_Vodostok', bm, ['metall'])

# ================================================================ 6) Bayroq ustunlari va bayroq
bm = bmesh.new()
poles = (37.5, 41.05, 44.6)
for x in poles:
    cyl(bm, x, 9.5, 0.0, 9.0, 0.05, 10, 0)
    cyl(bm, x, 9.5, 9.0, 9.12, 0.09, 10, 0)
    box(bm, x - 0.35, x + 0.35, 9.15, 9.85, 0, 0.25, 1)
finish('Bayroq_Ustunlar', bm, ['metall', 'beton'])

bm = bmesh.new()
fw, fh = 1.8, 0.9                                     # bayroq: ko'k / oq / yashil, oraliqda qizil chiziq
bands = [(0, 1 / 3 - 0.02, 0), (1 / 3 - 0.02, 1 / 3, 3), (1 / 3, 2 / 3, 1), (2 / 3, 2 / 3 + 0.02, 3), (2 / 3 + 0.02, 1, 2)]
for x in poles[1:2]:
    z_top = 8.85
    for a, b_, mi in bands:
        za, zb2 = z_top - fh * b_, z_top - fh * a
        nseg = 8
        for i in range(nseg):                         # ozgina to'lqin
            t0, t1 = i / nseg, (i + 1) / nseg
            y0 = 9.5 + 0.08 * math.sin(t0 * math.pi * 2); y1 = 9.5 + 0.08 * math.sin(t1 * math.pi * 2)
            vs = [bm.verts.new(p) for p in [(x + 0.06 + fw * t0, y0, zb2), (x + 0.06 + fw * t1, y1, zb2),
                                            (x + 0.06 + fw * t1, y1, za), (x + 0.06 + fw * t0, y0, za)]]
            bm.faces.new(vs).material_index = mi
fl = finish('Bayroq', bm, ['b_kok', 'b_oq', 'b_yashil', 'b_qizil'])
mod = fl.modifiers.new('Qalinlik', 'SOLIDIFY'); mod.thickness = 0.01

# ================================================================ 7) Old tomonda gulzor (bordyur + butalar)
bm = bmesh.new()
for x0, x1 in ((1.0, 34.8), (47.3, 81.5)):
    box(bm, x0, x1, 0.45, 2.0, 0, 0.30, 0)                      # bordyur (beton)
    box(bm, x0 + 0.1, x1 - 0.1, 0.55, 1.9, 0.30, 0.32, 1)       # tuproq
    x = x0 + 0.9
    while x < x1 - 0.6:                                         # kesilgan buta (shamshod)
        box(bm, x - 0.45, x + 0.45, 0.75, 1.7, 0.32, 1.05, 2); x += 1.15
finish('Fasad_Gulzor', bm, ['beton', 'tuproq', 'buta'])

# ---------------------------------------------------------------- hisobot
tris = 0
for o in COL.objects:
    if o.type == 'MESH':
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
print('FASAD obyektlar', len(COL.objects), 'derazalar', nwin, 'uchburchak', tris)

if '--' in sys.argv and 'save' in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.save_mainfile(); print('SAQLANDI', bpy.data.filepath)
