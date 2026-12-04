"""Mironshoh ko'chasi andozasidagi 12 × 9 m hovli uyi."""
import argparse
import math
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
        self.materiallar = []
        self.nuqtalar = {}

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
            tex.image, ortacha, normal_xarita = tekstura(self.chiqish, nom[3:], tur, rang)
            tex.extension = 'REPEAT'
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if normal_xarita is not None:
                namuna = nt.nodes.new("ShaderNodeTexImage")
                namuna.image = normal_xarita
                namuna.extension = 'REPEAT'
                normal = nt.nodes.new("ShaderNodeNormalMap")
                nt.links.new(namuna.outputs["Color"], normal.inputs["Color"])
                nt.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
            m.diffuse_color = (*ortacha, 1)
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
        for loop, coord in zip(f.loops, uv, strict=True):
            loop[self.uv].uv = coord

    def quti(self, a, b, m, tomonlar="OYXLUT"):
        """O/Y/X/L: old, o'ng, orqa, chap. U: usti, T: tagi (osma detallar)."""
        x, y, z = a
        X, Y, Z = b
        p = [(x,y,z), (X,y,z), (X,Y,z), (x,Y,z), (x,y,Z), (X,y,Z), (X,Y,Z), (x,Y,Z)]
        for nom, ix in zip("OYXLUT", ((0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7),
                                      (4,5,6,7), (3,2,1,0))):
            if nom in tomonlar:
                self.yuz([p[i] for i in ix], m)

    def fasad_nuqtalari(self, tomon, tekislik, r):
        u, z, U, Z = r
        pts = [(u,z), (U,z), (U,Z), (u,Z)]
        if tomon in ("X", "L"):
            pts = [(U,z), (u,z), (u,Z), (U,Z)]
        return [(a,tekislik,b) if tomon in ("O","X") else (tekislik,a,b) for a,b in pts]

    def fasad(self, tomon, tekislik, r, m, tasvir=False):
        """Oraliq chegaralari (u0, z0, u1, z1). Tasvirga to'liq 0..1 UV."""
        pts = self.fasad_nuqtalari(tomon, tekislik, r)
        self.yuz(pts, m, [(0,0),(1,0),(1,1),(0,1)] if tasvir else None)

    def devor(self, tomon, joy, maydon, m, bolaklar, chuqurlik=.14):
        """Rom va eshik o'yiqlari devordan bichiladi. Har rom bitta to'rtburchakda."""
        a, b, c, d = maydon
        xs = sorted({a, c, *(u for r, _, _ in bolaklar for u in (r[0], r[2]))})
        for x, X in zip(xs, xs[1:]):
            z = b
            ustun = sorted((r[1], r[3]) for r, _, _ in bolaklar if r[0] <= x and X <= r[2])
            for past, tepa in ustun:
                if past < z or tepa > d:
                    raise ValueError(f"Fasad bo'lagi kesishdi: {tomon}, {x}, {past}")
                if z < past:
                    self.fasad(tomon, joy, (x, z, X, past), m)
                z = tepa
            if z < d:
                self.fasad(tomon, joy, (x, z, X, d), m)
        for r, mat, tasvir in bolaklar:
            if mat is None:
                continue
            if not tasvir:
                self.fasad(tomon, joy, r, mat)
                continue
            ichki_joy = joy + chuqurlik if tomon in ("O","L") else joy - chuqurlik
            tashqi = self.fasad_nuqtalari(tomon, joy, r)
            ichki = self.fasad_nuqtalari(tomon, ichki_joy, r)
            for i in range(4):
                j = (i+1) % 4
                self.yuz([tashqi[i],tashqi[j],ichki[j],ichki[i]], m)
            self.fasad(tomon, ichki_joy, r, mat, True)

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
                                           export_cameras=False, export_lights=False)
        if 'FINISHED' not in holat:
            raise RuntimeError("GLB eksporti bajarilmadi")
        print(f"{self.nom}: {tris} / {self.limit} uchburchak, {len(self.materiallar)} material")


