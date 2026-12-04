# Maktab materiallariga Blender Guru "How to Texture in Blender" usullari bilan tekstura berish.
# Faqat videodagi node'lar: Brick/Noise teksturalar, Noise -> Color Ramp mask, Hue/Saturation/Value,
# Mix Color (Mix / Multiply / Screen / Color Burn / Subtract), roughness ga mask, Bump, Frame + label.
# Koordinata: maktab_qur.py bergan box-UV (1 UV birlik = 1 metr) va dunyo balandligi (Geometry Position Z).
#
#   blender -b Assets/Maktab/Maktab_Reja.blend --python Scripts/maktab_tekstura.py -- save
#   blender -b ... --python Scripts/maktab_tekstura.py -- render <papka>
import bpy, sys, os, math, mathutils

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = argv[0] if argv else 'render'
OUT = argv[1] if len(argv) > 1 else ''


# ---------------------------------------------------------------- yordamchilar
class G:
    """Bitta material uchun node quruvchi."""
    def __init__(self, name):
        self.m = bpy.data.materials[name]
        self.nt = self.m.node_tree; self.L = self.nt.links
        self.b = next(n for n in self.nt.nodes if n.type == 'BSDF_PRINCIPLED')
        self.out = next(n for n in self.nt.nodes if n.type == 'OUTPUT_MATERIAL')
        self.b.location = (600, 0); self.out.location = (900, 0)
        self.x = -2400
        self.uv = self.n('ShaderNodeUVMap', -2800, 0, 'UV (metr)').outputs['UV']
        geo = self.n('ShaderNodeNewGeometry', -2800, -300, 'Dunyo pozitsiyasi')
        sep = self.n('ShaderNodeSeparateXYZ', -2600, -300)
        self.L.new(geo.outputs['Position'], sep.inputs[0])
        self.z = sep.outputs['Z']; self.pos = geo.outputs['Position']

    def n(self, typ, x, y, label=None):
        k = self.nt.nodes.new(typ); k.location = (x, y)
        if label: k.label = label
        return k

    def frame(self, label, nodes, color=(0.25, 0.25, 0.3)):
        f = self.n('NodeFrame', 0, 0, label); f.use_custom_color = True; f.color = color
        for k in nodes: k.parent = f

    def mix(self, blend, x, y, label, fac=None, b=None):
        m = self.n('ShaderNodeMix', x, y, label); m.data_type = 'RGBA'; m.blend_type = blend
        m.clamp_factor = True; m.clamp_result = True
        if fac is not None: m.inputs['Factor'].default_value = fac
        if b is not None: m.inputs['B'].default_value = (*b, 1) if len(b) == 3 else b
        return m

    def ramp(self, x, y, a, b, label=None, ca=(0, 0, 0), cb=(1, 1, 1), const=False):
        r = self.n('ShaderNodeValToRGB', x, y, label); e = r.color_ramp.elements
        e[0].position, e[0].color = a, (*ca, 1); e[1].position, e[1].color = b, (*cb, 1)
        if const: r.color_ramp.interpolation = 'CONSTANT'
        return r

    def noise(self, x, y, scale, detail=4.0, rough=0.6, label=None, vec=None, stretch=None):
        k = self.n('ShaderNodeTexNoise', x, y, label)
        k.inputs['Scale'].default_value = scale
        k.inputs['Detail'].default_value = min(detail, 6.0)   # videodagi maslahat: 5-6 dan oshmasin
        k.inputs['Roughness'].default_value = rough
        v = vec or self.uv
        if stretch:                                          # Mapping: bir yo'nalishda cho'zish
            mp = self.n('ShaderNodeMapping', x - 200, y, 'Cho\'zish')
            mp.inputs['Scale'].default_value = stretch
            self.L.new(v, mp.inputs['Vector']); v = mp.outputs['Vector']
        self.L.new(v, k.inputs['Vector'])
        return k

    def brick(self, x, y, w, h, mortar, label, c1=(1, 1, 1), c2=(1, 1, 1), mc=(0, 0, 0), offset=0.5, bias=0.0):
        k = self.n('ShaderNodeTexBrick', x, y, label)
        k.offset = offset
        k.inputs['Scale'].default_value = 1.0               # standart 5 — metrda ishlash uchun 1
        k.inputs['Brick Width'].default_value = w; k.inputs['Row Height'].default_value = h
        k.inputs['Mortar Size'].default_value = mortar; k.inputs['Mortar Smooth'].default_value = 0.25
        k.inputs['Bias'].default_value = bias
        k.inputs['Color1'].default_value = (*c1, 1); k.inputs['Color2'].default_value = (*c2, 1)
        k.inputs['Mortar'].default_value = (*mc, 1)
        self.L.new(self.uv, k.inputs['Vector'])
        return k

    def math(self, op, x, y, a=None, b=None, label=None):
        k = self.n('ShaderNodeMath', x, y, label); k.operation = op
        if a is not None: k.inputs[0].default_value = a
        if b is not None: k.inputs[1].default_value = b
        return k

    def hsv(self, x, y, h, s, v, label):
        k = self.n('ShaderNodeHueSaturation', x, y, label)
        k.inputs['Hue'].default_value = h; k.inputs['Saturation'].default_value = s
        k.inputs['Value'].default_value = v
        return k

    def bump(self, height, strength, dist=0.02):
        k = self.n('ShaderNodeBump', 350, -500, 'Bump')
        k.inputs['Strength'].default_value = strength; k.inputs['Distance'].default_value = dist
        self.L.new(height, k.inputs['Height']); self.L.new(k.outputs['Normal'], self.b.inputs['Normal'])
        return k

    def ground_mask(self, x, y, h0, h1, label='Yerga yaqin (sachrash)'):
        """Dunyo Z: h0 dan past = 1, h1 dan yuqori = 0."""
        r = self.ramp(x, y, h0 / 30.0, h1 / 30.0, label, (1, 1, 1), (0, 0, 0))
        d = self.math('DIVIDE', x - 180, y, b=30.0); self.L.new(self.z, d.inputs[0])
        self.L.new(d.outputs[0], r.inputs['Fac'])
        return r, d

    def dirt_layers(self, col_in, base_y, dirt_col, dirt_amt, scale=0.35, height=None,
                    streak=0.0, ground=0.0, white=None, rough=(0.85, 0.95)):
        """Videodagi qatlamlar: katta kir (Color Burn), oqib tushgan iz, yer sachrashi, oq tuz,
        roughness mask. col_in — rang soketi. Natija Base Color ga ulanadi."""
        X = -1300; Y = base_y; L = self.L
        n1 = self.noise(X - 400, Y, scale, 2.5, 0.5, 'Katta kir dog\'lari')
        r1 = self.ramp(X - 200, Y, 0.48, 0.78, 'Mask kontrasti')
        L.new(n1.outputs['Fac'], r1.inputs['Fac'])
        mask = r1.outputs['Color']; nodes = [n1, r1]
        if height is not None:                        # Color Burn: mask ustida balandlik (choklarga)
            hr = self.ramp(X - 200, Y - 260, 0.0, 1.0, 'Balandlik (teskari = choklarga)', (1, 1, 1), (0.3, 0.3, 0.3))
            L.new(height, hr.inputs['Fac'])
            burn = self.mix('BURN', X, Y - 100, 'Color Burn', 0.55)
            L.new(mask, burn.inputs['A']); L.new(hr.outputs['Color'], burn.inputs['B'])
            mask = burn.outputs['Result']; nodes += [hr, burn]
        amt = self.math('MULTIPLY', X + 200, Y, b=dirt_amt, label='Kir kuchi')
        L.new(mask, amt.inputs[0]); nodes.append(amt)
        if streak:                                    # yomg'ir izlari: vertikal cho'zilgan noise
            ns = self.noise(X - 400, Y - 550, 1.0, 3, 0.5, 'Oqib tushgan izlar', stretch=(9.0, 9.0, 0.35))
            rs = self.ramp(X - 200, Y - 550, 0.55, 0.72)
            L.new(ns.outputs['Fac'], rs.inputs['Fac'])
            sa = self.math('MULTIPLY', X, Y - 550, b=streak); L.new(rs.outputs['Color'], sa.inputs[0])
            ad = self.math('ADD', X + 200, Y - 300, label='+ izlar'); ad.use_clamp = True
            L.new(amt.outputs[0], ad.inputs[0]); L.new(sa.outputs[0], ad.inputs[1])
            amt = ad; nodes += [ns, rs, sa, ad]
        if ground:                                    # pastki 1.2 m — tuproq sachrashi
            gr, gd = self.ground_mask(X - 200, Y - 800, 0.15, 1.4)
            ng = self.noise(X - 400, Y - 1000, 3.0, 4, 0.6, 'Sachrash shovqini')
            gm = self.mix('MULTIPLY', X, Y - 850, 'mask x shovqin', 1.0)
            L.new(gr.outputs['Color'], gm.inputs['A']); L.new(ng.outputs['Fac'], gm.inputs['B'])
            gs = self.math('MULTIPLY', X + 200, Y - 850, b=ground); L.new(gm.outputs['Result'], gs.inputs[0])
            ad = self.math('ADD', X + 400, Y - 400, label='+ sachrash'); ad.use_clamp = True
            L.new(amt.outputs[0], ad.inputs[0]); L.new(gs.outputs[0], ad.inputs[1])
            amt = ad; nodes += [gr, gd, ng, gm, gs, ad]
        dm = self.mix('MULTIPLY', 100, Y + 300, 'Kir (Multiply)', b=dirt_col)
        L.new(col_in, dm.inputs['A']); L.new(amt.outputs[0], dm.inputs['Factor'])
        last = dm; nodes.append(dm)
        if white:                                     # oq tuz — Screen
            nw = self.noise(X - 400, Y - 1250, white[0], 4, 0.6, 'Oq tuz dog\'lari')
            rw = self.ramp(X - 200, Y - 1250, 0.6, 0.76)
            L.new(nw.outputs['Fac'], rw.inputs['Fac'])
            sc = self.mix('SCREEN', 300, Y + 300, 'Oq tuz (Screen)', b=white[1])
            L.new(last.outputs['Result'], sc.inputs['A']); L.new(rw.outputs['Color'], sc.inputs['Factor'])
            last = sc; nodes += [nw, rw, sc]
        L.new(last.outputs['Result'], self.b.inputs['Base Color'])
        rm = self.mix('MIX', 300, Y - 200, 'Kir -> roughness', b=(rough[1],) * 3)
        rm.inputs['A'].default_value = (rough[0],) * 3 + (1,)
        L.new(amt.outputs[0], rm.inputs['Factor']); L.new(rm.outputs['Result'], self.b.inputs['Roughness'])
        nodes.append(rm)
        self.frame('kir, iz, sachrash, roughness', nodes, (0.18, 0.18, 0.18))
        return amt


