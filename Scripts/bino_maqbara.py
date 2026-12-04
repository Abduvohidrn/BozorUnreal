"""Toshkentdagi Cho'pon ota maqbarasining yengil o'yin modeli."""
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
        self.patina = self.bm.loops.layers.float_color.new("Patina")
        self.materiallar = []
        self.patina_materiallar = set()
        self.teksturalar = {}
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
            ranglar, meyor, relef = tekstura(tur, rang, gadir, metall)
            tex.image = png(self.chiqish, nom[3:], ranglar)
            tex.extension = 'REPEAT'
            rang_uchi = tex.outputs["Color"]
            if tur in {"gisht", "naqsh", "beton"}:
                self.patina_materiallar.add(len(self.materiallar))
                patina = nt.nodes.new("ShaderNodeVertexColor")
                patina.layer_name = "Patina"
                kopaytir = nt.nodes.new("ShaderNodeMix")
                kopaytir.data_type = 'RGBA'
                kopaytir.blend_type = 'MULTIPLY'
                kopaytir.inputs[0].default_value = 1
                nt.links.new(rang_uchi, kopaytir.inputs[6])
                nt.links.new(patina.outputs["Color"], kopaytir.inputs[7])
                rang_uchi = kopaytir.outputs[2]
            nt.links.new(rang_uchi, bsdf.inputs["Base Color"])
            m.diffuse_color = (*ranglar.mean(axis=(0,1)), 1)
            if relef is not None:
                # Bir turdagi g'ishtning normal va metallik dag'allik xaritalari umumiy.
                kalit = (tur, tayl, gadir, metall)
                if kalit not in self.teksturalar:
                    ny = (np.roll(relef,-1,0) - np.roll(relef,1,0))*256/tayl
                    nx = (np.roll(relef,-1,1) - np.roll(relef,1,1))*256/tayl
                    uzun = np.sqrt(1+nx*nx+ny*ny)
                    normals = .5+.5*np.stack((-nx/uzun,-ny/uzun,1/uzun),axis=-1)
                    self.teksturalar[kalit] = (
                        png(self.chiqish, nom[3:]+"_Normal", normals, malumot=True),
                        png(self.chiqish, nom[3:]+"_MR", meyor, malumot=True),
                    )
                normal_tex = nt.nodes.new("ShaderNodeTexImage")
                mr_tex = nt.nodes.new("ShaderNodeTexImage")
                normal_tex.image, mr_tex.image = self.teksturalar[kalit]
                normal = nt.nodes.new("ShaderNodeNormalMap")
                normal.uv_map = "UVMap"
                ajrat = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(normal_tex.outputs["Color"], normal.inputs["Color"])
                nt.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
                nt.links.new(mr_tex.outputs["Color"], ajrat.inputs["Color"])
                nt.links.new(ajrat.outputs["Green"], bsdf.inputs["Roughness"])
                nt.links.new(ajrat.outputs["Blue"], bsdf.inputs["Metallic"])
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
        for loop, coord, (x,y,z) in zip(f.loops, uv, pts, strict=True):
            loop[self.uv].uv = coord
            rang = (1,1,1,1)
            if f.material_index in self.patina_materiallar:
                dog = .5+.5*math.sin(x*1.39+y*2.31+.6)*math.cos(y*1.18-x*.71)
                nam = math.exp(-max(0,z)*2.4)*(.28+.29*dog)
                chang = (.5+.5*math.sin(x*.93-y*.7+z*2.11))*.12
                rang = (1-nam-chang,1-nam*.93-chang,1-nam*.78-chang,1)
            loop[self.patina] = rang

    def quti(self, a, b, m, tomonlar="OYXLUT"):
        """O/Y/X/L: old, o'ng, orqa, chap. U: usti, T: tagi (osma detallar)."""
        x, y, z = a
        X, Y, Z = b
        p = [(x,y,z), (X,y,z), (X,Y,z), (x,Y,z), (x,y,Z), (X,y,Z), (X,Y,Z), (x,Y,Z)]
        for nom, ix in zip("OYXLUT", ((0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7),
                                      (4,5,6,7), (3,2,1,0))):
            if nom in tomonlar:
                self.yuz([p[i] for i in ix], m)

    def fasad(self, tomon, tekislik, r, m, tasvir=False):
        """Oraliq chegaralari (u0, z0, u1, z1). Tasvirga to'liq 0..1 UV."""
        u, z, U, Z = r
        pts = [(u,z), (U,z), (U,Z), (u,Z)]
        if tomon in ("X", "L"):
            pts = [(U,z), (u,z), (u,Z), (U,Z)]
        pts = [(a,tekislik,b) if tomon in ("O","X") else (tekislik,a,b) for a,b in pts]
        self.yuz(pts, m, [(0,0),(1,0),(1,1),(0,1)] if tasvir else None)

    def devor(self, tomon, joy, maydon, m, bolaklar):
        """Deraza va qoplama joylari devorga bichiladi. Har bir deraza bitta yuz."""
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
            if mat is not None:
                self.fasad(tomon, joy, r, mat, tasvir)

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