def parametrlar(papka):
    parser = argparse.ArgumentParser()
    parser.add_argument("chiqish", type=Path, nargs="?", default=Path("Assets/Shahar") / papka)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def tayl_shovqini(x, y, rng, ustun, qator):
    """Taylning qarama-qarshi chetlarini ulaydigan shovqin."""
    qiymat = rng.uniform(-1,1,(qator,ustun))
    u, v = x*ustun, y*qator
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    u, v = u-i, v-j
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    I, J = (i+1)%ustun, (j+1)%qator
    return ((1-v)*((1-u)*qiymat[j,i]+u*qiymat[j,I])
            +v*((1-u)*qiymat[J,i]+u*qiymat[J,I]))


def qatlam(rgb, rang, niqob):
    return rgb + (np.asarray(rang)-rgb)*np.clip(niqob[..., None], 0, 1)


def darz(x, y):
    """Qurigan suvoqdagi kalta, shoxlangan darzlar."""
    iz = np.zeros_like(x)
    for chiziq in ([(.68,.81),(.65,.74),(.66,.68),(.61,.62),(.60,.55)],
                   [(.66,.68),(.71,.65),(.74,.60),(.76,.59)],
                   [(.21,.44),(.18,.42),(.19,.37),(.14,.34)]):
        for (u,v),(U,V) in zip(chiziq,chiziq[1:]):
            du,dv = U-u,V-v
            yaqin = np.clip(((x-u)*du+(y-v)*dv)/(du*du+dv*dv),0,1)
            d = np.hypot(x-u-yaqin*du,y-v-yaqin*dv)
            iz = np.maximum(iz,np.exp(-(d/.0017)**2))
    return iz


