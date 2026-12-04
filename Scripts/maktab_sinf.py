# Maktab sinf xonalarini jihozlash (Fab'dan yuklangan modellar bilan).
#  - Free Classroom Sampler (AssetsFactory): parta, stul, o'qituvchi stoli, doska, kitoblar, ryukzak
#  - Principal Evil FREE (Horror School): soat, globus, kitob javoni, e'lon taxtasi (PBR teksturalar ulanadi)
# Har bir model bitta "K_*" kolleksiyaga qo'yiladi va xonalarga kolleksiya instansi (Unreal'da ISM) bo'lib tushadi.
# Ochiq Blender'da (MCP) yoki fon rejimida:  blender -b Maktab_Reja.blend --python maktab_sinf.py -- save
import bpy, os, glob, math, random, sys, mathutils

SAMPLER = r'D:\VaultCache\FabLibrary\Free_Classroom_Sampler-bde70730\blender\freeclassroomsampler_ble_extracted' \
          r'\FreeClassroomSampler-blender\blender\Free_Classroom_Sampler.blend'
HORROR = r'D:\VaultCache\FabLibrary\Principal_Evil_FREE_-_Abandoned_Horror_School_Classroom-3413925d\fbx' \
         r'\horrorschool_classroom_f_extracted\HorrorSchool_Classroom_Free_FBX'
PL, FH, WALL_H = 0.6, 3.6, 3.35
def zf(k): return PL + k * FH

sc = bpy.context.scene
root = bpy.data.collections['Maktab']

# ---------------------------------------------------------------- 1) modellarni K_* kolleksiyalarga olib kirish
S_NAMES = {'parta': 'SM_SK_Classroom_StudentDesk_clean', 'stul': 'SM_SK_Classroom_StudentChair_clean',
           'oqit_stol': 'SM_SK_Classroom_TeacherDesk_clean', 'doska': 'SM_SK_Classroom_WallBlackboard_clean',
           'kitob_uyum': 'SM_SK_Library_BookPile_clean', 'ryukzak': 'SM_SK_Supplies_BackpackClosed_clean',
           'darslik': 'SM_SK_Supplies_TextbookStack_clean', 'daftar': 'SM_SK_Supplies_NotebookOpen_clean',
           'bor': 'SM_SK_Supplies_ChalkBox_clean'}
H_NAMES = {'soat': ('SM_RSG_Clock', 'WallFixtures', 'T_RSG_Clock'),
           'globus': ('SM_RSG_Globe', 'Props', 'T_RSG_Globe'),
           'javon': ('SM_RSG_Bookshelf', 'Furniture', None),
           'elon': ('SM_RSG_CorkBoard', 'WallFixtures', 'T_RSG_CorkBoard')}


def kcol(key):
    name = 'K_' + key
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    return c


def put(key, ob):
    c = kcol(key)
    for u in list(ob.users_collection): u.objects.unlink(ob)
    c.objects.link(ob); ob.location = (0, 0, 0)


def wire(mat, prefix):
    t = {os.path.basename(p)[len(prefix) + 1:-4]: p for p in glob.glob(HORROR + rf'\*\Textures\{prefix}_*.png')}
    nt = mat.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    for k in [n for n in nt.nodes if n.type == 'TEX_IMAGE']: nt.nodes.remove(k)
    def img(key, cs, y):
        if key not in t: return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.location = (-500, y)
        n.image = bpy.data.images.load(t[key], check_existing=True); n.image.colorspace_settings.name = cs
        return n
    bc, r, m, nm = img('BC', 'sRGB', 300), img('R', 'Non-Color', 0), img('M', 'Non-Color', -300), img('N', 'Non-Color', -600)
    if bc: L.new(bc.outputs['Color'], b.inputs['Base Color'])
    if r: L.new(r.outputs['Color'], b.inputs['Roughness'])
    if m: L.new(m.outputs['Color'], b.inputs['Metallic'])
    if nm:
        nn = nt.nodes.new('ShaderNodeNormalMap'); nn.location = (-200, -600)
        L.new(nm.outputs['Color'], nn.inputs['Color']); L.new(nn.outputs['Normal'], b.inputs['Normal'])


