"""Chilonzor-19 andozasidagi 24 × 12 m, 9 qavatli panel seksiya."""
import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector


class Bino:
    """Tashqi yuzalardan bitta mesh yig'adi. Koordinatalar metrda."""

    def __init__(self, nom, limit, chiqish, pivot=(0, 0, 0)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.system = 'METRIC'
        self.nom, self.limit, self.chiqish = nom, limit, chiqish.resolve()
        self.pivot = Vector(pivot)
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.rang = self.bm.loops.layers.float_color.new("FasadRangi")
        self.materiallar = []
        self.nuqtalar = {}
        self.normal_xaritasi = {}
        self.boyoq = (1.0, 1.0, 1.0)

    def mat(self, qism, rang, tur=None, tayl=1.0, gadir=0.82, metall=0.0):
        nom = f"MI_{self.nom[3:]}_{qism}"
        m = bpy.data.materials.new(nom)
        m.use_backface_culling = True
        m.diffuse_color = (*rang, 1)
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*rang, 1)
        bsdf.inputs["Roughness"].default_value = gadir
        bsdf.inputs["Metallic"].default_value = metall
        if tur:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image, ortacha, sirt = tekstura(self.chiqish, nom[3:], tur, rang)
            tex.extension = 'REPEAT'
            rang_atr = nt.nodes.new("ShaderNodeVertexColor")
            rang_atr.layer_name = "FasadRangi"
            kopaytir = nt.nodes.new("ShaderNodeMix")
            kopaytir.data_type = 'RGBA'
            kopaytir.blend_type = 'MULTIPLY'
            kopaytir.inputs[0].default_value = 1.0
            nt.links.new(tex.outputs["Color"], kopaytir.inputs[6])
            nt.links.new(rang_atr.outputs["Color"], kopaytir.inputs[7])
            nt.links.new(kopaytir.outputs[2], bsdf.inputs["Base Color"])
            m.diffuse_color = (*ortacha, 1)
            if sirt is not None:
                if tur not in self.normal_xaritasi:
                    du = (np.roll(sirt, -1, axis=1) - np.roll(sirt, 1, axis=1)) * 5
                    dv = (np.roll(sirt, -1, axis=0) - np.roll(sirt, 1, axis=0)) * 5
                    normal = np.stack((-du, -dv, np.ones_like(du)), axis=-1)
                    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
                    self.normal_xaritasi[tur] = png(self.chiqish, f"Panel9_{tur.title()}Normal",
                                                    normal * .5 + .5, chiziqli=True)
                pbr = nt.nodes.new("ShaderNodeTexImage")
                pbr.image = self.normal_xaritasi[tur]
                normal_map = nt.nodes.new("ShaderNodeNormalMap")
                nt.links.new(pbr.outputs["Color"], normal_map.inputs["Color"])
                nt.links.new(normal_map.outputs["Normal"], bsdf.inputs["Normal"])
        self.materiallar.append(m)
        return len(self.materiallar) - 1, tayl

    def yuz(self, pts, mat, uv=None, silliq=False):
        verts = []
        for p in pts:
            kalit = tuple(round(k, 6) for k in p)
            if kalit not in self.nuqtalar:
                self.nuqtalar[kalit] = self.bm.verts.new(Vector(p) - self.pivot)
            verts.append(self.nuqtalar[kalit])
        f = self.bm.faces.new(verts)
        f.material_index, tayl = mat
        f.smooth = silliq
        if uv is None:
            f.normal_update()
            n = f.normal
            if abs(n.z) > 0.999:
                uv = [(x / tayl, y / tayl) for x, y, _ in pts]
            else:
                # Devorning gorizontal o'qi va yuzaga parallel tik o'q.
                u = Vector((-n.y, n.x, 0)).normalized()
                v = n.cross(u).normalized()
                uv = [(u.dot(Vector(p)) / tayl, v.dot(Vector(p)) / tayl) for p in pts]
        for loop, coord, (_, _, z) in zip(f.loops, uv, pts, strict=True):
            loop[self.uv].uv = coord
            # Yerga yaqin qoplama namlik va chang sabab pastidan to'qroq.
            namlik = .76 + .24 * min(max(z, 0.0) / 1.6, 1.0)
            loop[self.rang] = (*(v * namlik for v in self.boyoq), 1.0)

    def quti(self, a, b, m, tomonlar="OYXLUT"):
        """O/Y/X/L: old, o'ng, orqa, chap. U: usti, T: tagi (osma detallar)."""
        x, y, z = a
        X, Y, Z = b
        p = [(x,y,z), (X,y,z), (X,Y,z), (x,Y,z), (x,y,Z), (X,y,Z), (X,Y,Z), (x,Y,Z)]
        for nom, ix in zip("OYXLUT", ((0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7),
                                      (4,5,6,7), (3,2,1,0))):
            if nom in tomonlar:
                self.yuz([p[i] for i in ix], m)

    @staticmethod
    def fasad_nuqtalari(tomon, tekislik, r):
        """Oraliq chegaralari (u0, z0, u1, z1). Tasvirga to'liq 0..1 UV."""
        u, z, U, Z = r
        pts = [(u,z), (U,z), (U,Z), (u,Z)]
        if tomon in ("X", "L"):
            pts = [(U,z), (u,z), (u,Z), (U,Z)]
        return [(a,tekislik,b) if tomon in ("O","X") else (tekislik,a,b) for a,b in pts]

    def fasad(self, tomon, tekislik, r, m, tasvir=False):
        self.yuz(self.fasad_nuqtalari(tomon, tekislik, r), m,
                 [(0,0),(1,0),(1,1),(0,1)] if tasvir else None)

    def chuqur(self, tomon, joy, r, m, qirra, masofa):
        """Devordan rom tekisligigacha to'rtta qirra, rom va oyna bitta yuzda."""
        ichki = joy + masofa * (1 if tomon in ("O", "L") else -1)
        old = self.fasad_nuqtalari(tomon, joy, r)
        ich = self.fasad_nuqtalari(tomon, ichki, r)
        for i in range(4):
            j = (i + 1) % 4
            self.yuz([old[i], old[j], ich[j], ich[i]], qirra)
        self.fasad(tomon, ichki, r, m, True)

    def devor(self, tomon, joy, maydon, m, bolaklar, qirra):
        """Bo'sh devor tasmalarini ikkala yo'nalishda bichib, ixchamini oladi."""
        rects = [r for r, _, _ in bolaklar]
        gorizontal = devor_tasmalari(maydon, rects)
        a, b, c, d = maydon
        tik = devor_tasmalari((b, a, d, c), [(z, x, Z, X) for x, z, X, Z in rects])
        if len(tik) < len(gorizontal):
            gorizontal = [(z, x, Z, X) for x, z, X, Z in tik]
        for r in gorizontal:
            self.fasad(tomon, joy, r, m)
        for r, mat, tasvir in bolaklar:
            if mat is None:
                continue
            if tasvir:
                self.chuqur(tomon, joy, r, mat, qirra, .115)
            else:
                self.fasad(tomon, joy, r, mat)

    def saqla(self):
        self.bm.normal_update()
        nomlar = set()
        for f in self.bm.faces:
            assert f.calc_area() > 1e-9, "Yuza maydoni nol"
            nom = tuple(sorted(tuple(v.co) for v in f.verts))
            assert nom not in nomlar, "Takrorlangan yuza"
            nomlar.add(nom)
        mesh = bpy.data.meshes.new(self.nom)
        self.bm.to_mesh(mesh)
        self.bm.free()
        assert not mesh.validate(), "Mesh tekshiruvda o'zgardi"
        for m in self.materiallar:
            mesh.materials.append(m)
        ob = bpy.data.objects.new(self.nom, mesh)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        if tris > self.limit or len(self.materiallar) > 10:
            raise ValueError(f"{self.nom}: {tris} uchburchak, {len(self.materiallar)} material")
        self.chiqish.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.chiqish / f"{self.nom}.blend"),
                                    relative_remap=False)
        holat = bpy.ops.export_scene.gltf(filepath=str(self.chiqish / f"{self.nom}.glb"),
                                           use_selection=True, export_format='GLB',
                                           export_image_format='AUTO', export_yup=True,
                                           export_vertex_color='MATERIAL',
                                           export_cameras=False, export_lights=False)
        if 'FINISHED' not in holat:
            raise RuntimeError("GLB eksporti bajarilmadi")
        print(f"{self.nom}: {tris} / {self.limit} uchburchak, {len(self.materiallar)} material")