def shovqin(rng, x, y, en, boy):
    """Yonma-yon takrorlanganda qirralari tutashadigan shovqin."""
    qiymat = rng.uniform(-1,1,(boy,en))
    u,v = x*en,y*boy
    i,j = np.floor(u).astype(int),np.floor(v).astype(int)
    u,v = u-i,v-j
    u,v = u*u*(3-2*u),v*v*(3-2*v)
    ik,jk = (i+1)%en,(j+1)%boy
    i,j = i%en,j%boy
    return (1-v)*((1-u)*qiymat[j,i]+u*qiymat[j,ik])+v*((1-u)*qiymat[jk,i]+u*qiymat[jk,ik])


def gisht_joyi(x, y, naqsh):
    if naqsh:
        # Ravoq ichida uch katak uzunlikdagi g'ishtlar navbatma-navbat buriladi.
        u,v = x*12,y*12
        i,j = np.floor(u).astype(int),np.floor(v).astype(int)
        d = (i-j)%6
        tik = d >= 3
        return (np.where(tik,(5-d+v-j)/3,(d+u-i)/3), np.where(tik,u-i,v-j),
                np.where(tik,i,i-d)%12, np.where(tik,j-5+d,j)%12)
    v = y*12
    j = np.floor(v).astype(int)
    u = x*4+.5*(j%2)
    i = np.floor(u).astype(int)
    return u-i,v-j,i%4,j%12