def png(chiqish, nom, rgb, rang_fazosi):
    """512 px tasvirning diskdagi va .blend ichidagi nusxalarini yozadi."""
    n = rgb.shape[0]
    rgba = np.ones((n,n,4), dtype=np.float32)
    rgb = np.clip(rgb,0,1)
    rgba[:,:,:3] = rgb
    im = bpy.data.images.new(nom, n, n, alpha=False)
    im.colorspace_settings.name = rang_fazosi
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
    """Sirt dog'lari, oqim izlari va mayda nuqsonlarni o'lchamiga qarab ajratadi."""
    n = 512
    y,x = (np.indices((n,n),dtype=np.float32)+.5)/n
    rng = np.random.default_rng(702)
    bulut = tayl_shovqini(x,y,rng,4,4)
    mayda = tayl_shovqini(x,y,rng,23,19)
    don = tayl_shovqini(x,y,rng,121,109)
    oqim = .55*tayl_shovqini(x,y,rng,41,5)+.45*tayl_shovqini(x,y,rng,83,9)
    sh = .52*bulut+.31*mayda+.17*don
    balandlik = None
    if tur in ("suvoq","suvoq_nam"):
        eskirgan = np.clip((.72*bulut+.18*mayda+.10*don-.27)*4,0,1)
        pilik = np.maximum(oqim-.12,0)*(.42+.36*bulut)
        ton = .98+.18*sh-.19*pilik
        rgb = ton[...,None]*rang
        rgb = qatlam(rgb,(.54,.47,.37),eskirgan*(.40 if tur=="suvoq" else .65))
        rgb = qatlam(rgb,(.43,.40,.30),pilik*(.50 if tur=="suvoq" else .81))
        if tur == "suvoq":
            iz = darz(x,y)
            rgb = qatlam(rgb,(.29,.28,.24),iz*(.33+.13*mayda))
            balandlik = .0016*mayda+.0007*don-.0032*eskirgan-.001*iz
    elif tur in ("beton","oq"):
        kovak = np.clip((don-.53)*2.1,0,1)
        dog = np.clip((.64*bulut+.36*mayda-.27)*2.9,0,1)
        ton = .95+.19*sh-.25*kovak-(.24 if tur=="beton" else .14)*dog
        rgb = ton[...,None]*rang
    elif tur == "shifer":
        to_lqin = np.cos(math.tau*8*x)
        chok = np.minimum((y*2)%1,(-y*2)%1)
        tutash = np.exp(-chok*58)
        tun = np.clip((bulut+.55*mayda-.32)*1.2,0,1)
        ton = .99+.12*to_lqin+.16*sh-.22*tutash
        rgb = qatlam(ton[...,None]*rang,(.31,.33,.26),tun*.53)
        balandlik = .0064*to_lqin-.0031*tutash+.00063*don
    elif tur == "deraza":
        # Sovuq osmon aksi, oynaning ichida esa xira parda va quyuq xona.
        parda = (x>.53)&(y<.72)&(abs(x-.81-.04*y)<.125)
        ton = .54+.56*y+.16*bulut+.11*np.sin(math.tau*(x*.6+y*.32))
        rgb = ton[...,None]*rang
        parda_toni = (.59+.10*np.cos(math.tau*26*x))*(.61+.39*y)
        rgb = qatlam(rgb,parda_toni[...,None]*np.array((.53,.49,.40)),.63*parda)
        masofa = np.minimum.reduce([x,1-x,y,1-y,abs(x-.49)*1.9,abs(y-.72)*2])
        rgb = qatlam(rgb,(.083,.082,.075),1.0*(masofa<.047))
        rom = masofa<.033
        uvoq = np.maximum(don+.24*mayda-.35,0)*.40
        rom_toni = (.93+.11*sh-uvoq)[...,None]*np.array((.79,.77,.68))
        rgb = qatlam(rgb,rom_toni,1.0*rom)
        qirra = (masofa>.024)&(masofa<.031)
        rgb = qatlam(rgb,(.91,.87,.76),.38*qirra)
    elif tur == "yogoch":
        taxta = np.floor(x*8).astype(int)
        tola = .61*tayl_shovqini(x,y,rng,93,5)+.39*oqim
        ton = .88+rng.random(8)[taxta]*.18+.22*tola+.12*sh
        ton -= .40*((x*8)%1<.052)
        rgb = qatlam(ton[...,None]*rang,(.49,.42,.34),.26*np.maximum(bulut,0))
    elif tur in ("kok_temir","sariq_temir"):
        # Bo'yoq ostida qoraygan temir, zang va po'st tashlagan mayda chetlar.
        zang = np.clip((.58*bulut+.33*mayda+.30*oqim-.38)*5,0,1)
        tirnalgan = np.clip((.64*oqim+.36*don-.53)*5,0,1)
        ton = .95+.16*sh-.10*np.maximum(oqim,0)
        rgb = qatlam(ton[...,None]*rang,(.34,.22,.16),.76*zang)
        rgb = qatlam(rgb,(.46,.39,.29),.49*tirnalgan)
    else:
        raise ValueError(tur)
    base = png(chiqish,nom,rgb,'sRGB')
    normal = None
    if balandlik is not None:
        dx = -.5*n*(np.roll(balandlik,-1,axis=1)-np.roll(balandlik,1,axis=1))
        dy = -.5*n*(np.roll(balandlik,-1,axis=0)-np.roll(balandlik,1,axis=0))
        normal_xyz = np.stack((dx,dy,np.ones_like(dx)),axis=2)
        normal_xyz /= np.linalg.norm(normal_xyz,axis=2,keepdims=True)
        normal = png(chiqish,f"{nom}_Normal",normal_xyz*.5+.5,'Non-Color')
    return base, np.clip(rgb,0,1).mean(axis=(0,1)), normal