def load_assets():
    if all(bpy.data.collections.get('K_' + k) and bpy.data.collections['K_' + k].objects
           for k in list(S_NAMES) + list(H_NAMES)):
        return
    have = {o.name for o in bpy.data.objects}
    need = [n for n in S_NAMES.values() if n not in have]
    if need:
        with bpy.data.libraries.load(SAMPLER, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n in need]
    for key, n in S_NAMES.items():
        put(key, bpy.data.objects[n])
    for key, (fn, folder, texp) in H_NAMES.items():
        c = kcol(key)
        if c.objects: continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(HORROR, folder, 'Models', fn + '.fbx'))
        for o in [o for o in bpy.data.objects if o not in before]:
            put(key, o)
            for m in o.data.materials:
                if texp: wire(m, texp)
                elif 'woodlight' in m.name: wire(m, 'T_RSG_Shared_LightWood')
                elif 'wood' in m.name: wire(m, 'T_RSG_Shared_DarkWood')


# MCP bilan sinab ko'rilgan modellar 'Mebel_Asl' da bo'lsa — qayta import qilmasdan K_* ga o'tkaziladi
asl = bpy.data.collections.get('Mebel_Asl')
if asl:
    for o in list(asl.objects):
        for key, pref in {'soat': 'C05_', 'globus': 'F08_', 'javon': 'B08_', 'elon': 'C03_'}.items():
            if o.name.startswith(pref) and not kcol(key).objects:
                put(key, o)
        for key, n in S_NAMES.items():
            if o.name == n: put(key, o)
    if not asl.objects:
        bpy.data.collections.remove(asl)
load_assets()

# soat juda katta (0.67 m) — 0.34 m ga
for o in kcol('soat').objects:
    o.scale = (0.5, 0.5, 0.5) if abs(o.scale.x - 1.0) < 1e-3 or abs(o.scale.x - 0.5) < 1e-3 else o.scale

# yig'ma parta: stol + stul (stul 180° buriladi: o'quvchi -Y tomonda, +Y ga qaraydi)
kp = bpy.data.collections.get('K_Parta_Toplam') or bpy.data.collections.new('K_Parta_Toplam')
if not kp.objects:
    d = bpy.data.objects.new('Parta_Stol', bpy.data.objects[S_NAMES['parta']].data); kp.objects.link(d)
    c = bpy.data.objects.new('Parta_Stul', bpy.data.objects[S_NAMES['stul']].data); kp.objects.link(c)
    c.location = (0, -0.44, 0); c.rotation_euler = (0, 0, math.pi)

# chiroq paneli (yorug'lik beradigan oq panel)
if 'K_Chiroq' not in bpy.data.collections:
    kc = bpy.data.collections.new('K_Chiroq')
    m = bpy.data.materials.new('M_Maktab_Chiroq')
    try: m.use_nodes = True
    except Exception: pass
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.95, 0.95, 0.95, 1)
    b.inputs['Emission Color'].default_value = (1.0, 0.97, 0.92, 1); b.inputs['Emission Strength'].default_value = 6.0
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= 1.2; v.co.y *= 0.3; v.co.z = v.co.z * 0.06 - 0.03
    me = bpy.data.meshes.new('Chiroq_Panel'); bm.to_mesh(me); bm.free(); me.materials.append(m)
    kc.objects.link(bpy.data.objects.new('Chiroq_Panel', me))