def devor_tasmalari(maydon, rects):
    a, b, c, d = maydon
    xs = sorted({a, c, *(u for r in rects for u in (r[0], r[2]))})
    if xs[0] != a or xs[-1] != c:
        raise ValueError("Fasad bo'lagi devordan chiqib ketgan")
    tasmalar = []
    ochiq = {}
    for x, X in zip(xs, xs[1:]):
        past = b
        yangi = {}
        bands = sorted((p, t) for l, p, r, t in rects if l <= x and X <= r)
        for p, t in [*bands, (d, d)]:
            if p < past or t > d:
                raise ValueError("Fasad bo'laklari kesishdi")
            if past < p:
                key = (past, p)
                yangi[key] = ochiq.pop(key, x)
            past = t
        tasmalar.extend((l, lo, x, hi) for (lo, hi), l in ochiq.items())
        ochiq = yangi
    tasmalar.extend((l, lo, c, hi) for (lo, hi), l in ochiq.items())
    return tasmalar


def parametrlar(papka, yonlar=False):
    parser = argparse.ArgumentParser()
    parser.add_argument("chiqish", type=Path, nargs="?", default=Path("Assets/Shahar") / papka)
    if yonlar:
        parser.add_argument("--chap-ochiq", action="store_true", help="-X tomoni qo'shni seksiyaga tutashadi")
        parser.add_argument("--ong-ochiq", action="store_true", help="+X tomoni qo'shni seksiyaga tutashadi")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def png(chiqish, nom, rgb, chiziqli=False):
    n = rgb.shape[0]
    rgba = np.ones((n,n,4), dtype=np.float32)
    rgba[:,:,:3] = np.clip(rgb, 0, 1)
    im = bpy.data.images.new(nom, n, n, alpha=False)
    if chiziqli:
        im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(rgba.ravel())
    papka = chiqish / "Teksturalar"
    papka.mkdir(parents=True, exist_ok=True)
    im.filepath_raw = str(papka / f"T_{nom}.png")
    im.file_format = 'PNG'
    im.save()
    im.pack()
    im.filepath = f"//Teksturalar/T_{nom}.png"
    return im


