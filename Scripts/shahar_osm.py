"""Toshkentdagi real hudud (OpenStreetMap) -> Docs/Shahar/shahar.json

Hududlar HUDUDLAR_RO'YXATI da; joriy hudud - HUDUD (yoki buyruq qatori: python Scripts/shahar_osm.py chorsu).
Manba: Docs/Shahar/osm/<hudud>_osm.json va <hudud>_rel.json (Overpass API, "out tags geom").
Ma'lumot (c) OpenStreetMap hissadorlari, ODbL litsenziyasi.
Koordinatalar metrda, (0,0) - hududning shimoli-g'arbiy burchagi, x sharqqa, y janubga.
Unreal: X = x*100, Y = y*100 (sm).
Ishga tushirish:  python Scripts/shahar_osm.py
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

HUDUDLAR_ROYXATI = {
    # nom, tuman, (janub, g'arb, shimol, sharq)
    "farhod": ("Farhod bozori va atrofi", "Uchtepa tumani", (41.2802, 69.1820, 41.2912, 69.1970)),
    "chorsu": ("Chorsu bozori va atrofi", "Shayxontohur tumani", (41.3200, 69.2265, 41.3310, 69.2415)),
}
HUDUD = sys.argv[1] if len(sys.argv) > 1 else "farhod"
HUDUD_NOMI, TUMAN, (S, W, N, E) = HUDUDLAR_ROYXATI[HUDUD]

ILDIZ = Path(__file__).resolve().parent.parent
MANBA = ILDIZ / "Docs" / "Shahar" / "osm" / f"{HUDUD}_osm.json"
MANBA_REL = ILDIZ / "Docs" / "Shahar" / "osm" / f"{HUDUD}_rel.json"  # relation'lar a'zolari geometriyasi bilan
CHIQISH = ILDIZ / "Docs" / "Shahar" / "shahar.json"

KX = 111320 * math.cos(math.radians((S + N) / 2))
KY = 110540


def xy(lat, lon):
    return round((lon - W) * KX, 1), round((N - lat) * KY, 1)


KENG, BALAND = xy(S, E)

TURLAR = {
    "turar": "Turar uy (hovli)",
    "kopqavat": "Ko'p qavatli uy",
    "savdo": "Savdo",
    "ovqat": "Ovqatlanish",
    "talim": "Ta'lim",
    "sogliq": "Sog'liqni saqlash",
    "davlat": "Davlat va moliya",
    "madaniyat": "Din, tarix, madaniyat",
    "mehmonxona": "Mehmonxona",
    "transport": "Transport",
    "muhandislik": "Muhandislik tarmoqlari",
    "sanoat": "Sanoat, ombor, ustaxona",
    "yordamchi": "Yordamchi bino (garaj, ombor, shiypon)",
    "nomalum": "Vazifasi belgilanmagan",
}

# OSM teglari -> (tur, o'zbekcha vazifa)
TEG = {
    ("amenity", "marketplace"): ("savdo", "Bozor"),
    ("amenity", "school"): ("talim", "Maktab"),
    ("amenity", "kindergarten"): ("talim", "Bolalar bog'chasi"),
    ("amenity", "college"): ("talim", "Kollej / texnikum"),
    ("amenity", "university"): ("talim", "Oliy ta'lim muassasasi"),
    ("amenity", "library"): ("talim", "Kutubxona"),
    ("amenity", "hospital"): ("sogliq", "Kasalxona"),
    ("amenity", "clinic"): ("sogliq", "Poliklinika / klinika"),
    ("amenity", "doctors"): ("sogliq", "Shifokor qabulxonasi"),
    ("amenity", "dentist"): ("sogliq", "Tish shifoxonasi"),
    ("amenity", "pharmacy"): ("sogliq", "Dorixona"),
    ("healthcare", "*"): ("sogliq", "Tibbiyot muassasasi"),
    ("amenity", "place_of_worship"): ("madaniyat", "Masjid / ibodatxona"),
    ("building", "mosque"): ("madaniyat", "Masjid"),
    ("building", "church"): ("madaniyat", "Cherkov"),
    ("historic", "*"): ("madaniyat", "Tarixiy obida"),
    ("amenity", "theatre"): ("madaniyat", "Teatr"),
    ("amenity", "cinema"): ("madaniyat", "Kinoteatr"),
    ("amenity", "arts_centre"): ("madaniyat", "San'at markazi"),
    ("amenity", "community_centre"): ("davlat", "Mahalla / jamoat markazi"),
    ("tourism", "museum"): ("madaniyat", "Muzey"),
    ("tourism", "hotel"): ("mehmonxona", "Mehmonxona"),
    ("tourism", "hostel"): ("mehmonxona", "Hostel"),
    ("tourism", "guest_house"): ("mehmonxona", "Mehmon uyi"),
    ("building", "hotel"): ("mehmonxona", "Mehmonxona"),
    ("amenity", "restaurant"): ("ovqat", "Restoran"),
    ("amenity", "cafe"): ("ovqat", "Kafe / choyxona"),
    ("amenity", "fast_food"): ("ovqat", "Tezkor taomlar"),
    ("shop", "bakery"): ("ovqat", "Nonvoyxona"),
    ("amenity", "food_court"): ("ovqat", "Ovqatlanish qatori"),
    ("amenity", "courthouse"): ("davlat", "Sud"),
    ("amenity", "social_facility"): ("davlat", "Ijtimoiy xizmat"),
    ("amenity", "events_venue"): ("ovqat", "To'yxona / tadbirlar zali"),
    ("amenity", "bank"): ("davlat", "Bank"),
    ("amenity", "atm"): ("davlat", "Bankomat"),
    ("amenity", "post_office"): ("davlat", "Pochta"),
    ("amenity", "police"): ("davlat", "Ichki ishlar bo'limi"),
    ("amenity", "fire_station"): ("davlat", "O't o'chirish qismi"),
    ("amenity", "townhall"): ("davlat", "Hokimiyat"),
    ("office", "government"): ("davlat", "Davlat idorasi"),
    ("office", "*"): ("davlat", "Idora"),
    ("building", "government"): ("davlat", "Davlat idorasi"),
    ("building", "office"): ("davlat", "Idora binosi"),
    ("building", "public"): ("davlat", "Jamoat binosi"),
    ("building", "school"): ("talim", "Maktab"),
    ("building", "kindergarten"): ("talim", "Bolalar bog'chasi"),
    ("building", "college"): ("talim", "Kollej"),
    ("building", "university"): ("talim", "Oliy ta'lim binosi"),
    ("building", "hospital"): ("sogliq", "Kasalxona"),
    ("building", "retail"): ("savdo", "Savdo binosi"),
    ("building", "commercial"): ("savdo", "Tijorat binosi"),
    ("building", "supermarket"): ("savdo", "Supermarket"),
    ("building", "kiosk"): ("savdo", "Kiosk"),
    ("building", "roof"): ("savdo", "Shiypon / tom ostidagi rastalar"),
    ("shop", "*"): ("savdo", "Do'kon"),
    ("craft", "*"): ("sanoat", "Ustaxona"),
    ("amenity", "fuel"): ("transport", "Yoqilg'i quyish shoxobchasi"),
    ("amenity", "parking"): ("transport", "Avtoturargoh"),
    ("amenity", "bus_station"): ("transport", "Avtobus bekati / stansiyasi"),
    ("railway", "station"): ("transport", "Metro bekati"),
    ("building", "train_station"): ("transport", "Vokzal / bekat binosi"),
    ("building", "transportation"): ("transport", "Transport binosi"),
    ("building", "parking"): ("transport", "Ko'p qavatli avtoturargoh"),
    ("amenity", "toilets"): ("muhandislik", "Jamoat hojatxonasi"),
    ("building", "transformer_tower"): ("muhandislik", "Transformator"),
    ("power", "*"): ("muhandislik", "Elektr inshooti"),
    ("building", "service"): ("muhandislik", "Texnik bino"),
    ("man_made", "*"): ("muhandislik", "Muhandislik inshooti"),
    ("building", "industrial"): ("sanoat", "Sanoat binosi"),
    ("building", "warehouse"): ("sanoat", "Omborxona"),
    ("building", "apartments"): ("kopqavat", "Ko'p xonadonli turar joy"),
    ("building", "dormitory"): ("kopqavat", "Yotoqxona"),
    ("building", "house"): ("turar", "Turar uy"),
    ("building", "detached"): ("turar", "Hovli uy"),
    ("building", "residential"): ("turar", "Turar uy"),
    ("building", "semidetached_house"): ("turar", "Turar uy"),
    ("building", "terrace"): ("turar", "Qator uylar"),
    ("building", "garage"): ("yordamchi", "Garaj"),
    ("building", "garages"): ("yordamchi", "Garajlar"),
    ("building", "shed"): ("yordamchi", "Shiypon / omborcha"),
    ("building", "hut"): ("yordamchi", "Kichik bino"),
    ("building", "construction"): ("nomalum", "Qurilayotgan bino"),
    ("building", "ruins"): ("nomalum", "Vayrona"),
}
# ustuvorlik: avval aniq vazifa (amenity, tourism...), keyin bino turi
KALITLAR = ["amenity", "healthcare", "tourism", "historic", "railway", "office", "shop", "craft", "power", "man_made", "building"]

KIRIL = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ",
                 ["a", "b", "v", "g", "d", "e", "yo", "j", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "x", "ts", "ch", "sh", "sh", "'", "i", "", "e", "yu", "ya", "o'", "q", "g'", "h"]))


def lotin(s):
    if not s or not any("Ѐ" <= c <= "ӿ" for c in s):
        return s
    out = []
    for c in s:
        low = c.lower()
        t = KIRIL.get(low, c)
        out.append(t.capitalize() if c != low and t else t)
    return "".join(out)


RUS_NOM = [  # ruscha nomlarni o'zbekchaga yaqinlashtirish
    (r"^Школа\s*№\s*(\d+)$", r"\1-maktab"), (r"^Shkola\s*№\s*(\d+)$", r"\1-maktab"),
    (r"^Детский сад\s*№\s*(\d+)$", r"\1-bolalar bog'chasi"), (r"Фархадский (базар|рынок)", "Farhod bozori"),
    (r"^№\s*(\d+) bolalar bog'chasi", r"\1-bolalar bog'chasi"), (r"(?i)Рынок автозапчастей", "Avtoehtiyot qismlar bozori"), (r"Музыкальная школа", "Musiqa maktabi"),
    (r"Мебельный магазин", "Mebel do'koni"), (r"Салон красоты", "Go'zallik saloni"),
]


def nomi(t):
    import re
    n = t.get("name:uz") or t.get("name:uz-Latn") or t.get("name") or t.get("name:ru") or ""
    for rx, ozb in RUS_NOM:
        n = re.sub(rx, ozb, n)
    return lotin(n)


def _eski_nomi(t):
    return lotin(t.get("name:uz") or t.get("name:uz-Latn") or t.get("name") or t.get("name:ru") or "")


NOM_QOIDA = [
    (r"madras|медресе|мадраса", ("madaniyat", "Madrasa (tarixiy obida)")),
    (r"masjid|мечет|масжид", ("madaniyat", "Masjid")),
    (r"maqbara|мавзолей|мақбара", ("madaniyat", "Maqbara")),
    (r"\bsud\b|\bсуд\b", ("davlat", "Sud")),
    (r"hotel|mehmonxona|гостиниц|отель", ("mehmonxona", "Mehmonxona")),
    (r"maktab|school|школ", ("talim", "Maktab")),
    (r"bog'cha|bogʻcha|детский сад|detskiy sad", ("talim", "Bolalar bog'chasi")),
    (r"universitet|university|институт|academy|akademiya", ("talim", "O'quv markazi / oliy ta'lim")),
    (r"bozor|bazar|базар|рынок|yarmarka|ярмарк", ("savdo", "Bozor")),
    (r"zavod|завод|fabrika|фабрик", ("sanoat", "Zavod / fabrika")),
    (r"salon|салон", ("savdo", "Go'zallik saloni / xizmat")),
    (r"magazin|магазин|do'kon|doʻkon", ("savdo", "Do'kon")),
    (r"poliklinika|клиник|kasalxona|больниц", ("sogliq", "Tibbiyot muassasasi")),
]
KICHIK_POI = {"Jamoat hojatxonasi", "Bankomat", "Avtoturargoh"}


def nomdan(t):
    import re
    matn = " ".join(t.get(k, "") for k in ("name", "name:uz", "name:ru", "name:en")).lower()
    for rx, tv in NOM_QOIDA:
        if re.search(rx, matn):
            return tv
    return None


def turla(t):
    for k in KALITLAR:
        v = t.get(k)
        if v is None:
            continue
        if (k, v) in TEG:
            return TEG[(k, v)]
        if (k, "*") in TEG and k != "building":
            return TEG[(k, "*")]
    return None


def maydon(p):
    a = 0.0
    for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
        a += x1 * y2 - x2 * y1
    return abs(a) / 2


def markaz(p):
    return sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)


def ichida(pt, p):
    x, y = pt
    ins = False
    for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def chegarada(pt):
    return 0 <= pt[0] <= KENG and 0 <= pt[1] <= BALAND


def poligon(geom):
    p = [xy(g["lat"], g["lon"]) for g in geom]
    if len(p) > 1 and p[0] == p[-1]:
        p = p[:-1]
    return p


d = json.loads(MANBA.read_text(encoding="utf-8"))
els = d["elements"]
if MANBA_REL.exists():
    rel = {e["id"]: e for e in json.loads(MANBA_REL.read_text(encoding="utf-8"))["elements"]}
    els = [rel.get(e["id"], e) if e["type"] == "relation" else e for e in els]


def halqalar(members):
    """multipolygon 'outer' bo'laklarini (ochiq chiziqlar) yopiq halqalarga ulaydi"""
    qism = [[(g["lat"], g["lon"]) for g in m["geometry"]] for m in members
            if m.get("role") == "outer" and m.get("geometry")]
    tayyor = []
    while qism:
        h = qism.pop(0)
        o_zgardi = True
        while h[0] != h[-1] and o_zgardi:
            o_zgardi = False
            for i, q in enumerate(qism):
                if q[0] == h[-1]: h += q[1:]
                elif q[-1] == h[-1]: h += q[::-1][1:]
                elif q[-1] == h[0]: h = q + h[1:]
                elif q[0] == h[0]: h = q[::-1] + h[1:]
                else: continue
                qism.pop(i); o_zgardi = True; break
        tayyor.append([{"lat": a, "lon": b} for a, b in h])
    return tayyor