def done(m):
    if 'GURU_done' in m: return True
    m['GURU_done'] = 1; return False


# ---------------------------------------------------------------- 1) Tashqi suvoq (sariq-krem bo'yoq)
def devor():
    g = G('M_Maktab_Devor')
    if done(g.m): return
    L = g.L
    # suvoq donadorligi (mayda) + mala izlari (katta) — rang va bump
    n_f = g.noise(-2300, 300, 40.0, 5, 0.7, 'Suvoq donasi')
    n_t = g.noise(-2300, 50, 2.2, 4, 0.55, 'Mala izlari', stretch=(1.0, 1.0, 3.0))
    base = g.ramp(-2050, 50, 0.3, 0.7, 'Bo\'yoq notekisligi', (0.76, 0.64, 0.45), (0.86, 0.76, 0.58))
    L.new(n_t.outputs['Fac'], base.inputs['Fac'])
    fm = g.mix('MULTIPLY', -1800, 200, 'Dona soyasi', 0.08)
    L.new(base.outputs['Color'], fm.inputs['A']); L.new(n_f.outputs['Fac'], fm.inputs['B'])
    # qavatlararo gorizontal belbog' (plita sathida och rangli tasma) — dunyo Z bo'yicha
    zr = g.math('MODULO', -2300, -250, label='Qavat ichidagi balandlik')
    sh = g.math('SUBTRACT', -2450, -250, b=0.6); L.new(g.z, sh.inputs[0]); L.new(sh.outputs[0], zr.inputs[0])
    zr.inputs[1].default_value = 3.6
    band = g.ramp(-2100, -250, 0.0, 0.0, 'Belbog\' mask', (1, 1, 1), (0, 0, 0), const=True)
    e = band.color_ramp.elements; e[0].position = 0.0; e[1].position = 0.32 / 3.6
    dv = g.math('DIVIDE', -2200, -400, b=3.6); L.new(zr.outputs[0], dv.inputs[0]); L.new(dv.outputs[0], band.inputs['Fac'])
    bm = g.mix('MIX', -1550, 200, 'Oq belbog\'', b=(0.90, 0.88, 0.83))
    L.new(fm.outputs['Result'], bm.inputs['A']); L.new(band.outputs['Color'], bm.inputs['Factor'])
    hv = g.hsv(-1350, 200, 0.5, 0.9, 1.0, 'Umumiy ton (HSV)')
    L.new(bm.outputs['Result'], hv.inputs['Color'])
    g.frame('suvoq va bo\'yoq', [n_f, n_t, base, fm, zr, sh, band, dv, bm, hv], (0.35, 0.3, 0.18))
    amt = g.dirt_layers(hv.outputs['Color'], -700, (0.52, 0.47, 0.41), 0.7, 0.3,
                        streak=0.6, ground=0.7, white=(0.9, (0.05, 0.05, 0.045)), rough=(0.88, 0.97))
    # bump: suvoq donasi + mala izi (Subtract — kir joylarida ko'chgan bo'yoq)
    h = g.mix('MIX', 100, -1500, 'Balandlik', 0.3)
    L.new(n_f.outputs['Fac'], h.inputs['A']); L.new(n_t.outputs['Fac'], h.inputs['B'])
    s = g.mix('SUBTRACT', 300, -1500, 'Ko\'chgan bo\'yoq', 0.25)
    L.new(h.outputs['Result'], s.inputs['A']); L.new(amt.outputs[0], s.inputs['B'])
    g.bump(s.outputs['Result'], 0.12, 0.005)