def tekstura(chiqish, nom, tur, rang):
    """Grunt, suv izi va g'adir sirtning 512×512 davriy xaritalari."""
    n = 512
    y, x = (np.indices((n,n), dtype=np.float32) + .5) / n
    rng = np.random.default_rng(702)

    def shovqin(nx, ny):
        q = rng.uniform(-1, 1, (ny, nx))
        u, v = x * nx, y * ny
        i, j = u.astype(int), v.astype(int)
        u, v = u-i, v-j
        u, v = u*u*(3-2*u), v*v*(3-2*v)
        I, J = (i+1)%nx, (j+1)%ny
        return (1-v)*((1-u)*q[j,i]+u*q[j,I]) + v*((1-u)*q[J,i]+u*q[J,I])

    yirik = shovqin(5, 4)
    orta = shovqin(17, 19)
    dona = shovqin(123, 121)
    oqim = np.clip((shovqin(39, 3) + .30 * yirik - .12) * .74, 0, 1)
    dog = np.clip((yirik + .45 * orta - .25) * .52, 0, 1)
    kukun = rng.uniform(-.022, .022, x.shape)
    rang = np.array(rang)
    sirt = None

    if tur == "kafel":
        ustun, qator = (x * 14).astype(int), (y * 14).astype(int)
        u, v = x * 14 % 1, y * 14 % 1
        qirra = np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        yuz = np.clip((qirra-.024) / .09 + .13 * orta, 0, 1)
        ranglar = rng.uniform(-.065, .057, (14,14))[qator,ustun]
        ton = .98 + ranglar + .048 * dona + kukun - .20 * oqim - .17 * dog
        rgb = rang * ton[...,None]
        xira = (rang * .53 + np.array((.16,.145,.127))) * (1+.19 * dona-.15 * oqim)[...,None]
        rgb = rgb*yuz[...,None]+xira*(1-yuz[...,None])
        sirt = .13*yuz + .019 * dona + .014*orta
    elif tur == "beton":
        kavak = dona < -.67
        ton = .97 + .13*yirik + .10*orta + .095*dona + kukun - .16*oqim
        ton -= .19*kavak + .11*dog
        rgb = rang * ton[...,None]
        sirt = .036*dona + .032*orta - .029*kavak
    elif tur == "boyoq":
        u = abs((x * 3 + .5) % 1 - .5)
        chok = np.clip((.025-u)*76, 0, 1)
        qavat = np.clip((dona + .4 * orta + .52 * yirik - .71)*3.5, 0, 1)
        ton = 1 + .15*yirik + .07*dona - .26*oqim - .12*dog
        rgb = rang*ton[...,None]
        rgb = rgb*(1-qavat[...,None]*.46) + np.array((.39,.35,.32))*qavat[...,None]*.46
        rgb *= 1 - .36*chok[...,None]
        sirt = .031*dona - .068*chok - .025*qavat
    elif tur in ("deraza", "lodjiya"):
        panellar = 4 if tur == "lodjiya" else 2
        u = (x*panellar) % 1
        parda = (.055*np.sin(u*math.tau*5 + orta) + .10)*np.clip((.39-u)*24,0,1)
        shift = np.take((.94, .73, 1.12, .82), np.minimum((x*panellar).astype(int), 3))
        osmon = .59 + .52*y + .13*shovqin(3,6)
        rgb = rang * (osmon*shift + .09*oqim + .34*parda)[...,None]
        rgb += np.array((.095,.063,.035))*parda[...,None]
        chegara = np.minimum(np.minimum(x,1-x),np.minimum(y,1-y))
        rom = (chegara < .039) | (np.abs(u-.002) < .034) | (u>.969)
        if tur == "deraza":
            rom |= (abs(y-.30) < .015) & (x>.50)
        taxta = np.array((.68,.655,.59))*(.88+.13*orta + .13*dona-.24*oqim)[...,None]
        rgb[rom] = taxta[rom]
        qistirma = (chegara > .039) & (chegara < .049)
        rgb[qistirma] *= .57
    elif tur == "yogoch":
        # Podyezdning bo'yalgan temiri: ichki panellar, tirnalish va tutqich.
        yon = np.minimum(x, 1-x)
        panel = (yon > .10) & (y > .13) & (y < .82)
        pas = np.clip((.32-y)*2.2,0,.48)
        rgb = rang * (1+.20*orta+.16*dona-.24*oqim-.18*panel)[...,None]
        rgb += np.array((.11,.064,.031))*(pas*dog)[...,None]
        rgb[(abs(x-.79)<.022)&(abs(y-.49)<.055)] = (.39,.36,.30)
    elif tur == "panjara":
        # Old qopqoqda panel choki va radial ventilyator.
        r = np.hypot((x-.43)*1.1, (y-.49)*.84)
        burchak = np.arctan2(y-.49,x-.43)
        yiv = (np.sin(2*math.pi*r*58)<.12) | (np.sin(burchak*12)>.93)
        soya = np.where(r<.30,np.where(yiv,.66,.25),1)
        soya = np.where(r<.055,.70,soya)
        rgb = rang * (soya*(.94+.07*dona-.29*oqim))[...,None]
    else:
        raise ValueError(tur)

    rgb = np.clip(rgb, 0, 1)
    return png(chiqish, nom, rgb), rgb.mean(axis=(0,1)), sirt