def tekstura(tur, rang, gadir, metall):
    """Original 512 px rang, mikrorelef va sirlanish xaritalari."""
    y,x = (np.indices((512,512),dtype=np.float32)+.5)/512
    rng = np.random.default_rng(702)
    dog = shovqin(rng,x,y,7,8)
    mayda = shovqin(rng,x,y,47,51)
    don = shovqin(rng,x,y,139,153)
    relef = None
    rough = np.full(x.shape,gadir)
    metal = np.full(x.shape,metall)
    ton = .96+.075*dog+.04*mayda
    if tur in {"gisht","naqsh"}:
        u,v,i,j = gisht_joyi(x+.0009*mayda,y+.0018*mayda,tur=="naqsh")
        chok = np.minimum(np.minimum(u,1-u)*3,np.minimum(v,1-v))
        yeyilish = np.maximum(0,.39-mayda-dog*.22)*.095
        gisht = np.clip((chok-.053-yeyilish*.55-don*.014)/.058,0,1)
        rang_uyasi = rng.uniform(-1,1,(12,12))[j,i]
        uzun_dog = shovqin(rng,x,y,33,7)
        ton = .95+.15*rang_uyasi+.13*dog+.072*mayda+.049*don
        ton -= .12*np.maximum(0,uzun_dog+.35)*np.maximum(0,dog+.5)
        yonuv = .038*rang_uyasi[...,None]*np.array((1,.2,-.6))
        gisht_rang = ton[...,None]*np.array(rang)+yonuv
        ohak = (.285,.255,.206)*(1+.17*mayda[...,None]+.13*don[...,None])
        rgb = ohak*(1-gisht[...,None])+gisht_rang*gisht[...,None]
        relef = .0045*gisht + gisht*(.0008*mayda+.00065*don+.00085*rang_uyasi)
        rough = np.clip(.85+.09*don+.072*mayda+.105*(1-gisht),.61,.99)
    elif tur == "tanga":
        # Rux tunukaning qiyshiq choklari va bukilgan tangacha qirralari.
        a,b = (x*8+y*4),(y*4-x*8)
        i,j = np.floor(a).astype(int),np.floor(b).astype(int)
        u,v = a-i,b-j
        chet = np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        qoplama = np.clip((chet-.016)/.048,0,1)
        qatlam = rng.uniform(-1,1,(8,16))[(i+j)%8,(i-j)%16]
        rux = np.maximum(0,shovqin(rng,x,y,77,86)+dog*.35)
        rangfarq = np.where(u+v>1,-.026,.026)
        ton = .90+.11*qatlam+.063*mayda+.13*rux+rangfarq
        ton *= .43+.57*qoplama
        relef = .006*qoplama + .018*np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        relef += qoplama*(.00055*don+.0008*rux)
        rough = np.clip(.38+.15*qatlam+.14*rux+.24*(1-qoplama)+.07*mayda,.24,.83)
        metal = np.clip(.76-.31*rux-.23*(1-qoplama),.28,.86)
    elif tur == "beton":
        chuqur = np.maximum(0,-.48-don-.35*mayda)
        mox = np.clip((dog+.5*mayda-.34)*3,0,1)
        ton = .90+.13*dog+.10*mayda+.04*don-.24*chuqur-.12*mox
        relef = .0021*mayda+.0013*don-.003*chuqur
    elif tur == "yogoch":
        tolalar = shovqin(rng,x,y,98,7)
        u = (x+.002*tolalar)*6
        i = np.floor(u).astype(int)%6
        chok = np.clip((np.minimum(u%1,1-u%1)-.016)*40,0,1)
        rom = np.clip(np.minimum(np.minimum(x,1-x)*1.8,np.minimum(y,1-y))*17,0,1)
        ariq = .96+.15*tolalar+.16*rng.uniform(-1,1,6)[i]+.056*don
        ton = ariq*(.61+.39*chok)*(.83+.17*rom)-.21*np.exp(-y*10)*(.6+.4*dog)
        mix = np.minimum(abs(x-.10),abs(x-.90))<.034
        ton = np.where(mix,.85+.06*mayda,ton)
        relef = .0015*tolalar+.002*chok+.0004*don
    elif tur != "lavha":
        raise ValueError(tur)
    if tur not in {"gisht","naqsh"}:
        rgb = ton[...,None]*np.array(rang)
    if tur == "lavha":
        lavha_yozuvi(rgb)
        rgb *= (1+.13*dog+.065*mayda+.037*don)[...,None]
    return np.clip(rgb,0,1),np.stack((np.ones_like(x),rough,metal),axis=-1),relef


def png(chiqish, nom, rgb, malumot=False):
    n = rgb.shape[0]
    rgba = np.ones((n,n,4), dtype=np.float32)
    rgba[:,:,:3] = rgb
    im = bpy.data.images.new(nom, n, n, alpha=False)
    if malumot:
        im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(rgba.ravel())
    papka = chiqish / "Teksturalar"
    papka.mkdir(parents=True, exist_ok=True)
    im.filepath_raw = str(papka / f"T_{nom}.png")
    im.file_format = 'PNG'
    im.save()
    im.pack()
    im.filepath = f"//Teksturalar/T_{nom}.png"
    return im

