"""OSM konturlaridan (Docs/Shahar/shahar.json) Toshkent uslubidagi o'yin binolarini quradi (Blender 5.2, fon rejimida).

Har bino: haqiqiy kontur tik ko'tariladi (qavat x balandlik), fasad turi binoning vazifasiga qarab tanlanadi:
  kopqavat  - kafel plitka, beton sokol, qavat-qavat derazalar, moviy tik tasmalar, parapet (Chilonzor panel uyi)
  turar     - suvoqli devor, derazalar, to'rt nishabli shifer tom (hovli uy)
  boshqalar - suvoq/beton, birinchi qavatda katta vitrinalar (do'kon, idora, maktab...)
Maxsus binolar (masalan Cho'pon ota maqbarasi) qurilmaydi: ularning o'rniga tayyor asset qo'yiladigan joy manifestga yoziladi.

Telefon uchun: derazalar - bitta teksturali to'rtburchak, teksturalar 512 px, binolar 200 m li katakchalarga
birlashtiriladi (kam draw call, World Partition'ga mos), material soni kam.

Chiqish: Assets/Shahar/Qurilgan/<hudud>/SM_Shahar_<hudud>_<i>_<j>.glb + manifest.json + korinish.png
Ishga tushirish:
  blender -b --factory-startup --python-exit-code 1 -P Scripts/shahar_qur.py -- [--katak 200] [--chegara x0,y0,x1,y1]
"""
import json
import math
import os
import re
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shahar_bino_common as C  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

ILDIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(nom, std):
    return arg[arg.index(nom) + 1] if nom in arg else std


KATAK = float(opt("--katak", 200))
CHEGARA = [float(v) for v in opt("--chegara", "").split(",")] if "--chegara" in arg else None
D = json.load(open(os.path.join(ILDIZ, "Docs", "Shahar", "shahar.json"), encoding="utf-8"))
HUDUD = D.get("hudud", "shahar")
OUT = os.path.join(ILDIZ, "Assets", "Shahar", "Qurilgan", HUDUD)
TEX = os.path.join(OUT, "Teksturalar")

# maxsus binolar: nomi bo'yicha -> tayyor asset (o'zimiz yasagan, Scripts/bino_*.py)
MAXSUS = [(r"cho.?pon ota", "/Game/Bozor/Shahar/Maqbara/SM_ChoponOta")]

# vazifa -> (standart qavat, fasad)
TUR = {"kopqavat": (5, "panel"), "turar": (1, "hovli"), "savdo": (2, "jamoat"), "ovqat": (1, "jamoat"),
       "talim": (3, "jamoat"), "sogliq": (3, "jamoat"), "davlat": (3, "jamoat"), "madaniyat": (1, "jamoat"),
       "mehmonxona": (5, "jamoat"), "transport": (1, "jamoat"), "muhandislik": (1, "jamoat"),
       "sanoat": (2, "jamoat"), "yordamchi": (1, "hovli"), "nomalum": (2, "jamoat")}
QH = {"panel": 2.8, "hovli": 3.2, "jamoat": 3.6}      # qavat balandligi
SOK = {"panel": 0.9, "hovli": 0.5, "jamoat": 0.3}     # sokol

C.tozala()
kafel_t = C.tekstura("T_Sh_Kafel", "kafel", TEX)
suvoq_t = C.tekstura("T_Sh_Suvoq", "suvoq", TEX)
beton_t = C.tekstura("T_Sh_Beton", "beton", TEX)
M = {
    "kafel": C.material("MI_Sh_KafelOq", (0.86, 0.86, 0.84), kafel_t),
    "moviy": C.material("MI_Sh_KafelMoviy", (0.16, 0.42, 0.42), kafel_t),
    "suvoq": C.material("MI_Sh_Suvoq", (1, 1, 1), suvoq_t),
    "beton": C.material("MI_Sh_Beton", (1, 1, 1), beton_t),
    "shifer": C.material("MI_Sh_Shifer", (1, 1, 1), C.tekstura("T_Sh_Shifer", "shifer", TEX)),
    "deraza": C.material("MI_Sh_Deraza", (1, 1, 1), C.tekstura("T_Sh_Deraza", "deraza", TEX), gadir=0.25),
    "vitrina": C.material("MI_Sh_Vitrina", (0.22, 0.30, 0.34), gadir=0.15),
    "tom": C.material("MI_Sh_Tom", (0.33, 0.33, 0.32), gadir=0.9),
}
TAYL = {"MI_Sh_KafelOq": 1.0, "MI_Sh_KafelMoviy": 1.0, "MI_Sh_Suvoq": 2.0, "MI_Sh_Beton": 2.0, "MI_Sh_Shifer": 1.2}