# ---------------------------------------------------------------- 2) Pilyastr / ustun / soyabon (oq suvoq)
def ustun():
    g = G('M_Maktab_Ustun')
    if done(g.m): return
    n_f = g.noise(-2300, 300, 35.0, 5, 0.7, 'Suvoq donasi')
    c = g.ramp(-2050, 300, 0.3, 0.75, 'Oq bo\'yoq', (0.84, 0.83, 0.79), (0.93, 0.92, 0.88))
    g.L.new(n_f.outputs['Fac'], c.inputs['Fac'])
    g.frame('oq suvoq', [n_f, c])
    g.dirt_layers(c.outputs['Color'], -700, (0.58, 0.55, 0.50), 0.5, 0.4, streak=0.5, ground=0.8,
                  rough=(0.8, 0.95))
    g.bump(n_f.outputs['Fac'], 0.08, 0.005)


# ---------------------------------------------------------------- 3) Cokol: kulrang granit plitalar 60x30
def cokol():
    g = G('M_Maktab_Cokol')
    if done(g.m): return
    L = g.L
    br = g.brick(-2300, 300, 0.60, 0.30, 0.008, 'Granit plita 60x30', (0.30, 0.29, 0.28), (0.40, 0.38, 0.36),
                 (0.16, 0.15, 0.14), 0.5, 0.0)
    gr = g.ramp(-2050, 50, 0.0, 0.9, 'Chok kontrasti')
    L.new(br.outputs['Fac'], gr.inputs['Fac'])
    sp = g.noise(-2300, -200, 90.0, 3, 0.7, 'Granit donasi')
    sm = g.mix('OVERLAY', -1800, 300, 'Granit donasi', 0.35)
    L.new(br.outputs['Color'], sm.inputs['A']); L.new(sp.outputs['Fac'], sm.inputs['B'])
    g.frame('granit plita', [br, gr, sp, sm], (0.25, 0.25, 0.25))
    amt = g.dirt_layers(sm.outputs['Result'], -700, (0.55, 0.50, 0.42), 0.8, 0.5,
                        height=gr.outputs['Color'], ground=1.0, white=(2.0, (0.12, 0.12, 0.11)), rough=(0.45, 0.9))
    inv = g.math('SUBTRACT', 150, -1700, a=1.0); L.new(gr.outputs['Color'], inv.inputs[1])
    g.bump(inv.outputs[0], 0.5, 0.01)