def lavha_yozuvi(rgb):
    """Lavhadagi matn numpy piksellariga teriladi."""
    harflar = {
        "A":("01110","10001","10001","11111","10001","10001","10001"),
        "B":("11110","10001","10001","11110","10001","10001","11110"),
        "C":("01111","10000","10000","10000","10000","10000","01111"),
        "H":("10001","10001","10001","11111","10001","10001","10001"),
        "I":("11111","00100","00100","00100","00100","00100","11111"),
        "M":("10001","11011","10101","10101","10001","10001","10001"),
        "N":("10001","11001","10101","10011","10001","10001","10001"),
        "O":("01110","10001","10001","10001","10001","10001","01110"),
        "P":("11110","10001","10001","11110","10000","10000","10000"),
        "Q":("01110","10001","10001","10001","10101","10010","01101"),
        "R":("11110","10001","10001","11110","10100","10010","10001"),
        "S":("01111","10000","10000","01110","00001","00001","11110"),
        "T":("11111","00100","00100","00100","00100","00100","00100"),
        "'":("01100","01100","00100","00000","00000","00000","00000"),
        " ":("00000",)*7,
    }
    rom = (.73,.67,.49)
    rgb[:23,:] = rgb[-23:,:] = rgb[:,:19] = rgb[:,-19:] = rom
    for matn,y,w,h in (("CHO'PON OTA",278,6,18),("MAQBARASI",120,6,15)):
        l = (512 - (len(matn)*6-1)*w)//2
        for i,belgi in enumerate(matn):
            for r,satr in enumerate(reversed(harflar[belgi])):
                for c,piksel in enumerate(satr):
                    if piksel == "1":
                        x = l+(i*6+c)*w
                        z = y+r*h
                        rgb[z:z+h,x:x+w] = (.86,.81,.61)


def halqalar(q, markaz, profil, n, m, *, silliq=False, gumbaz=False):
    """Pastdan tepaga aylanma qobiq. Gumbaz UV si meridian bo'ylab."""
    x,y = markaz
    s = 0
    radius = max(r for r,_ in profil)
    metr = max(2.55,radius*1.48) if gumbaz else m[1]
    aylana = max(1,round(math.tau*radius/metr))
    for (r,z),(R,Z) in zip(profil,profil[1:]):
        s1 = s+math.hypot(R-r,Z-z)/metr
        for i in range(n):
            a,b = i*math.tau/n,(i+1)*math.tau/n
            def p(rad,t,h):
                return (x+rad*math.cos(t),y+rad*math.sin(t),h)
            pts = [p(r,a,z),p(r,b,z),p(R,b,Z),p(R,a,Z)]
            uv = [(i*aylana/n,s),((i+1)*aylana/n,s),((i+1)*aylana/n,s1),(i*aylana/n,s1)]
            if R == 0:
                pts.pop()
                uv[2:] = [((i+.5)*aylana/n,s1)]
            q.yuz(pts,m,uv if gumbaz else None,silliq)
        s = s1