def qur():
    a = parametrlar("Panel9", yonlar=True)
    q = Bino("SM_Panel9", 5000, a.chiqish)
    oq = q.mat("KafelOq", (.68,.65,.59), "kafel", 1.75)
    moviy = q.mat("KafelMoviy", (.30,.44,.43), "kafel", 1.75)
    beton = q.mat("Beton", (.46,.445,.415), "beton", 1.5)
    deraza = q.mat("Deraza", (.28,.30,.335), "deraza", gadir=.39)
    oyna = q.mat("LodjiyaOyna", (.30,.32,.355), "lodjiya", gadir=.38)
    pushti = q.mat("Lodjiya", (.66,.40,.385), "boyoq", 1.45)
    eshik = q.mat("Eshik", (.28,.34,.32), "yogoch")
    kond = q.mat("Konditsioner", (.69,.67,.61), "panjara", gadir=.68)
    kuzov = q.mat("KonditsionerYon", (.48,.45,.39))
    chok = q.mat("Chok", (.090,.078,.067))
    chap, ong = not a.chap_ochiq, not a.ong_ochiq
    yonlar = ("L" if chap else "") + ("Y" if ong else "")
    H, S, T = 2.8, .9, 26.1
    q.quti((-12,-6,0),(12,6,S),beton,yonlar)
    for t, p in (("O", -6), ("X", 6)):
        shamollatish = [((x-.19,.43,x+.19,.65),chok,False)
                         for x in (-10,-6,-2,2,6,10) if t == "O" or abs(x) != 2]
        q.devor(t,p,(-12,0,12,S),beton,shamollatish,beton)

    # Konditsionerlar uchun oldindan 30 ta takrorlanmas joy tanlanadi.
    rng = random.Random(19)
    joylar = [(t,i,k) for t in ("O","X") for i in range(6) for k in range(9)
              if (t == "O" and i not in (1,4)) or (t == "X" and (i not in (2,3) or k > 0))]
    kondlar = {(t,i,k): rng.choice((-1,1)) for t,i,k in rng.sample(joylar,30)}
    patina = random.Random(912)

    for i in range(6):
        l = -12+4*i
        c = l+2
        for t,p in (("O",-6),("X",6)):
            q.fasad(t,p,(l,S,l+.026,T),chok)
        for k in range(9):
            z = S+k*H
            yuq = T if k == 8 else S+(k+1)*H
            for t,p in (("O",-6),("X",6)):
                ton = patina.uniform(.75,1.0)
                q.boyoq = (ton,ton*patina.uniform(.96,1.0),ton*patina.uniform(.91,1.0))
                q.fasad(t,p,(l+.026,z,l+.30,yuq-.038),moviy)
                q.fasad(t,p,(l+3.70,z,l+4,yuq-.038),moviy)
                b = []
                if t == "O" and i in (1,4):
                    # Sirt o'yiqlari plita va tokchada tabiiy soya chizig'ini hosil qiladi.
                    x,X,y = c-1.55,c+1.55,-7.2
                    y_oyna = y+.115
                    q.quti((x,y,z),(X,-6,z+.12),beton,"OYLT" if k == 0 else "OYL")
                    if k > 0:
                        q.yuz([(x,y_oyna,z),(X,y_oyna,z),(X,y,z),(x,y,z)],beton)
                    q.quti((x,y,z+.12),(X,-6,z+1.22),pushti,"OYL")
                    q.yuz([(x,y,z+1.22),(X,y,z+1.22),(X,y_oyna,z+1.22),(x,y_oyna,z+1.22)],beton)
                    # Yon romlar ham old romning ichki chizig'idan boshlanadi.
                    q.fasad("O",y_oyna,(x,z+1.22,X,yuq),oyna,True)
                    q.fasad("L",x,(y_oyna,z+1.22,-6,yuq),oyna,True)
                    q.fasad("Y",X,(y_oyna,z+1.22,-6,yuq),oyna,True)
                    if k == 8:
                        q.quti((x,y,yuq),(X,-6,yuq+.14),beton,"OYLU")
                        q.yuz([(x,y_oyna,yuq),(X,y_oyna,yuq),(X,y,yuq),(x,y,yuq)],beton)
                elif t == "O":
                    b.append(((c-.74,z+.86,c+.74,z+2.31),deraza,True))
                elif i in (2,3):
                    if k == 0:
                        b.append(((c-.67,z,c+.67,z+2.09),eshik,True))
                    else:
                        b.append(((c-.47,z+1.51,c+.47,z+2.56),deraza,True))
                else:
                    b += [((c-1.31,z+.86,c-.11,z+2.31),deraza,True),
                          ((c+.63,z+.86,c+1.33,z+2.31),deraza,True)]
                if (t,i,k) in kondlar:
                    x = c + 1.14*kondlar[t,i,k]
                    r = (x-.36,z+.24,x+.36,z+.79)
                    b.append((r,None,False))
                    yo = -.32 if t == "O" else .32
                    q.quti((r[0],min(p,p+yo),r[1]),(r[2],max(p,p+yo),r[3]),kuzov,"YLUT")
                    q.fasad(t,p+yo,r,kond,True)
                # Quyma panel choklari aniq chegaralangan.
                if t == "O" and i in (1,4):
                    for x,X in ((l+.30,c-1.55),(c+1.55,l+3.70)):
                        q.fasad(t,p,(x,z,X,yuq-.038),oq)
                    q.fasad(t,p,(l+.026,yuq-.038,c-1.55,yuq),chok)
                    q.fasad(t,p,(c+1.55,yuq-.038,l+4,yuq),chok)
                else:
                    q.devor(t,p,(l+.30,z,l+3.70,yuq-.038),oq,b,beton)
                    q.fasad(t,p,(l+.026,yuq-.038,l+4,yuq),chok)

    # Yon devor qoplamalari aynan X=±12 da: bo'rtib chiqadigan detal yo'q.
    for t,p,bor in (("L",-12,chap),("Y",12,ong)):
        if bor:
            for k in range(9):
                z = S+k*H
                yuq = T if k == 8 else S+(k+1)*H
                ton = patina.uniform(.76,1.0)
                q.boyoq = (ton,ton*.98,ton*.94)
                b = [((-.6,z+.88,.6,z+2.32),deraza,True)]
                b += [((v-.70,z+.66,v+.70,z+2.06),moviy,False)
                      for j,v in enumerate((-4.25,-2.25,2.25,4.25)) if (j+k)%2 == 0]
                for v in (-4, -2, 2, 4):
                    if all(not (r[0] < v+.02 and r[2] > v-.02) for r, _, _ in b):
                        b.append(((v-.019,z,v+.019,yuq-.038),chok,False))
                q.devor(t,p,(-6,z,6,yuq-.038),oq,b,beton)
                q.fasad(t,p,(-6,yuq-.038,6,yuq),chok)

    q.boyoq = (.91,.88,.84)
    # Tom tekisligi va lift xonasi ostida poligon qoldirilmaydi.
    for x,y,X,Y in ((-11.82,-5.82,11.82,-1.95),(-11.82,1.95,11.82,5.82),
                     (-11.82,-1.95,-2.65,1.95),(2.65,-1.95,11.82,1.95)):
        q.yuz([(x,y,T),(X,y,T),(X,Y,T),(x,Y,T)],beton)
    for y,Y,t,i,ich in ((-6,-5.82,"O","X",-5.82),(5.82,6,"X","O",5.82)):
        q.quti((-12,y,T),(12,Y,T+.6),oq,t+"U"+yonlar)
        q.fasad(i,ich,(-11.82 if chap else -12,T,11.82 if ong else 12,T+.6),oq)
    if chap:
        q.quti((-12,-5.82,T),(-11.82,5.82,T+.6),oq,"YLU")
    if ong:
        q.quti((11.82,-5.82,T),(12,5.82,T+.6),oq,"YLU")
    # Yon devor ochiq bo'lsa, tom ham shu chekkagacha yetadi.
    for ber,x,X in ((not chap,-12,-11.82),(not ong,11.82,12)):
        if ber:
            q.yuz([(x,-5.82,T),(X,-5.82,T),(X,5.82,T),(x,5.82,T)],beton)
    q.quti((-2.65,-1.95,T),(2.65,1.95,T+2.25),beton,"OYXL")
    q.quti((-2.71,-2.01,T+2.25),(2.71,2.01,T+2.37),oq,"OYXLU")

    # Orqadagi ruxlangan suv quvuri devordan chiqmaydigan uchi bilan boshlanadi.
    for x in (-11.3, 11.3):
        halqalar = []
        for y,z in ((6.025,.20),(6.11,.39),(6.11,T-.32),(6.045,T+.03)):
            halqalar.append([(x+.045*math.cos(i*math.tau/6),y+.045*math.sin(i*math.tau/6),z)
                             for i in range(6)])
        for quyi, yuqori in zip(halqalar, halqalar[1:]):
            for i in range(6):
                j = (i+1)%6
                q.yuz([quyi[i],quyi[j],yuqori[j],yuqori[i]],kuzov)
        q.yuz(halqalar[-1],kuzov)
        for z in (1.16,7,13,19,25):
            q.quti((x-.075,6,z),(x+.075,6.083,z+.028),kuzov,"YXLUT")

    # Orqa podyezdlar. Har zina pog'onasining faqat ochiq yuzi chiziladi.
    for c in (-2,2):
        x,X = c-1.08,c+1.08
        q.quti((x,6,3.29),(X,7.62,3.46),beton,"YXLUT")
        p = [(6,0),(8.31,0),(8.31,.18),(8.01,.18),(8.01,.36),(7.71,.36),
             (7.71,.54),(7.41,.54),(7.41,.72),(7.08,.72),(7.08,.90),(6,.90)]
        q.yuz([(X,y,z) for y,z in p],beton)
        q.yuz([(x,y,z) for y,z in reversed(p)],beton)
        for (y,z),(Y,Z) in zip(p[1:],p[2:]):
            q.yuz([(x,y,z),(x,Y,Z),(X,Y,Z),(X,y,z)],beton)
    q.saqla()


if __name__ == "__main__":
    qur()