# ---------------------------------------------------------------- 4) Plita (beton)
def beton(name, c0, c1, scale_dirt=0.5, amt=0.6):
    g = G(name)
    if done(g.m): return
    n1 = g.noise(-2300, 300, 6.0, 5, 0.65, 'Beton dog\'lari')
    n2 = g.noise(-2300, 50, 60.0, 3, 0.7, 'Beton g\'ovaklari')
    c = g.ramp(-2050, 300, 0.35, 0.7, 'Beton rangi', c0, c1)
    g.L.new(n1.outputs['Fac'], c.inputs['Fac'])
    p = g.ramp(-2050, 50, 0.72, 0.78, 'G\'ovak mask', (1, 1, 1), (0.6, 0.6, 0.6))
    g.L.new(n2.outputs['Fac'], p.inputs['Fac'])
    mm = g.mix('MULTIPLY', -1800, 300, 'G\'ovaklar', 1.0)
    g.L.new(c.outputs['Color'], mm.inputs['A']); g.L.new(p.outputs['Color'], mm.inputs['B'])
    g.frame('beton', [n1, n2, c, p, mm])
    g.dirt_layers(mm.outputs['Result'], -700, (0.5, 0.48, 0.45), amt, scale_dirt, streak=0.3, rough=(0.85, 0.95))
    g.bump(p.outputs['Color'], 0.3, 0.01)