def qur():
    a = parametrlar("HovliUy")
    q = Bino("SM_HovliUy", 1500, a.chiqish)
    suvoq = q.mat("Suvoq", (.77,.72,.60), "suvoq", 2.8, gadir=.9)
    beton = q.mat("Beton", (.49,.46,.40), "beton", 1.5, gadir=.91)
    shifer = q.mat("Shifer", (.42,.43,.42), "shifer", 1.2, gadir=.87)
    deraza = q.mat("Deraza", (.29,.35,.35), "deraza", gadir=.40)
    oq = q.mat("Karniz", (.85,.82,.72), "oq", 1.4, gadir=.79)
    temir = q.mat("Panjara", (.055,.059,.056), gadir=.55, metall=.25)
    kok = q.mat("Darvoza", (.18,.40,.47), "kok_temir", 1.7, gadir=.62, metall=.11)
    yogoch = q.mat("Eshik", (.39,.27,.17), "yogoch", gadir=.84)
    sariq = q.mat("GazQuvur", (.82,.61,.15), "sariq_temir", .62, gadir=.51)
    nam = q.mat("SuvoqNam", (.65,.61,.51), "suvoq_nam", 2.8, gadir=.93)

    # Asosiy bino tagining markazi koordinata boshida.
    q.quti((-6,-4.5,0), (6,4.5,.5), beton, "OXL")
    q.fasad("Y",6,(-4.18,0,4.5,.5),beton)
    # Notekis iz devorning o'zida bichiladi, ustma-ust yuza qo'shilmaydi.
    def etak(tomon, joy, chegara):
        for (u,z),(U,Z) in zip(chegara,chegara[1:]):
            for sirt, kesim in ((nam,[(u,.5),(U,.5),(U,Z),(u,z)]),
                                (suvoq,[(u,z),(U,Z),(U,.96),(u,.96)])):
                if tomon in ("X","L"):
                    kesim.reverse()
                pts = [(a,joy,b) if tomon in ("O","X") else (joy,a,b) for a,b in kesim]
                q.yuz(pts,sirt)

    etak("O",-4.5,[(-6,.78),(-5.34,.79),(-4.91,.68),(-3.67,.64),(-2.24,.81),
                   (-1.35,.72),(-.49,.84),(.66,.75),(1.35,.66),(2.9,.69),(3.77,.75),(6,.83)])
    etak("Y",6,[(-4.18,.83),(-2.76,.76),(-1.41,.87),(.19,.72),(1.5,.64),(3.01,.81),(4.5,.70)])
    etak("L",-6,[(-4.5,.78),(-3.08,.68),(-1.01,.77),(.24,.69),(2.61,.72),(4.5,.69)])
    etak("X",4.5,[(-6,.69),(-4.67,.71),(-3.83,.81),(-2.38,.72),(-.54,.68)])
    etak("X",4.5,[(.54,.66),(1.94,.74),(2.64,.69),(3.62,.77),(4.5,.81),(6,.70)])
    old = []
    for x in (-4.25,-1.55,1.55,4.25):
        old.append(((x-.55,1.22,x+.55,2.74),deraza,True))
        q.quti((x-.67,-4.67,1.12),(x+.67,-4.5,1.22),oq,"OYLUT")
        # Ikkita qiya, qalin bezak tomoni va karniz ostidagi gorizontal qolip.
        q.quti((x-.67,-4.58,2.83),(x+.67,-4.5,2.91),oq,"OYLUT")
        chet = [(x-.67,2.92),(x-.52,2.92),(x,3.19),
                (x+.52,2.92),(x+.67,2.92),(x,3.28)]
        for i,j,k,l in ((0,1,2,5),(2,3,4,5)):
            q.yuz([(chet[n][0],-4.59,chet[n][1]) for n in (i,j,k,l)],oq)
        for (u,z),(U,Z) in zip(chet,chet[1:]+chet[:1]):
            q.yuz([(u,-4.59,z),(u,-4.5,z),(U,-4.5,Z),(U,-4.59,Z)],oq)
        for dx in (-.39,-.26,-.13,0,.13,.26,.39):
            q.quti((x+dx-.008,-4.615,1.22),(x+dx+.008,-4.597,2.75),temir,"OYLU")
        for z in (1.57,2.38):
            q.quti((x-.56,-4.641,z-.01),(x+.56,-4.611,z+.01),temir,"OYLUT")
    yon = [((y-.57,1.22,y+.57,2.74),deraza,True) for y in (-1.85,1.9)]
    orqa = [((x-.63,1.22,x+.63,2.74),deraza,True) for x in (-3.5,3.45)]
    orqa.append(((-.54,.5,.54,2.68),yogoch,True))
    q.devor("O",-4.5,(-6,.96,6,3.4),suvoq,old)
    q.devor("Y",6,(-4.5,.96,4.5,3.4),suvoq,[((-4.5,.96,-4.18,2.73),None,False),*yon])
    q.devor("L",-6,(-4.5,.96,4.5,3.4),suvoq,[])
    q.devor("X",4.5,(-6,.5,6,3.4),suvoq,[
        ((-6,.5,-.54,.96),None,False),((.54,.5,6,.96),None,False),*orqa])
    q.quti((-.83,4.5,0),(.83,5.63,.5),beton,"YXLU")
    q.quti((-1.08,4.5,2.85),(1.08,5.7,2.98),oq,"YXLUT")
    q.quti((.29,4.36,1.35),(.35,4.39,1.55),temir,"YXLUT")
    q.quti((.19,4.385,1.435),(.335,4.425,1.468),temir,"OYXLUT")

    # Karnizning pastida faqat chiqib turgan tasma bor.
    q.quti((-6.08,-4.58,3.4),(6.08,4.58,3.58),oq,"OYXL")
    def tasma(X,Y,x,y,past,ichki,m):
        tashqi = [(-X,-Y,past),(X,-Y,past),(X,Y,past),(-X,Y,past)]
        ich = [(-x,-y,ichki),(x,-y,ichki),(x,y,ichki),(-x,y,ichki)]
        for i in range(4):
            j = (i+1) % 4
            q.yuz([tashqi[j],tashqi[i],ich[i],ich[j]],m)
    tasma(6.08,4.58,6,4.5,3.4,3.4,oq)
    tasma(6.39,4.89,6.08,4.58,3.58,3.58,oq)
    tasma(6.45,4.95,6.39,4.89,3.525,3.58,shifer)

    # U o'qi karnizga parallel. V o'qi nishab bo'ylab haqiqiy masofada.
    X,Y,R,Z,H = 6.45,4.95,1.5,3.58,2.0
    p0,p1,p2,p3 = (-X,-Y,Z),(X,-Y,Z),(X,Y,Z),(-X,Y,Z)
    r0,r1 = (-R,0,Z+H),(R,0,Z+H)
    peshtoq = [p0,p1,p2,p3]
    for a,b in zip(peshtoq,peshtoq[1:]+peshtoq[:1]):
        q.yuz([(a[0],a[1],Z-.055),(b[0],b[1],Z-.055),b,a],shifer)
    q.yuz([p0,p1,r1,r0],shifer)
    q.yuz([p1,p2,r1],shifer)
    q.yuz([p3,p0,r0],shifer)

    # Mo'ri tagida shifer kesiladi. Mo'ri devorlari nishabdan boshlanadi.
    mx,MX,my,MY = 2.05,2.65,1.55,2.15
    def tom(x,y):
        return (x,y,Z+H*(1-y/Y))
    def chegara(y):
        return R+(X-R)*y/Y
    q.yuz([tom(-chegara(my),my),tom(mx,my),tom(mx,MY),tom(-chegara(MY),MY)],shifer)
    q.yuz([tom(MX,my),tom(chegara(my),my),tom(chegara(MY),MY),tom(MX,MY)],shifer)
    q.yuz([r0,r1,tom(chegara(my),my),tom(-chegara(my),my)],shifer)
    q.yuz([tom(-chegara(MY),MY),tom(chegara(MY),MY),p2,p3],shifer)
    for j in (-1,1):
        past = [(-R+.018,j*.11,Z+H-.046),(R-.018,j*.11,Z+H-.046)]
        olcham = [*past,(R-.018,0,Z+H+.07),(-R+.018,0,Z+H+.07)]
        q.yuz(olcham if j < 0 else olcham[::-1],shifer)
    for xx in (-R+.018,R-.018):
        chet = [(xx,-.11,Z+H-.046),(xx,0,Z+H+.07),(xx,.11,Z+H-.046)]
        q.yuz(chet if xx < 0 else chet[::-1],shifer)
    t = 5.65
    for u,v in zip([(mx,my),(MX,my),(MX,MY),(mx,MY)],[(MX,my),(MX,MY),(mx,MY),(mx,my)]):
        q.yuz([tom(*u),tom(*v),(*v,t),(*u,t)],suvoq)
    q.quti((mx-.055,my-.055,t),(MX+.055,MY+.055,t+.13),beton,"OYXLU")
    for x,y,X,Y in ((mx-.055,my-.055,MX+.055,my),(mx-.055,MY,MX+.055,MY+.055),
                      (mx-.055,my,mx,MY),(MX,my,MX+.055,MY)):
        q.yuz([(x,y,t),(x,Y,t),(X,Y,t),(X,y,t)],beton)

    # 6 m devorda haqiqiy o'yiq va ikki mustaqil tavaqa.
    q.quti((6,-4.5,0),(7.13,-4.18,2.62),suvoq,"OYX")
    q.quti((10.87,-4.5,0),(12,-4.18,2.62),suvoq,"OYXL")
    q.quti((7.13,-4.5,2.44),(10.87,-4.18,2.62),suvoq,"OXT")
    q.quti((6,-4.5,2.62),(12,-4.18,2.73),oq,"OYXU")
    for l,r in ((7.15,8.985),(9.015,10.85)):
        q.quti((l,-4.51,.055),(r,-4.43,2.421),kok,"OYXLUT")
        for z in (.76,1.57):
            q.quti((l,-4.535,z),(r,-4.51,z+.055),kok,"OYLUT")
    for x in (8.83,9.11):
        q.quti((x,-4.555,1.106),(x+.068,-4.51,1.29),temir,"OYLUT")
        q.quti((x+.014,-4.575,1.136),(x+.056,-4.555,1.257),kok,"OYLUT")
    for l,r in ((7.13,7.15),(10.85,10.87)):
        for z in (.53,1.94):
            q.quti((l,-4.49,z),(r,-4.44,z+.09),temir,"OXUT")
    for x in (-5.85,-2.85,.15,3.15,6.15,9.15):
        q.quti((x-.029,-4.70,2.891),(x+.029,-4.5,2.925),temir,"OYLTU")
        if x > 6:
            q.quti((x-.022,-4.54,2.73),(x+.022,-4.505,2.893),temir,"OYL")

    # Quvur: tirsakda kesimi buriladi, uchi yopiladi.
    yol = [(-6,2.95),(11.68,2.95),(11.84,2.81),(11.84,1.75)]
    halqalar = []
    for (x,z), (dx,dz) in zip(yol,[(1,0),(.94,-.35),(.35,-.94),(0,-1)]):
        halqalar.append([(x-dz*.044*math.sin(i*math.tau/8),
                           -4.694+.044*math.cos(i*math.tau/8),
                           z+dx*.044*math.sin(i*math.tau/8)) for i in range(8)])
    masofa = 0
    for k,(a,b) in enumerate(zip(halqalar,halqalar[1:])):
        keyingi = masofa + math.dist(yol[k],yol[k+1]) / sariq[1]
        for i in range(8):
            j = (i+1)%8
            u,v = i/8,(i+1)/8
            q.yuz([a[i],a[j],b[j],b[i]],sariq,
                  [(masofa,u),(masofa,v),(keyingi,v),(keyingi,u)],silliq=True)
        masofa = keyingi
    for qopqoq in (halqalar[0][::-1],halqalar[-1]):
        for i in range(1,len(qopqoq)-1):
            q.yuz([qopqoq[0],qopqoq[i],qopqoq[i+1]],sariq)
    q.quti((11.81,-4.69,1.79),(11.87,-4.5,1.83),temir,"OYLUT")
    q.saqla()


if __name__ == "__main__":
    qur()