binolar, kochalar, hududlar, nuqtalar = [], [], [], []
YOL = {"motorway": ("magistral", 28), "trunk": ("magistral", 28), "primary": ("magistral", 24), "secondary": ("kocha", 18),
       "tertiary": ("kocha", 14), "unclassified": ("tor", 8), "residential": ("tor", 8), "living_street": ("tor", 6),
       "service": ("xizmat", 5), "pedestrian": ("piyoda", 8), "footway": ("piyoda", 3), "path": ("piyoda", 2)}
HUD = {("landuse", "residential"): "turar", ("landuse", "retail"): "savdo", ("landuse", "commercial"): "savdo",
       ("landuse", "grass"): "park", ("leisure", "park"): "park", ("leisure", "garden"): "park", ("leisure", "playground"): "maydon",
       ("leisure", "pitch"): "maydon", ("leisure", "stadium"): "maydon", ("amenity", "marketplace"): "bozor",
       ("amenity", "parking"): "turargoh", ("amenity", "school"): "talim", ("amenity", "kindergarten"): "talim",
       ("amenity", "hospital"): "sogliq", ("amenity", "place_of_worship"): "madaniyat", ("natural", "water"): "suv",
       ("landuse", "religious"): "madaniyat", ("landuse", "industrial"): "sanoat", ("place", "square"): "maydon",
       ("highway", "pedestrian"): "maydon"}