# ---------------------------------------------------------------- 5) Ichki devor: ikki rangli bo'yoq (panel)
def ichki():
    g = G('M_Maktab_IchkiDevor')
    if done(g.m): return
    L = g.L
    # sovet maktabidagidek: pastki 1.5 m yashil-zangori moyli bo'yoq, yuqorisi oq ohak
    zr = g.math('MODULO', -2300, 0, b=3.6, label='Qavat ichidagi balandlik')
    sh = g.math('SUBTRACT', -2450, 0, b=0.6); L.new(g.z, sh.inputs[0]); L.new(sh.outputs[0], zr.inputs[0])
    dv = g.math('DIVIDE', -2150, 0, b=3.6); L.new(zr.outputs[0], dv.inputs[0])
    pr = g.ramp(-2000, 0, 1.5 / 3.6, 1.52 / 3.6, 'Panel chizig\'i 1.5 m', (1, 1, 1), (0, 0, 0), const=True)
    L.new(dv.outputs[0], pr.inputs['Fac'])
    n = g.noise(-2300, 300, 8.0, 4, 0.6, 'Bo\'yoq notekisligi')
    top = g.ramp(-2050, 300, 0.3, 0.7, 'Ohak', (0.86, 0.86, 0.83), (0.93, 0.93, 0.90))
    L.new(n.outputs['Fac'], top.inputs['Fac'])
    pm = g.mix('MIX', -1700, 300, 'Moyli bo\'yoq panel', b=(0.42, 0.58, 0.55))
    L.new(top.outputs['Color'], pm.inputs['A']); L.new(pr.outputs['Color'], pm.inputs['Factor'])
    g.frame('ikki rangli devor', [zr, sh, dv, pr, n, top, pm], (0.2, 0.32, 0.3))
    g.dirt_layers(pm.outputs['Result'], -700, (0.7, 0.68, 0.64), 0.35, 0.8, rough=(0.6, 0.9))


# ---------------------------------------------------------------- 6) Romlar (oq plastik), shisha
def rom():
    g = G('M_Maktab_Rom')
    if done(g.m): return
    c = g.hsv(-1700, 300, 0.5, 1.0, 1.0, 'Oq plastik')
    c.inputs['Color'].default_value = (0.92, 0.92, 0.90, 1)
    g.dirt_layers(c.outputs['Color'], -700, (0.62, 0.60, 0.56), 0.5, 1.2, streak=0.4, rough=(0.35, 0.8))


def oyna():
    g = G('M_Maktab_Oyna')
    if done(g.m): return
    b = g.b
    b.inputs['Metallic'].default_value = 0.0
    b.inputs['Specular IOR Level'].default_value = 0.8 if 'Specular IOR Level' in b.inputs else 0.5
    n = g.noise(-2300, 300, 1.5, 3, 0.5, 'Oyna aksi farqi')
    c = g.ramp(-2050, 300, 0.3, 0.7, 'To\'q shisha', (0.035, 0.045, 0.05), (0.06, 0.075, 0.085))
    g.L.new(n.outputs['Fac'], c.inputs['Fac'])
    g.frame('shisha', [n, c], (0.15, 0.25, 0.3))
    g.dirt_layers(c.outputs['Color'], -700, (0.75, 0.73, 0.70), 0.0, 1.5,
                  white=(3.0, (0.03, 0.03, 0.03)), rough=(0.03, 0.15))


# ---------------------------------------------------------------- 7) Tom: bitum rulon (1 m tasmalar)
def tom():
    g = G('M_Maktab_Tom')
    if done(g.m): return
    L = g.L
    br = g.brick(-2300, 300, 8.0, 1.0, 0.02, 'Rulon tasmalar 1 m', (0.19, 0.19, 0.20), (0.23, 0.23, 0.24),
                 (0.12, 0.12, 0.12), 0.5)
    n = g.noise(-2300, 50, 50.0, 3, 0.7, 'Sepilgan qum')
    sm = g.mix('OVERLAY', -1800, 300, 'Qum donasi', 0.4)
    L.new(br.outputs['Color'], sm.inputs['A']); L.new(n.outputs['Fac'], sm.inputs['B'])
    g.frame('bitum rulon', [br, n, sm], (0.2, 0.2, 0.2))
    g.dirt_layers(sm.outputs['Result'], -700, (0.7, 0.7, 0.7), 0.4, 0.25,
                  white=(0.6, (0.10, 0.10, 0.10)), rough=(0.85, 0.95))
    g.bump(br.outputs['Fac'], 0.4, 0.01)