def surf_mat(name, kind):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; L = nt.links; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uv = nt.nodes.new('ShaderNodeTexCoord'); uv.location = (-1300, 0)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.location = (-1000, 300)
    nz.inputs['Scale'].default_value = 2.0; nz.inputs['Detail'].default_value = 3.0
    L.new(uv.outputs['Object'], nz.inputs['Vector'])
    if kind == 'parket':                      # taxtachalar: Brick (Scale=1, metr) + tola noise -> ramp
        br = nt.nodes.new('ShaderNodeTexBrick'); br.location = (-1000, 0); br.offset = 0.5
        br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.9
        br.inputs['Row Height'].default_value = 0.12; br.inputs['Mortar Size'].default_value = 0.003
        br.inputs['Color1'].default_value = (0.42, 0.25, 0.12, 1); br.inputs['Color2'].default_value = (0.55, 0.35, 0.18, 1)
        br.inputs['Mortar'].default_value = (0.15, 0.09, 0.05, 1)
        L.new(uv.outputs['Object'], br.inputs['Vector'])
        tola = nt.nodes.new('ShaderNodeTexNoise'); tola.location = (-1000, -300)
        mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-1150, -300); mp.inputs['Scale'].default_value = (1.5, 40.0, 1.0)
        L.new(uv.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], tola.inputs['Vector'])
        tola.inputs['Scale'].default_value = 3.0
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.location = (-700, 0)
        mx.inputs['Factor'].default_value = 0.35
        L.new(br.outputs['Color'], mx.inputs['A']); L.new(tola.outputs['Fac'], mx.inputs['B'])
        dm = nt.nodes.new('ShaderNodeMix'); dm.data_type = 'RGBA'; dm.blend_type = 'MULTIPLY'; dm.location = (-450, 0)
        rr = nt.nodes.new('ShaderNodeValToRGB'); rr.location = (-700, 300)
        rr.color_ramp.elements[0].position = 0.5; rr.color_ramp.elements[1].position = 0.75
        L.new(nz.outputs['Fac'], rr.inputs['Fac']); dm.inputs['B'].default_value = (0.6, 0.55, 0.5, 1)
        L.new(mx.outputs['Result'], dm.inputs['A']); L.new(rr.outputs['Color'], dm.inputs['Factor'])
        L.new(dm.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.35
    else:                                     # shift: oq ohak, ozgina dog'
        rr = nt.nodes.new('ShaderNodeValToRGB'); rr.location = (-700, 300)
        rr.color_ramp.elements[0].color = (0.82, 0.82, 0.80, 1); rr.color_ramp.elements[1].color = (0.92, 0.92, 0.90, 1)
        L.new(nz.outputs['Fac'], rr.inputs['Fac']); L.new(rr.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.95
    return m


def plane(col, name, x0, x1, y0, y1, z, mat, flip=False):
    me = bpy.data.meshes.new(name)
    vs = [(x0, -y0, z), (x1, -y0, z), (x1, -y1, z), (x0, -y1, z)]
    me.from_pydata(vs, [], [(0, 3, 2, 1) if not flip else (0, 1, 2, 3)])
    me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o); return o


M_PARKET, M_SHIFT = surf_mat('M_Maktab_Parket', 'parket'), surf_mat('M_Maktab_Shift', 'shift')

# ---------------------------------------------------------------- 2) xonalar ro'yxati (reja koordinatasi, ichki yuzlar)
# (x0, x1, y0, y1, doska_devori, deraza_uchi, qavatlar, nom)
ROOMS = []
for i, (a, b) in enumerate([(11.67, 20.93), (20.93, 30.2)]):
    ROOMS.append((0.2, 13.65, a + 0.1, b - 0.1, 'N', 'x0', (0, 1, 2), f'Chap_{i + 1}'))
for i, (a, b) in enumerate([(11.67, 17.25), (17.25, 22.0), (22.0, 26.0), (26.0, 30.2)]):
    ROOMS.append((68.85, 82.3, a + 0.1, b - 0.1, 'N', 'x1', (1, 2), f'Ong_{i + 1}'))
for i, (a, b) in enumerate([(5.0, 12.9), (12.9, 21.25), (21.25, 29.2), (51.7, 57.1), (57.1, 65.4), (65.4, 77.1)]):
    ROOMS.append((a + 0.1, b - 0.1, 0.2, 8.57, 'W', 'y0', (1, 2), f'Old_{i + 1}'))


def frame_of(x0, x1, y0, y1, side, win):
    """O (Blender), a — doska devori bo'ylab (deraza uchidan), n — xona ichiga; kenglik, chuqurlik."""
    if side == 'N':
        n = mathutils.Vector((0, -1, 0))
        if win == 'x0': O, a = mathutils.Vector((x0, -y0, 0)), mathutils.Vector((1, 0, 0))
        else:           O, a = mathutils.Vector((x1, -y0, 0)), mathutils.Vector((-1, 0, 0))
        return O, a, n, x1 - x0, y1 - y0
    n = mathutils.Vector((1, 0, 0))                  # 'W'
    O, a = mathutils.Vector((x0, -y0, 0)), mathutils.Vector((0, -1, 0))
    return O, a, n, y1 - y0, x1 - x0


# ---------------------------------------------------------------- 3) joylashtirish
old = bpy.data.collections.get('Sinflar')
if old:
    for ch in list(old.children):
        for o in list(ch.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(ch)
    for o in list(old.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
SIN = bpy.data.collections.new('Sinflar'); root.children.link(SIN)

rng = random.Random(7)
stats = {'xona': 0, 'parta': 0}


def inst(col, key, P, rot, z, scale=1.0, name=None):
    e = bpy.data.objects.new(name or key, None)
    e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections['K_' + key]
    e.location = (P.x, P.y, z); e.rotation_euler = (0, 0, rot); e.empty_display_size = 0.3
    if scale != 1.0: e.scale = (scale,) * 3
    col.objects.link(e); return e


for (x0, x1, y0, y1, side, win, floors, nom) in ROOMS:
    O, a, n, Wd, Dp = frame_of(x0, x1, y0, y1, side, win)
    f = -n
    r = math.atan2(-f.x, f.y)                         # obyekt +Y -> doska tomonga
    def P(u, v): return O + a * u + n * v
    for k in floors:
        z = zf(k)
        col = bpy.data.collections.new(f'Sinf_Q{k + 1}_{nom}'); SIN.children.link(col)
        stats['xona'] += 1
        plane(col, f'Pol_Q{k + 1}_{nom}', x0, x1, y0, y1, z + 0.004, M_PARKET)               # normal yuqoriga
        plane(col, f'Shift_Q{k + 1}_{nom}', x0, x1, y0, y1, z + WALL_H - 0.004, M_SHIFT, flip=True)   # normal pastga
        # doska, soat, bo'r
        inst(col, 'doska', P(Wd / 2, 0.0), r, z + 1.45)
        inst(col, 'soat', P(Wd / 2, 0.045), r, z + 2.45)
        inst(col, 'bor', P(Wd / 2 + 1.1, 0.12), r, z + 0.79)
        # o'qituvchi joyi (deraza tomonida)
        tu = 1.9 if Wd > 6 else Wd / 2
        inst(col, 'oqit_stol', P(tu, 1.25), r + math.pi, z)
        inst(col, 'stul', P(tu, 0.62), r, z)
        inst(col, 'globus', P(tu - 0.45, 1.3), r + 0.6, z + 0.75)
        inst(col, 'kitob_uyum', P(tu + 0.45, 1.25), r + 0.2, z + 0.75)
        # o'quvchi partalari: juft-juft, o'rtada yo'lak
        pitch, pair, aisle = 1.94, 1.24, 0.70
        npair = max(1, min(4, int((Wd - 1.2 + aisle) // pitch)))   # ko'pi bilan 8 o'rin qatorda
        if npair > 1:                                 # keng xonada yo'laklar kengayadi (1.1 m gacha)
            aisle = min(1.1, max(aisle, (Wd - 1.2 - npair * pair) / (npair - 1)))
        pitch = pair + aisle
        span = npair * pair + (npair - 1) * aisle
        u0 = (Wd - span) / 2 + 0.31
        nrow = max(1, min(4, int((Dp - 0.25 - 0.70 - 2.25) // 0.95) + 1))
        rstep = min(1.15, max(0.95, (Dp - 3.2) / max(1, nrow - 1)))   # chuqur xonada qatorlar oralig'i kengroq
        v, rows = 2.25, 0
        while v + 0.70 <= Dp - 0.25 and rows < nrow:
            for p in range(npair):
                for s in (0, 1):
                    u = u0 + p * pitch + s * 0.62
                    inst(col, 'Parta_Toplam', P(u, v), r, z)
                    stats['parta'] += 1
                    q = rng.random()
                    if q < 0.12:
                        inst(col, 'darslik', P(u + rng.uniform(-0.12, 0.12), v + 0.02), r + rng.uniform(-0.4, 0.4), z + 0.74)
                    elif q < 0.27:
                        inst(col, 'daftar', P(u, v - 0.03), r + rng.uniform(-0.25, 0.25), z + 0.74)
                    if rng.random() < 0.35:
                        inst(col, 'ryukzak', P(u + (0.36 if s else -0.36), v - 0.40), r + rng.uniform(-1, 1), z)
            v += rstep; rows += 1
        # orqa devor: e'lon taxtasi va kitob javoni (deraza tomondagi burchakda)
        inst(col, 'elon', P(Wd / 2, Dp - 0.03), r + math.pi, z + 1.0)
        if Dp > 4.0:
            inst(col, 'javon', P(0.85, Dp - 0.19), r + math.pi, z)
        # shift chiroqlari va xona yorug'ligi
        for cu in (Wd * 0.25, Wd * 0.5, Wd * 0.75):
            for cv in (Dp * 0.33, Dp * 0.70):
                e = inst(col, 'Chiroq', P(cu, cv), r + math.pi / 2 if side == 'N' else r, z + WALL_H - 0.03)
        lt = bpy.data.lights.new(f'Yorug_{nom}_{k}', 'AREA'); lt.shape = 'RECTANGLE'
        lt.size, lt.size_y = (Wd * 0.8, Dp * 0.8) if side == 'N' else (Dp * 0.8, Wd * 0.8)
        lt.energy = 18.0 * Wd * Dp; lt.color = (1.0, 0.96, 0.9)
        lo = bpy.data.objects.new(f'Yorug_{nom}_Q{k + 1}', lt); col.objects.link(lo)
        c = P(Wd / 2, Dp / 2); lo.location = (c.x, c.y, z + WALL_H - 0.12)

print('SINF xonalar', stats['xona'], 'parta', stats['parta'])
if '--' in sys.argv and 'save' in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.save_mainfile(); print('SAQLANDI', bpy.data.filepath)