for e in els:
    t = e.get("tags", {})
    if e["type"] == "node":
        if "railway" in t and t["railway"] != "station":
            continue
        tv = turla(t)
        if tv:
            nuqtalar.append({"pt": xy(e["lat"], e["lon"]), "tags": t, "tur": tv})
        continue
    geoms = []
    if e["type"] == "way" and "geometry" in e:
        geoms = [e["geometry"]]
    elif e["type"] == "relation":
        geoms = halqalar(e.get("members", []))
    if not geoms:
        continue

    if "building" in t:
        for g in geoms:
            p = poligon(g)
            if len(p) < 3 or not chegarada(markaz(p)):
                continue
            binolar.append({"osm": f"{e['type'][0]}{e['id']}", "p": p, "tags": t})
        continue
    if "highway" in t and e["type"] == "way":
        sinf = YOL.get(t["highway"])
        if not sinf:
            continue
        if t.get("area") == "yes":
            hududlar.append({"tur": "maydon", "nom": nomi(t), "p": poligon(e["geometry"])})
            continue
        kochalar.append({"nom": nomi(t), "sinf": sinf[0], "en": sinf[1], "chiziq": [xy(g["lat"], g["lon"]) for g in e["geometry"]]})
        continue
    if "waterway" in t and e["type"] == "way":
        kochalar.append({"nom": nomi(t), "sinf": "suv", "en": 10 if t["waterway"] in ("river", "canal") else 3,
                         "chiziq": [xy(g["lat"], g["lon"]) for g in e["geometry"]]})
        continue
    if "railway" in t and e["type"] == "way":
        if t["railway"] in ("subway", "rail", "tram"):
            kochalar.append({"nom": nomi(t), "sinf": "metro" if t["railway"] == "subway" or t.get("tunnel") else "temir",
                             "en": 3, "chiziq": [xy(g["lat"], g["lon"]) for g in e["geometry"]]})
        continue
    for (k, v), tur in HUD.items():
        if t.get(k) == v:
            for g in geoms:
                p = poligon(g)
                if len(p) >= 3:
                    hududlar.append({"tur": tur, "nom": nomi(t), "p": p})
            break

