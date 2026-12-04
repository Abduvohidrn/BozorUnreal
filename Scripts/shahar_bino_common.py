"""Shahar binolari uchun umumiy Blender yordamchilari (Blender 5.2, fon rejimida).

Binolar shu modul bilan bmesh orqali "qutilar"dan yig'iladi, teksturalar numpy bilan yasaladi
(tayl qilinadigan, 512 px - telefonga ham yengil), UV dunyo o'lchamida (metr) proyeksiya qilinadi:
shuning uchun tekstura hamma devorda bir xil zichlikda turadi.
O'lchamlar metrda, Z yuqoriga, bino old tomoni -Y ga qaragan, pivot - tagining markazi.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

TEX = 512
rng = np.random.default_rng(7)


# ---------------- sahna ----------------
def tozala():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


# ---------------- teksturalar (tayl qilinadigan) ----------------
def _shovqin(n=TEX, oktava=5, kuch=1.0):
    """Tayl qilinadigan shovqin: butun chastotali sinuslar yig'indisi, 0..1"""
    y, x = np.mgrid[0:n, 0:n] / n
    s = np.zeros((n, n))
    for o in range(oktava):
        for _ in range(4):
            fx, fy = rng.integers(1, 2 + 3 * 2 ** o, 2)
            ph = rng.random() * 2 * np.pi
            s += np.sin(2 * np.pi * (fx * x + fy * y) + ph) / (1.6 ** o)
    s = (s - s.min()) / (s.max() - s.min())
    return 0.5 + (s - 0.5) * kuch


def _rgb(c, maska):
    return np.stack([c[i] * maska for i in range(3)], -1)