# ---------------------------------------------------------------- 8) Zinapoya: mozaik beton (terrazzo)
def zina():
    g = G('M_Maktab_Zina')
    if done(g.m): return
    n = g.noise(-2300, 300, 70.0, 2, 0.5, 'Mozaik toshchalar')
    c = g.ramp(-2050, 300, 0.45, 0.6, 'Terrazzo', (0.52, 0.50, 0.47), (0.70, 0.68, 0.64))
    g.L.new(n.outputs['Fac'], c.inputs['Fac'])
    g.frame('terrazzo', [n, c])
    g.dirt_layers(c.outputs['Color'], -700, (0.55, 0.52, 0.48), 0.5, 0.6, rough=(0.4, 0.8))


# ---------------------------------------------------------------- 9) Hovli: beton plitka 40x40, yer: o't
def hovli():
    g = G('M_Maktab_Hovli')
    if done(g.m): return
    L = g.L
    br = g.brick(-2300, 300, 0.40, 0.40, 0.01, 'Plitka 40x40', (0.50, 0.49, 0.47), (0.58, 0.56, 0.53),
                 (0.30, 0.29, 0.27), 0.0)
    gr = g.ramp(-2050, 50, 0.0, 0.9, 'Chok kontrasti')
    L.new(br.outputs['Fac'], gr.inputs['Fac'])
    g.frame('hovli plitkasi', [br, gr])
    amt = g.dirt_layers(br.outputs['Color'], -700, (0.45, 0.43, 0.38), 0.7, 0.15,
                        height=gr.outputs['Color'], rough=(0.85, 0.95))
    inv = g.math('SUBTRACT', 150, -1700, a=1.0); L.new(gr.outputs['Color'], inv.inputs[1])
    g.bump(inv.outputs[0], 0.4, 0.01)


def yer():
    g = G('M_Maktab_Yer')
    if done(g.m): return
    n1 = g.noise(-2300, 300, 0.15, 5, 0.6, 'O\'t dog\'lari')
    n2 = g.noise(-2300, 50, 25.0, 4, 0.7, 'O\'t donasi')
    c = g.ramp(-2050, 300, 0.4, 0.65, 'Yashil / sarg\'aygan', (0.18, 0.26, 0.10), (0.34, 0.36, 0.18))
    g.L.new(n1.outputs['Fac'], c.inputs['Fac'])
    m = g.mix('MULTIPLY', -1800, 300, 'Dona', 0.35)
    g.L.new(c.outputs['Color'], m.inputs['A']); g.L.new(n2.outputs['Fac'], m.inputs['B'])
    g.frame('o\'t', [n1, n2, c, m], (0.2, 0.3, 0.15))
    g.dirt_layers(m.outputs['Result'], -700, (0.55, 0.45, 0.33), 0.6, 0.2, rough=(0.95, 1.0))


devor(); ustun(); cokol(); ichki(); rom(); oyna(); tom(); zina(); hovli(); yer()
beton('M_Maktab_Plita', (0.50, 0.49, 0.46), (0.62, 0.61, 0.58))

# ---------------------------------------------------------------- saqlash / render
sc = bpy.context.scene
if MODE == 'save':
    bpy.ops.wm.save_mainfile()
    print('SAQLANDI', bpy.data.filepath)
else:
    os.makedirs(OUT, exist_ok=True)
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cams = {'Kamera_Old': 'tekstura_old.png', 'Kamera_Hovli': 'tekstura_hovli.png'}
    # yaqin kamera: kirish va fasad detallari
    c = bpy.data.objects.new('Kamera_Yaqin', bpy.data.cameras.new('Kamera_Yaqin')); sc.collection.objects.link(c)
    c.location = (30, 14, 3.0); d = mathutils.Vector((44, -1, 6.0)) - c.location
    c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 28
    cams['Kamera_Yaqin'] = 'tekstura_yaqin.png'
    for cn, fn in cams.items():
        sc.camera = bpy.data.objects[cn]
        sc.render.filepath = os.path.join(OUT, fn)
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