def qur():
    a = parametrlar("Maqbara")
    q = Bino("SM_ChoponOta", 4000, a.chiqish, (0,3.45,0))
    gisht = q.mat("Gisht", (.641,.536,.408), "gisht")
    kamar = q.mat("GishtKamar", (.626,.505,.374), "gisht")
    naqsh = q.mat("RavoqNaqsh", (.594,.492,.369), "naqsh")
    tunuka = q.mat("Gumbaz", (.68,.70,.705), "tanga", 3, gadir=.43, metall=.72)
    metall = q.mat("Nayza", (.61,.62,.61), gadir=.38, metall=.65)
    tosh = q.mat("Tosh", (.55,.527,.46), "beton", 1.5)
    yogoch = q.mat("Eshik", (.282,.153,.094), "yogoch")
    lavha = q.mat("Lavha", (.11,.17,.156), "lavha")
    chiroq = q.mat("Chiroq", (.16,.195,.157), gadir=.68, metall=.35)
    shisha = q.mat("Shisha", (.58,.55,.42), gadir=.36)

    # Peshtoq: ikki radiusli ravoq. Chap yoy markazi x=+.82 m.
    W,H,D,AW,S,TOK = 3.3,6.6,1.1,1.75,3.1,.6
    C = .82
    R = AW+C
    yoy = [(C+R*math.cos(math.pi-math.acos(C/R)*i/10),
             S+R*math.sin(math.pi-math.acos(C/R)*i/10)) for i in range(11)]
    yoy[0],yoy[-1] = (-AW,S),(0,yoy[-1][1])
    yoy += [(-x,z) for x,z in reversed(yoy[:-1])]
    tashqi_en = AW+.19
    tashqi = [(x*tashqi_en/AW,S+(z-S)*1.081) for x,z in yoy]
    friz = 6.36
    old = -.064
    arc_u = 0
    for (x,z),(X,Z),(u,v),(U,V) in zip(yoy,yoy[1:],tashqi,tashqi[1:]):
        arc_U = arc_u+math.hypot(X-x,Z-z)
        # Oldinga chiqqan o'ymakor qirra. Choklar yoyga ko'ndalang ketadi.
        q.yuz([(x,old,z),(X,old,Z),(U,old,V),(u,old,v)],kamar,
              [(0,arc_u),(0,arc_U),(.235,arc_U),(.235,arc_u)])
        q.yuz([(u,old,v),(U,old,V),(U,0,V),(u,0,v)],kamar,
              [(0,arc_u),(0,arc_U),(.064,arc_U),(.064,arc_u)])
        q.yuz([(u,0,v),(U,0,V),(U,0,friz),(u,0,friz)],gisht)
        q.yuz([(u,0,friz),(U,0,friz),(U,0,H),(u,0,H)],kamar,
              [(friz,u),(friz,U),(H,U),(H,u)])
        arc_u = arc_U
    for l,r in ((-tashqi_en,-AW),(AW,tashqi_en)):
        for z,Z in ((0,.6),(.6,1.42),(1.42,S)):
            q.fasad("O",old,(l,z,r,Z),kamar)
    q.yuz([(-tashqi_en,old,0),(-tashqi_en,old,S),(-tashqi_en,0,S),(-tashqi_en,0,0)],kamar)
    q.yuz([(tashqi_en,0,0),(tashqi_en,0,S),(tashqi_en,old,S),(tashqi_en,old,0)],kamar)
    for (x,z),(X,Z) in zip(yoy,yoy[1:]):
        ichi = [(x,TOK,S),(X,TOK,S)]
        if Z > S:
            ichi.append((X,TOK,Z))
        if z > S:
            ichi.append((x,TOK,z))
        q.yuz(ichi,naqsh)
    teshik = [(-AW,.16)]+yoy+[(AW,.16)]
    uzunlik = 0
    for (x,z),(X,Z) in zip(teshik,teshik[1:]):
        keyingi = uzunlik+math.hypot(X-x,Z-z)
        q.yuz([(x,TOK,z),(X,TOK,Z),(X,old,Z),(x,old,z)],kamar,
              [(TOK,uzunlik),(TOK,keyingi),(old,keyingi),(old,uzunlik)])
        uzunlik = keyingi
    q.devor("O",TOK,(-AW,.16,AW,S),gisht,[
        ((-.62,.16,.62,2.48),None,False),
        ((-.66,2.63,.66,3.07),None,False),
    ])
    q.fasad("O",TOK+.10,(-.62,.16,.62,2.48),yogoch,True)
    for x,X,z,Z in ((-.62,-.62,2.48,.16),(.62,.62,.16,2.48),(.62,-.62,2.48,2.48),
                    (-.62,.62,.16,.16)):
        q.yuz([(x,TOK,z),(X,TOK,Z),(X,TOK+.10,Z),(x,TOK+.10,z)],yogoch)
    q.fasad("O",TOK-.055,(-.66,2.63,.66,3.07),lavha,True)
    q.quti((-.66,TOK-.055,2.63),(.66,TOK,3.07),tosh,"YLUT")

    # Suratdagi tokcha chirog'i: orqa devorga tutashgan yelka va metall qalpoq.
    q.quti((-.034,.275,3.955),(.034,TOK,4.012),chiroq,"OYLUT")
    halqalar(q,(0,.29),[(.038,3.782),(.063,3.804),(.073,3.869),(.063,3.911)],10,shisha)
    halqalar(q,(0,.29),[(.062,3.911),(.132,3.921),(.127,3.938),(.041,4.004),
                       (.031,4.018),(0,4.026)],10,chiroq)

    # Minora profili g'isht kamarlarida bo'linadi. Peshtoqning ichidagi sektor chiqarilmaydi.
    def radius(z):
        return .9-.18*z/7.6
    profil = [(0,.9,gisht)]
    for z in (.66,1.41,2.13,4.38,5.98):
        for dz,dr,m in ((0,0,gisht),(.035,.042,kamar),(.235,.042,kamar),(.275,0,kamar)):
            profil.append((z+dz,radius(z+dz)+dr,m))
    profil += [(6.36,radius(6.36),gisht),(6.6,radius(6.6),kamar),(7.40,radius(7.40),gisht),(7.60,.79,kamar)]
    def yoy_burchak(sx,r,i,n,ichki):
        d = math.asin(.55/r)
        tayanch = 0 if sx < 0 else math.pi
        aa,bb = ((tayanch-d,tayanch+d) if ichki else (tayanch+d,tayanch+math.tau-d))
        return aa+(bb-aa)*i/n
    def yoy_nuqta(sx,r,z,i,n,ichki=False):
        t = yoy_burchak(sx,r,i,n,ichki)
        return (sx*W+r*math.cos(t),.55+r*math.sin(t),z)
    def chegara(sx,r):
        return sx*(W-math.sqrt(r*r-.55*.55))
    for sx in (-1,1):
        for (z,r,_),(Z,R,m) in zip(profil,profil[1:]):
            for sons,ichi in ((16,False),(6 if z>=H else 0,True)):
                for i in range(sons):
                    qadam = ((r,z,i),(r,z,i+1),(R,Z,i+1),(R,Z,i))
                    pts = [yoy_nuqta(sx,rr,zz,ii,sons,ichi) for rr,zz,ii in qadam]
                    uv = [(yoy_burchak(sx,rr,ii,sons,ichi)*5/math.tau,zz) for rr,zz,ii in qadam]
                    if m == kamar and .12 < Z-z < .31:
                        uv = [(v,u) for u,v in uv]
                    q.yuz(pts,m,uv)
            if Z <= H:
                x,X = chegara(sx,r),chegara(sx,R)
                old = [(x,0,z),(sx*tashqi_en,0,z),(sx*tashqi_en,0,Z),(X,0,Z)]
                pts = old if sx < 0 else old[::-1]
                q.yuz(pts, gisht if Z <= friz else kamar,
                      [(b,a) for a,_,b in pts] if Z > friz else None)
        # Tepada gumbaz bilan bir xil qirrali halqaga o'tiladi.
        z,r = 7.60,.79
        aylana = [(sx*W+.79*math.cos(i*math.tau/16),
                   .55+.79*math.sin(i*math.tau/16),7.70) for i in range(16)]
        markaz = (sx*W,.55)
        yuqori_minora(q,sx,W,r,z,aylana,yoy_nuqta,kamar)
        halqalar(q,markaz,[(.79,7.70),(.83,7.99),(.72,8.30),(.50,8.54),
                           (.27,8.74),(.72*.07,8.87)],16,tunuka,silliq=True,gumbaz=True)
        nayza(q,*markaz,8.87,.72,metall)

    # Orqa devorning xona ustida qolgan qismi va peshtoqning tepa yuzasi.
    orqa_profil(q,profil,chegara,H,D,gisht)
    r = radius(H)
    chap = [yoy_nuqta(-1,r,H,i,6,True) for i in range(7)]
    ong = [yoy_nuqta(1,r,H,i,6,True) for i in range(7)]
    q.yuz([*reversed(chap),*reversed(ong)],kamar)

    # Xona va baraban. Tom faqat baraban tashqarisidagi qismda qoladi.
    Z,Y = 5.4,D+5.8
    for z,tepa in ((0,.61),(.61,1.43),(1.43,Z)):
        for k in range(4):
            u,U = D+k*1.45,D+(k+1)*1.45
            x,X = -2.9+k*1.45,-2.9+(k+1)*1.45
            q.fasad("Y",2.9,(u,z,U,tepa),gisht)
            q.fasad("L",-2.9,(u,z,U,tepa),gisht)
            q.fasad("X",Y,(x,z,X,tepa),gisht)
    cy,N,rad = D+2.9,24,2.30
    for i in range(N):
        t,u = i*math.tau/N,(i+1)*math.tau/N
        def chet(a):
            c,s = math.cos(a),math.sin(a)
            k = 2.9/max(abs(c),abs(s))
            return (c*k,cy+s*k,Z)
        def ich(a):
            return (rad*math.cos(a),cy+rad*math.sin(a),Z)
        q.yuz([ich(t),chet(t),chet(u),ich(u)],kamar)
    halqalar(q,(0,cy),[(rad,Z),(rad,5.74),(2.6,5.92)],N,kamar)
    prof = [(2.6*math.cos(t*math.pi/2)*(1-.10*t),5.92+2.81*math.sin(t*math.pi/2)**1.11)
            for t in (0,.13,.25,.39,.52,.64,.75,.85,.93)]
    prof.append((1.05*.07,8.84))
    halqalar(q,(0,cy),prof,N,tunuka,silliq=True,gumbaz=True)
    nayza(q,0,cy,8.84,1.05,metall)

    # Past tosh supaning tashqi qismida keng pog'ona, ichkarida eshik ostonasi.
    q.quti((-1.75,-1.55,0),(1.75,-.675,.08),tosh,"OYLU")
    q.quti((-1.75,-.675,0),(1.75,TOK,.16),tosh,"YLU")
    q.fasad("O",-.675,(-1.75,.08,1.75,.16),tosh)
    q.saqla()