# nuqtalarni (do'kon, kafe, masjid...) binolarga biriktirish
for b in binolar:
    b["xs"] = [x for x, _ in b["p"]]
    b["ys"] = [y for _, y in b["p"]]
    b["box"] = (min(b["xs"]), min(b["ys"]), max(b["xs"]), max(b["ys"]))
    b["poi"] = []
for n in nuqtalar:
    x, y = n["pt"]
    for b in binolar:
        x0, y0, x1, y1 = b["box"]
        if x0 <= x <= x1 and y0 <= y <= y1 and ichida(n["pt"], b["p"]):
            b["poi"].append(n)
            break

# hududlar (masalan bozor, maktab hovlisi) ichidagi binolar vazifasini meros qiladi
HUD_TUR = {"bozor": ("savdo", "Bozor binosi / rastasi"), "talim": ("talim", "Ta'lim muassasasi binosi"),
           "sogliq": ("sogliq", "Tibbiyot muassasasi binosi"), "madaniyat": ("madaniyat", "Masjid / madrasa majmuasi binosi")}

chiqish_binolar = []
for b in binolar:
    t = b["tags"]
    p = b["p"]
    m = maydon(p)
    cx, cy = markaz(p)
    nom = nomi(t)
    # tartib: nom qoidasi -> aniq teg (amenity, tourism...) -> ichidagi nuqta -> bino tegi -> hudud
    aniq_teg = next((TEG.get((k, t[k])) or (TEG.get((k, "*")) if k != "building" else None)
                     for k in KALITLAR[:-1] if k in t and (TEG.get((k, t[k])) or TEG.get((k, "*")))), None)
    poi_nomlar = []
    katta_poi = kichik_poi = None
    for n in b["poi"]:
        pn = nomi(n["tags"])
        if pn:
            poi_nomlar.append(f"{pn} ({n['tur'][1].lower()})")
        if n["tur"][1] in KICHIK_POI:
            kichik_poi = kichik_poi or n["tur"]
        else:
            katta_poi = katta_poi or n["tur"]
    bino_teg = TEG.get(("building", t.get("building")))
    tv = nomdan(t) or aniq_teg or katta_poi or bino_teg
    aniq = tv is not None
    if tv is None:
        for h in hududlar:
            if h["tur"] in HUD_TUR and len(h["p"]) > 2 and ichida((cx, cy), h["p"]):
                tv = HUD_TUR[h["tur"]]
                if not nom and h["nom"]:
                    nom = h["nom"]
                break
    if tv is None and kichik_poi:
        tv, aniq = kichik_poi, True
    if tv is None:
        # teg yo'q: kichik bino - odatda hovli uy, katta - ko'p qavatli yoki jamoat binosi
        lv = t.get("building:levels")
        if m < 400 and (not lv or lv in ("1", "2")):
            tv = ("turar", "Hovli uy (taxmin)")
        elif lv and lv.isdigit() and int(lv) >= 4 and m < 3000:
            tv = ("kopqavat", "Ko'p qavatli uy (taxmin)")
        else:
            tv = ("nomalum", "Vazifasi OSM'da belgilanmagan")
        aniq = False
    lv = t.get("building:levels", "")
    qavat = int(float(lv)) if lv.replace(".", "", 1).isdigit() else None
    chiqish_binolar.append({
        "osm": b["osm"], "nom": nom, "tur": tv[0], "vazifa": tv[1], "aniq": bool(aniq),
        "qavat": qavat, "maydon": round(m), "x": round(cx, 1), "y": round(cy, 1),
        "manzil": lotin(" ".join(filter(None, [t.get("addr:street", ""), t.get("addr:housenumber", "")]))),
        "ichida": poi_nomlar[:8],
        "p": [[round(x, 1), round(y, 1)] for x, y in p],
    })