def tasodif(s, n):
    """bino id'si bo'yicha barqaror tasodif: har qayta qurishda bir xil natija"""
    return zlib.crc32(s.encode()) % n


def kontur(b):
    """OSM (y janubga) -> Blender (Y shimolga), soat strelkasiga teskari, takror nuqtalarsiz"""
    p = [Vector((x, -y)) for x, y in b["p"]]
    p = [v for i, v in enumerate(p) if (v - p[i - 1]).length > 0.3]
    if len(p) < 3:
        return None
    s = sum(a.x * c.y - c.x * a.y for a, c in zip(p, p[1:] + p[:1]))
    return p if s > 0 else list(reversed(p))


def qur(q, b):
    p = kontur(b)
    if not p:
        return 0
    qavat_std, fasad = TUR.get(b["tur"], (2, "jamoat"))
    qavat = b["qavat"] or qavat_std
    if b["tur"] == "kopqavat" and not b["qavat"]:
        qavat = 9 if b["maydon"] > 900 else 5
    qavat = max(1, min(int(qavat), 16))
    sok, qh = SOK[fasad], QH[fasad]
    H = sok + qavat * qh
    devor = {"panel": M["kafel"], "hovli": M["suvoq"], "jamoat": M["suvoq"] if tasodif(b["osm"], 2) else M["beton"]}[fasad]
    n = len(p)
    for a, c in zip(p, p[1:] + p[:1]):
        A, B = Vector((a.x, a.y, 0)), Vector((c.x, c.y, 0))
        q.tekis([A, B, B + Vector((0, 0, sok)), A + Vector((0, 0, sok))], M["beton"])            # sokol
        q.tekis([A + Vector((0, 0, sok)), B + Vector((0, 0, sok)), B + Vector((0, 0, H)), A + Vector((0, 0, H))], devor)
        uz = (B - A).length
        yo = (B - A) / uz
        tash = Vector((yo.y, -yo.x, 0))                                                         # tashqi normal
        if fasad == "panel":
            q.tekis([A + Vector((0, 0, H)), B + Vector((0, 0, H)), B + Vector((0, 0, H + 0.6)), A + Vector((0, 0, H + 0.6))], M["kafel"])
        # derazalar: oraliq 3.2 m, chetlardan 1 m
        qadam = 3.2 if fasad != "jamoat" else 3.6
        soni = int((uz - 1.0) // qadam)
        if soni < 1:
            continue
        bosh = (uz - (soni - 1) * qadam) / 2
        for k in range(qavat):
            z0 = sok + k * qh
            for i in range(soni):
                t = bosh + i * qadam
                o = A + yo * t + tash * 0.02
                if fasad == "jamoat" and k == 0:                                               # vitrina
                    w, h, zb, m = qadam * 0.8, qh - 0.9, z0 + 0.25, M["vitrina"]
                else:
                    w, h, zb, m = (1.5, 1.45, z0 + 0.85, M["deraza"]) if fasad != "hovli" else (1.2, 1.5, z0 + 0.9, M["deraza"])
                q.tekis([o - yo * w / 2 + Vector((0, 0, zb)), o + yo * w / 2 + Vector((0, 0, zb)),
                         o + yo * w / 2 + Vector((0, 0, zb + h)), o - yo * w / 2 + Vector((0, 0, zb + h))], m, uv01=(m == M["deraza"]))
        if fasad == "panel" and uz > 8:                                                        # moviy tik tasmalar
            for i in range(1, soni):
                t = bosh + (i - 0.5) * qadam
                if i % 2:
                    continue
                o = A + yo * t + tash * 0.03
                q.tekis([o - yo * 0.35 + Vector((0, 0, sok)), o + yo * 0.35 + Vector((0, 0, sok)),
                         o + yo * 0.35 + Vector((0, 0, H)), o - yo * 0.35 + Vector((0, 0, H))], M["moviy"])
    # tom
    zt = H + (0.6 if fasad == "panel" else 0)
    tom = q.tekis([Vector((v.x, v.y, H)) for v in p], M["shifer"] if fasad == "hovli" else M["tom"])
    if fasad == "hovli":
        perim = sum((a - c).length for a, c in zip(p, p[1:] + p[:1]))
        ichki = 0.9 * b["maydon"] / max(perim, 1)
        r = bmesh.ops.inset_region(q.bm, faces=[tom], thickness=ichki, depth=0)
        for f in r["faces"]:
            f.material_index = q.mi(M["shifer"])
        for v in tom.verts:
            v.co.z += min(2.2, ichki * 0.8)
    elif fasad == "panel":
        for v in tom.verts:
            v.co.z = zt - 0.05
    return n


# ---------- binolarni katakchalarga bo'lib qurish ----------
manifest = {"hudud": HUDUD, "katak_m": KATAK, "manba": D.get("manba"), "osm_sana": D.get("osm_sana"),
            "katakchalar": [], "maxsus": []}
guruh = {}
for b in D["binolar"]:
    if CHEGARA and not (CHEGARA[0] <= b["x"] <= CHEGARA[2] and CHEGARA[1] <= b["y"] <= CHEGARA[3]):
        continue
    asset = next((a for rx, a in MAXSUS if re.search(rx, b["nom"], re.I)), None)
    if asset:
        p = kontur(b)
        e = max(zip(p, p[1:] + p[:1]), key=lambda e: (e[1] - e[0]).length)
        burchak = math.degrees(math.atan2((e[1] - e[0]).y, (e[1] - e[0]).x))
        manifest["maxsus"].append({"nom": b["nom"], "asset": asset, "x": b["x"], "y": b["y"], "burilish": round(burchak, 1)})
        continue
    if b["maydon"] < 8:
        continue
    guruh.setdefault((int(b["x"] // KATAK), int(b["y"] // KATAK)), []).append(b)

jami_tri = 0
for (i, j), bs in sorted(guruh.items()):
    q = C.Quruvchi("SM_Shahar_%s_%d_%d" % (HUDUD, i, j))
    for b in bs:
        qur(q, b)
    ob = q.obyekt(tayl=TAYL)
    cx, cy = (i + 0.5) * KATAK, -(j + 0.5) * KATAK          # katak markazi (Blender koordinatasi)
    ob.data.transform(Matrix.Translation(Vector((-cx, -cy, 0))))
    ob.location = (cx, cy, 0)
    tri = C.tri_soni(ob)
    jami_tri += tri
    manifest["katakchalar"].append({"nom": ob.name, "x": (i + 0.5) * KATAK, "y": (j + 0.5) * KATAK, "binolar": len(bs), "tri": tri})
    print("KATAK", ob.name, len(bs), "bino", tri, "tri")

os.makedirs(OUT, exist_ok=True)
bpy = C.bpy
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Shahar_%s.blend" % HUDUD))
for k in manifest["katakchalar"]:
    ob = bpy.data.objects[k["nom"]]
    loc = ob.location.copy()
    ob.location = (0, 0, 0)                                  # GLB pivot - katak markazi; joylashuv manifestda
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, k["nom"] + ".glb"), use_selection=True, export_format='GLB', export_yup=True)
    ob.location = loc
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# umumiy ko'rinish: hamma katakchalar birga
hammasi = [bpy.data.objects[k["nom"]] for k in manifest["katakchalar"]]
if hammasi and "--korinishsiz" not in arg:
    bpy.ops.object.select_all(action='DESELECT')
    for o in hammasi:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hammasi[0]
    bpy.ops.object.duplicate()
    bpy.ops.object.join()
    birga = bpy.context.view_layer.objects.active
    C.korinish(birga, os.path.join(OUT, "korinish.png"), yon=(-0.7, -1.0, 0.75), res=1400)
print("JAMI", len(manifest["katakchalar"]), "katak,", sum(k["binolar"] for k in manifest["katakchalar"]), "bino,", jami_tri, "tri,",
      len(manifest["maxsus"]), "maxsus ->", OUT)