def orqa_profil(q, profil, chegara, H, D, m):
    """Peshtoq orqasida faqat xona tomidan baland qism ko'rinadi."""
    for (z,r,_),(Z,R,_) in zip(profil,profil[1:]):
        if Z <= 5.4 or Z > H:
            continue
        z0 = max(5.4,z)
        t = (z0-z)/(Z-z)
        x = chegara(1,r+t*(R-r))
        X = chegara(1,R)
        q.yuz([(x,D,z0),(-x,D,z0),(-X,D,Z),(X,D,Z)],m)


def yuqori_minora(q,sx,W,r,z,aylana,yoy_nuqta,m):
    """Minoraning bo'laklangan halqasini dumaloq gumbazga o'tkazadi."""
    markaz = (sx*W,.55)
    past = [yoy_nuqta(sx,r,z,i,16) for i in range(16)]
    past += [yoy_nuqta(sx,r,z,i,6,True) for i in range(6)]
    def tartib(pts):
        return sorted(pts,key=lambda p:math.atan2(p[1]-markaz[1],p[0]-markaz[0]))
    past,tepa = tartib(past),tartib(aylana)
    i,j = 0,0
    def burchak(p,k):
        return math.atan2(p[1]-markaz[1],p[0]-markaz[0])+math.tau*k
    while i < len(past) or j < len(tepa):
        pi,pj = past[i%len(past)],tepa[j%len(tepa)]
        ni,nj = i+1,j+1
        pp,tt = past[ni%len(past)],tepa[nj%len(tepa)]
        if i < len(past) and (j == len(tepa) or
            burchak(pp,ni//len(past)) < burchak(tt,nj//len(tepa))):
            q.yuz([pi,pp,pj],m)
            i += 1
        else:
            q.yuz([pi,tt,pj],m)
            j += 1


def nayza(q,x,y,z,h,m):
    # O'q va metall oy belgisi. Ingichka qirralar ham tashqariga qaraydi.
    halqalar(q,(x,y),[(h*.07,z-.02),(h*.065,z+h*.13),(h*.12,z+h*.24),
                       (h*.062,z+h*.41),(h*.024,z+h*.44),(h*.018,z+h*.79),
                       (0,z+h*.88)],8,m)
    old = []
    for i in range(13):
        u = i/6-1
        px = x+h*.17*u
        past = z+h*(1.02-math.sqrt(.18**2-(.17*u)**2))
        tepa = past+h*.058*(1-u*u)
        old.append(((px,y-.012,past),(px,y-.012,tepa)))
    def orqa(p):
        return (p[0],y+.012,p[2])
    for i in range(len(old)-1):
        p,r = old[i]
        P,R = old[i+1]
        kontur = [p,P,R,r]
        if i == 0:
            kontur.pop()
        if i == len(old)-2:
            kontur.pop(2)
        q.yuz(kontur,m)
        q.yuz([orqa(k) for k in reversed(kontur)],m)
        q.yuz([p,orqa(p),orqa(P),P],m)
        q.yuz([r,R,orqa(R),orqa(r)],m)


if __name__ == "__main__":
    qur()