def tekstura(nom, tur, papka):
    """tur: suvoq, gisht, shifer, kafel, tanga, beton, deraza, deraza_eski -> PNG yo'li"""
    n = TEX
    y, x = np.mgrid[0:n, 0:n] / n
    sh = _shovqin()
    if tur == "suvoq":       # oq-sarg'ish suvoq, dog'lar bilan
        img = _rgb((0.87, 0.82, 0.71), 0.88 + 0.12 * sh)
    elif tur == "beton":
        img = _rgb((0.62, 0.61, 0.58), 0.8 + 0.2 * sh)
    elif tur == "gisht":     # pishiq g'isht: 1 m da 12 qator (7 sm g'isht + chok), 4 ta g'isht eniga, yarim surilgan
        qator = 12
        r = np.floor(y * qator)
        u = (x * 4 + 0.5 * (r % 2)) % 1.0
        v = (y * qator) % 1.0
        chok = (v < 0.17) | (u < 0.03)
        brick_id = r * 97.0 + np.floor((x * 4 + 0.5 * (r % 2)) % 4)
        tasodif = (np.sin(brick_id * 12.9898) * 43758.5453) % 1.0   # har g'ishtga o'z toni
        ton = 0.82 + 0.16 * tasodif + 0.06 * sh
        img = _rgb((0.70, 0.57, 0.42), ton)
        img[chok] = img[chok] * 0.72 + np.array([0.12, 0.11, 0.09])
    elif tur == "shifer":    # to'lqinli shifer: nishab bo'ylab 8 to'lqin
        t = 0.78 + 0.22 * np.sin(2 * np.pi * x * 8) + 0.08 * sh
        img = _rgb((0.58, 0.58, 0.55), t)
    elif tur == "kafel":     # fasad plitkasi: 1 m da 8x8, oq choklar
        u = (x * 8) % 1.0
        v = (y * 8) % 1.0
        chok = (u < 0.07) | (v < 0.07)
        tile = (np.floor(x * 8) * 5 + np.floor(y * 8) * 3) % 7
        img = _rgb((1, 1, 1), 0.9 + 0.03 * np.sin(tile * 1.7) + 0.05 * sh)
        img[chok] = 0.97
    elif tur == "tanga":     # gumbazning kumushrang tunuka "tangachalari"
        q = 6
        r = np.floor(y * q)
        u = (x * q + 0.5 * (r % 2)) % 1.0
        v = (y * q) % 1.0
        d = np.sqrt((u - 0.5) ** 2 + (v * 1.0) ** 2)
        chiziq = np.abs(d - 0.55) < 0.05
        ton = 0.75 + 0.25 * (1 - v) + 0.05 * sh
        img = _rgb((0.80, 0.82, 0.84), ton)
        img[chiziq] *= 0.6
    elif tur in ("deraza", "deraza_eski"):   # bitta deraza: rom + 2/3 oyna, 0..1 UV
        rom_c = (0.93, 0.93, 0.9) if tur == "deraza" else (0.82, 0.86, 0.80)
        img = _rgb((0.16, 0.20, 0.24), 0.8 + 0.4 * (1 - y) + 0.08 * sh)  # oyna: osmon aksi
        rom = (x < 0.06) | (x > 0.94) | (y < 0.06) | (y > 0.94) | (np.abs(x - 0.5) < 0.03)
        if tur == "deraza":
            rom |= (np.abs(y - 0.72) < 0.025) & (x > 0.5)
        else:
            rom |= np.abs(y - 0.68) < 0.025
        img[rom] = rom_c
    else:
        raise ValueError(tur)
    img = np.clip(img, 0, 1)
    rgba = np.concatenate([img, np.ones((n, n, 1))], -1).astype(np.float32)
    im = bpy.data.images.new(nom, n, n, alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    os.makedirs(papka, exist_ok=True)
    yol = os.path.join(papka, nom + ".png")
    im.filepath_raw = yol
    im.file_format = 'PNG'
    im.save()
    return im


def material(nom, rang=(0.8, 0.8, 0.8), tex=None, gadir=0.85, metall=0.0):
    """tex - bpy image; rang - uni bo'yaydigan (ko'paytiriladigan) rang"""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = gadir
    b.inputs["Metallic"].default_value = metall
    if tex is None:
        b.inputs["Base Color"].default_value = (*rang, 1)
    else:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = tex
        if tuple(rang) == (1, 1, 1):
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        else:
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = 'RGBA'
            mx.blend_type = 'MULTIPLY'
            mx.inputs["Factor"].default_value = 1.0
            nt.links.new(t.outputs["Color"], mx.inputs["A"])
            mx.inputs["B"].default_value = (*rang, 1)
            nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    m.diffuse_color = (*rang, 1)
    return m


# ---------------- geometriya ----------------
class Quruvchi:
    """bmesh ga material indeksli shakllar qo'shadi. UV keyin dunyo-proyeksiya bilan beriladi,
    'uv01' belgilangan yuzlar (derazalar) esa 0..1 to'liq UV oladi."""

    def __init__(self, nom):
        self.nom = nom
        self.bm = bmesh.new()
        self.mats = []
        self.uv01 = set()

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _yuz(self, pts, m, uv01=False):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mi(m)
        if uv01:
            self.uv01.add(f)
        return f

    def quti(self, a, b, m, tagsiz=True, tepasiz=False):
        """a, b - qarama-qarshi burchaklar"""
        x0, y0, z0 = a
        x1, y1, z1 = b
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if not tepasiz:
            f.append((4, 5, 6, 7))
        if not tagsiz:
            f.append((3, 2, 1, 0))
        vs = [self.bm.verts.new(p) for p in v]
        for idx in f:
            ff = self.bm.faces.new([vs[i] for i in idx])
            ff.material_index = self.mi(m)

    def tekis(self, pts, m, uv01=False):
        return self._yuz(pts, m, uv01)

    def deraza(self, markaz_x, z0, en, boy, y, m, tomon=-1, o_q="x"):
        """devor yuzidan biroz oldinda turgan teksturali deraza (2 uchburchak).
        o_q='x': devor X bo'ylab (old/orqa), tomon -1 old (-Y), +1 orqa. o_q='y': yon devor."""
        h = en / 2
        if o_q == "x":
            if tomon < 0:
                pts = [(markaz_x - h, y, z0), (markaz_x + h, y, z0), (markaz_x + h, y, z0 + boy), (markaz_x - h, y, z0 + boy)]
            else:
                pts = [(markaz_x + h, y, z0), (markaz_x - h, y, z0), (markaz_x - h, y, z0 + boy), (markaz_x + h, y, z0 + boy)]
        else:   # markaz_x bu yerda Y markazi, y - devorning X koordinatasi
            if tomon > 0:
                pts = [(y, markaz_x - h, z0), (y, markaz_x + h, z0), (y, markaz_x + h, z0 + boy), (y, markaz_x - h, z0 + boy)]
            else:
                pts = [(y, markaz_x + h, z0), (y, markaz_x - h, z0), (y, markaz_x - h, z0 + boy), (y, markaz_x + h, z0 + boy)]
        return self._yuz(pts, m, uv01=True)

    def silindr(self, markaz, r0, r1, z0, z1, m, seg=12, tepasiz=False):
        cx, cy = markaz
        pas = [self.bm.verts.new((cx + r0 * math.cos(2 * math.pi * i / seg), cy + r0 * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        yuq = [self.bm.verts.new((cx + r1 * math.cos(2 * math.pi * i / seg), cy + r1 * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
        k = self.mi(m)
        for i in range(seg):
            j = (i + 1) % seg
            self.bm.faces.new([pas[i], pas[j], yuq[j], yuq[i]]).material_index = k
        if not tepasiz:
            self.bm.faces.new(yuq).material_index = k

    def aylanma(self, markaz, profil, m, seg=16, tepa_nuqta=True):
        """profil: [(radius, z), ...] pastdan yuqoriga; oxirgisi r=0 bo'lsa uchi bitta nuqta"""
        cx, cy = markaz
        k = self.mi(m)
        halqa_old = None
        uch = None
        for r, z in profil:
            if r <= 1e-4:
                uch = self.bm.verts.new((cx, cy, z))
                if halqa_old:
                    for i in range(seg):
                        self.bm.faces.new([halqa_old[i], halqa_old[(i + 1) % seg], uch]).material_index = k
                continue
            halqa = [self.bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
            if halqa_old:
                for i in range(seg):
                    j = (i + 1) % seg
                    self.bm.faces.new([halqa_old[i], halqa_old[j], halqa[j], halqa[i]]).material_index = k
            halqa_old = halqa

    def obyekt(self, kolleksiya=None, tayl=None):
        """bmesh -> mesh obyekt; UV: dunyo-proyeksiya (tayl[material_nomi] metr), derazalar 0..1"""
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        uv = bm.loops.layers.uv.new("UVMap")
        tayl = tayl or {}
        for f in bm.faces:
            loops = list(f.loops)
            if f in self.uv01 and len(loops) == 4:
                for l, c in zip(loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                    l[uv].uv = c
                continue
            m = self.mats[f.material_index]
            t = tayl.get(m.name, 1.0)
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            if "Shifer" in m.name and ax == 2:
                # tom: to'lqinlar nishab bo'ylab pastga yo'nalsin (u - karniz bo'ylab)
                for l in loops:
                    p = l.vert.co
                    l[uv].uv = ((p.y if abs(n.x) > abs(n.y) else p.x) / t, (p.x if abs(n.x) > abs(n.y) else p.y) / t)
                continue
            for l in loops:
                p = l.vert.co
                if ax == 2:
                    u, v = p.x, p.y
                elif ax == 0:
                    u, v = (p.y if n.x > 0 else -p.y), p.z
                else:
                    u, v = (-p.x if n.y > 0 else p.x), p.z
                l[uv].uv = (u / t, v / t)
        me = bpy.data.meshes.new(self.nom)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(self.nom, me)
        (kolleksiya or bpy.context.scene.collection).objects.link(ob)
        for p in me.polygons:
            p.use_smooth = False
        return ob


def silliq(ob, materiallar):
    """berilgan materialli yuzlarni silliq (gumbaz, minora) qiladi"""
    idx = {i for i, m in enumerate(ob.data.materials) if m.name in materiallar}
    for p in ob.data.polygons:
        p.use_smooth = p.material_index in idx


def tri_soni(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def eksport(ob, glb, blend):
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_format='GLB', export_yup=True,
                              export_apply=True, export_image_format='AUTO')


def korinish(ob, png, yon=(-1.0, -1.25, 0.55), res=900, nishon=None):
    """teksturali EEVEE render (quyosh + osmon), surat bilan solishtirish uchun"""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = res
    sc.render.resolution_y = int(res * 0.75)
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new("Osmon")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.7, 0.9, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    sc.world = w
    sun = bpy.data.objects.new("Quyosh", bpy.data.lights.new("Quyosh", 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    yer = bpy.data.objects.new("Yer", bpy.data.meshes.new("Yer"))
    yer.data.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)])
    yer.data.materials.append(material("Yer", (0.42, 0.40, 0.36)))
    sc.collection.objects.link(yer)
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector([min(v[i] for v in bb) for i in range(3)])
    mx = Vector([max(v[i] for v in bb) for i in range(3)])
    c = (mn + mx) / 2 if nishon is None else Vector(nishon)
    r = (mx - mn).length
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    cam.data.lens = 35
    cam.data.clip_end = max(1000.0, r * 5)   # katta hudud (1+ km) kamera chegarasidan chiqib ketmasin
    d = Vector(yon).normalized()
    cam.location = c + d * r * 1.15
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = png
    bpy.ops.render.render(write_still=True)
    for o in (sun, yer, cam):
        bpy.data.objects.remove(o)