# tartib: nomlilar va kattalar oldin
chiqish_binolar.sort(key=lambda b: (b["tur"], -b["maydon"]))
for i, b in enumerate(chiqish_binolar, 1):
    b["id"] = f"B{i:04d}"

natija = {
    "hudud": HUDUD,
    "nom": HUDUD_NOMI,
    "tuman": TUMAN,
    "shahar": "Toshkent",
    "olcham_m": [round(KENG), round(BALAND)],
    "chegara_gps": {"janub": S, "garb": W, "shimol": N, "sharq": E},
    "manba": "OpenStreetMap hissadorlari, ODbL",
    "osm_sana": d.get("osm3s", {}).get("timestamp_osm_base", ""),
    "izoh": "Koordinatalar metrda, (0,0) shimoli-g'arb. Unreal: X=x*100, Y=y*100 sm.",
    "turlar": TURLAR,
    "kochalar": [dict(k, chiziq=[[x, y] for x, y in k["chiziq"]]) for k in kochalar],
    "hududlar": [dict(h, p=[[x, y] for x, y in h["p"]]) for h in hududlar],
    "binolar": chiqish_binolar,
}
CHIQISH.write_text(json.dumps(natija, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(chiqish_binolar)} bino, {len(kochalar)} ko'cha/chiziq, {len(hududlar)} hudud, {len(nuqtalar)} nuqta -> {CHIQISH}")
print(f"o'lcham: {KENG:.0f} x {BALAND:.0f} m, hajm {CHIQISH.stat().st_size // 1024} KB")
for t, n in Counter(b["tur"] for b in chiqish_binolar).most_common():
    print(f"  {TURLAR[t]}: {n}  (aniq: {sum(1 for b in chiqish_binolar if b['tur'] == t and b['aniq'])})")
nomlilar = [b for b in chiqish_binolar if b["nom"]]
print(f"nomli binolar: {len(nomlilar)}")
for b in sorted(nomlilar, key=lambda b: -b["maydon"])[:40]:
    print(f"  {b['nom']} - {b['vazifa']} ({b['maydon']} m2)")
