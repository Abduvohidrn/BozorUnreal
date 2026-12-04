"""Bosh qahramon bolaning mahallasi - o'yin senariysiga moslab loyihalangan xayoliy reja (real joy emas).

Senariy: 1-10 bosqich bola xaridor (ota-onasi ro'yxat beradi, bola bozor / ko'cha do'koni / mini-market /
supermarketdan o'zi tanlab oladi, savdolashadi) -> keyin do'kon, apteka, bozorda ishlaydi -> pul yig'ib o'z do'konini ochadi.

Chiqish: Docs/Mahalla/shahar.json - Docs/Shahar formatida (xarita sahifasi va Scripts/shahar_qur.py shu bilan ishlaydi).
Koordinatalar metrda, (0,0) shimoli-g'arb, x sharqqa, y janubga.
Ishga tushirish: python Scripts/mahalla_reja.py
"""
import json
import math
import os
from pathlib import Path

ILDIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ILDIZ, "Docs", "Mahalla")
KENG, BALAND = 300, 260

TURLAR = {"turar": "Hovli uy", "kopqavat": "Ko'p qavatli uy", "savdo": "Savdo", "ovqat": "Ovqatlanish",
          "talim": "Ta'lim", "sogliq": "Sog'liqni saqlash", "davlat": "Mahalla va davlat", "madaniyat": "Din va madaniyat",
          "transport": "Transport", "yordamchi": "Yordamchi bino", "nomalum": "Bo'sh joy"}

binolar, hududlar, kochalar = [], [], []


def bino(nom, tur, vazifa, x, y, w, h, qavat, rollar=(), izoh=""):
    """rollar: o'yindagi vazifalar (xaritada 'Ichidagi joylar' sifatida ko'rinadi)"""
    binolar.append({"osm": "m%03d" % (len(binolar) + 1), "nom": nom, "tur": tur, "vazifa": vazifa, "aniq": True,
                    "qavat": qavat, "maydon": round(w * h), "x": x + w / 2, "y": y + h / 2, "manzil": izoh,
                    "ichida": list(rollar), "p": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]})


def hudud(nom, tur, x, y, w, h):
    hududlar.append({"tur": tur, "nom": nom, "p": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]})


def kocha(nom, sinf, en, *pts):
    kochalar.append({"nom": nom, "sinf": sinf, "en": en, "chiziq": [list(p) for p in pts]})


# ---------- ko'chalar ----------
kocha("Navro'z ko'chasi", "magistral", 16, (0, 130), (300, 130))          # asosiy: do'konlar, avtobus bekati
kocha("Gulzor tor ko'chasi", "tor", 6, (48, 138), (48, 178), (45, 198), (48, 212), (48, 260))
kocha("Gulzor 1-tor", "tor", 5, (0, 212), (48, 212), (88, 211), (117, 215), (150, 212))
kocha("Maktab yo'li", "kocha", 9, (150, 0), (150, 122))
kocha("Bog'bon tor ko'chasi", "tor", 5.5, (250, 0), (250, 47), (246, 69), (251, 93), (250, 122))
kocha("Dvor yo'lagi", "xizmat", 5, (80, 122), (80, 40))
kocha("Avtoturargohga kirish", "xizmat", 5, (284, 138), (284, 151))
kocha("Maktab darvozasiga yo'lak", "piyoda", 2.3, (145.5, 28), (140, 28))
kocha("Mahalla bog'iga yo'lak", "piyoda", 2.4, (150, 212), (160, 212), (176, 217), (190, 234), (220, 240))
kocha("Bekat bilan supermarket o'rtasidagi yo'lak", "piyoda", 2.3,
      (265, 139), (265, 142), (238, 142), (236, 145))
kocha("Do'konlar oldidagi piyoda yo'lagi", "piyoda", 2.3,
      (52, 139), (129, 139), (142, 138.9), (168, 139), (183, 138.9))

otishlar = [
    {"nom": "Gulzor tor ko'chasi yonidagi piyodalar o'tishi", "chiziq": [[52, 122], [52, 139]]},
    {"nom": "Maktab yo'li yonidagi piyodalar o'tishi", "chiziq": [[142, 122], [142, 139]]},
    {"nom": "Bekat yonidagi piyodalar o'tishi", "chiziq": [[265, 122], [265, 139]]},
]

# ---------- hududlar ----------
hudud("Ko'kalamzor bolalar maydonchasi", "park", 200, 25, 40, 40)
hudud("Bolalar o'yin maydonchasi", "maydon", 208, 33, 24, 22)
hudud("Panel uylar hovlisi (dvor)", "park", 10, 38, 62, 14)
hudud("Panel uylar orasidagi yashil hovli", "park", 12, 73, 56, 9)
hudud("Maktab stadioni", "maydon", 90, 55, 50, 40)
hudud("Mahalla bog'i", "park", 160, 195, 70, 55)
hudud("Supermarket avtoturargohi", "turargoh", 240, 140, 55, 45)

# ---------- 1. BOZOR - mahallada EMAS: alohida xarita (o'yindagi mavjud Bozor), avtobus bilan boriladi ----------
bino("Avtobus bekati (bozorga)", "transport", "Bekat", 270, 118, 14, 3, 1,
     ["Bozorga borish: avtobusga chiqiladi -> alohida Bozor xaritasi", "Bozordan qaytish: shu bekatda tushiladi",
      "O'yin kirishi (avtobusdan tushish)"], "Navro'z ko'chasi")
for x, y in ((200, 75), (220, 92), (260, 20), (260, 45), (275, 70), (275, 92)):     # bo'shagan joyda hovli uylar
    bino("", "turar", "Hovli uy", x, y, 14, 12, 1)

# ---------- 2. KO'CHA SAVDOSI (eng arzon, savdolashsa bo'ladi) ----------
RK = ["1-bosqichdan: xarid, savdolashsa bo'ladi"]
bino("Meva rastasi (ko'cha)", "savdo", "Ko'cha rastasi", 160, 118, 8, 4, 1, RK)
bino("Non do'koni (tandir)", "ovqat", "Nonvoyxona", 172, 108, 12, 10, 1, RK + ["Issiq non, patir"])
bino("Gazeta va kiosk", "savdo", "Kiosk", 120, 118, 5, 4, 1, RK)

# ---------- 3. KICHIK MARKETLAR ----------
RM = ["1-bosqichdan: xarid (narx belgilangan, ozgina chegirma)", "11-bosqichdan: sotuvchi bo'lib ishlash"]
bino("Oila market", "savdo", "Mini-market", 60, 142, 20, 14, 1, RM, "Gulzor ko'chasi burchagi")
bino("Sardor market", "savdo", "Mini-market", 120, 98, 22, 16, 1, RM)

# ---------- 4. SUPERMARKET (narx qat'iy, savdolashib bo'lmaydi) ----------
bino("Baraka supermarket", "savdo", "Supermarket", 185, 140, 50, 35, 1,
     ["1-bosqichdan: xarid (savdolashib bo'lmaydi, aksiya va chegirmalar)", "11-bosqichdan: kassir / javon to'ldiruvchi"])

# ---------- 5. APTEKA ----------
bino("Shifo dorixona", "sogliq", "Dorixona", 145, 140, 16, 12, 1,
     ["Ro'yxatdagi dorilar (retsept bilan)", "11-bosqichdan: apteka yordamchisi bo'lib ishlash"])

# ---------- 6. O'Z DO'KONI (oxirgi bosqich) ----------
bino("Ijaraga beriladigan do'kon", "nomalum", "Bo'sh do'kon joyi", 95, 142, 20, 14, 1,
     ["Yakuniy bosqich: ota-onasi bilan o'z do'konini ochadi", "Ta'mir, javon, mol olib kelish, narx qo'yish"], "Navro'z ko'chasi")

# ---------- 7. BOLANING UYI va mahalla ----------
bino("Bolaning uyi", "kopqavat", "Ko'p qavatli uy (o'yinchi xonadoni)", 55, 168, 16, 13, 5,
     ["Ota-onasi xarid ro'yxatini beradi", "Har bosqich shu yerda boshlanadi va tugaydi"], "Gulzor tor ko'chasi, 7-uy")
uylar = [(55, 188), (55, 222), (55, 240), (22, 150), (22, 170), (22, 190), (22, 222), (22, 240),
         (85, 222), (85, 240), (105, 222), (125, 222), (105, 240), (125, 240)]
for x, y in uylar:
    qavat = 5 if y < 190 else 4
    bino("", "kopqavat", "Ko'p qavatli uy", x, y, 14, 12, qavat)
bino("Qo'shni xola uyi", "kopqavat", "Ko'p qavatli uy (qo'shni xonadoni)", 85, 170, 14, 12, 5,
     ["Qo'shimcha topshiriqlar (kichik buyurtmalar)"])

# ---------- 8. Boshqalar ----------
bino("Panel uy 1", "kopqavat", "Ko'p qavatli uy", 10, 20, 62, 13, 5)
bino("Panel uy 2", "kopqavat", "Ko'p qavatli uy", 10, 57, 62, 13, 5)
bino("Panel uy 3", "kopqavat", "Ko'p qavatli uy", 10, 85, 62, 13, 5)
bino("12-maktab", "talim", "Maktab", 90, 15, 50, 25, 2, ["Bola o'qiydigan maktab (dam olish kunlari yopiq)"])
bino("Gulzor choyxonasi", "ovqat", "Choyxona", 160, 60, 28, 18, 1, ["Mahalla ahli yig'iladi, yangiliklar"])
bino("Gulzor MFY va masjid", "davlat", "Mahalla idorasi", 100, 180, 25, 18, 1, ["Mahalla raisi: do'kon ochish uchun ruxsat"])
bino("Garajlar", "yordamchi", "Garajlar", 240, 200, 50, 8, 1)

def hovli_konturi(bino, shakl):
    """Tom konturini uchastka ichidagi L yoki U shaklli korpusga aylantiradi."""
    uchastka = bino["p"]
    (x0, y0), _, (x1, y1), _ = uchastka
    w, h = x1 - x0, y1 - y0
    a, b = round(w * .31, 1), round(h * .44, 1)
    if shakl == "U":
        p = [(0, 0), (w, 0), (w, h), (w-a, h), (w-a, b), (a, b), (a, h), (0, h)]
        cut = (w - a * 2) * (h - b)
    else:
        p = [(0, 0), (w, 0), (w, b), (a, b), (a, h), (0, h)]
        cut = (w - a) * (h - b)
        if shakl == "teskari":
            p = [(w-u, v) for u, v in reversed(p)]
    bino["uchastka"] = uchastka
    bino["p"] = [[round(x0+u, 1), round(y0+v, 1)] for u, v in p]
    bino["maydon"] = round(w * h - cut)


hovlilar = {2: "L", 3: "U", 6: "teskari", 7: "L"}
for i, b in enumerate(binolar, 1):
    b["id"] = "M%02d" % i
    if i in hovlilar:
        hovli_konturi(b, hovlilar[i])

# Bu qatlam shahar fonini ko'rsatadi. M01–M38 va o'yin koordinatalari alohida qoladi.
def shahar_konteksti():
    yol_malumoti = [
        ("Shahar xiyoboni", "magistral", 23, [(-75,-45), (-42,-43), (39,-36), (150,-32), (250,-35), (343,-40), (375,-42)], (92,-34,2)),
        ("G'arbiy mavze ko'chasi", "kocha", 12, [(-46,-70), (-42,-43), (-45,40), (-36,72), (-36,130), (-31,166), (-34,212), (-30,263), (-30,300), (-22,330)], (-40,88,90)),
        ("Sharqiy mavze ko'chasi", "kocha", 14, [(345,-70), (343,-40), (342,49), (333,90), (333,130), (340,181), (348,226), (344,292), (350,330)], (339,68,102)),
        ("Janubiy mavze ko'chasi", "tor", 8, [(-75,305), (-30,300), (48,294), (111,287), (177,286), (228,296), (287,298), (344,292)], (143,286,0)),
        ("", "magistral", 16, [(-75,132), (-36,130), (0,130)], None),
        ("", "magistral", 16, [(300,130), (333,130), (375,135)], None),
        ("", "kocha", 9, [(150,-32), (150,0)], None),
        ("", "piyoda", 3, [(250,-23.5), (250,-18), (248,-10), (250,0)], None),
        ("", "tor", 6, [(48,260), (48,276), (48,294)], None),
        ("", "tor", 5, [(-34,212), (-18,210), (0,212)], None),
        ("", "xizmat", 4, [(-31,166), (-19,169), (-12,186), (-12,198)], None),
        ("", "xizmat", 4, [(340,181), (326,181), (315,177), (306,177)], None),
    ]
    fon_binolari = [
        (6,-66,56,14,9,3), (86,-65,51,13,5,0), (163,-64,50,14,9,0),
        (239,-65,51,14,6,-3), (306,-68,22,13,3,0), (357,-68,15,13,2,0),
        (12,-18,57,11,5,-4), (86,-13,43,10,4,0), (175,-14,54,11,7,0),
        (268,-18,56,12,9,0),
        (-69,-10,15,42,5,0), (-70,50,13,42,4,4), (-66,105,16,12,2,0),
        (-65,147,18,45,7,4), (-66,224,18,54,9,0),
        (308,10,15,48,5,0), (353,20,12,42,5,0), (305,77,14,38,4,0),
        (348,84,19,34,5,0), (308,143,18,20,3,-3), (354,148,15,24,2,0),
        (312,197,16,54,8,3), (360,221,11,39,6,0),
        (-19,267,51,15,5,0), (63,267,43,11,2,-4), (124,266,47,11,4,0),
        (196,267,43,13,5,2), (261,269,58,14,7,0),
        (5,310,52,13,8,0), (72,306,57,14,6,-3), (154,304,52,13,5,0),
        (225,311,47,13,9,0), (290,311,31,12,5,0), (359,301,13,22,3,0),
    ]
    def iz(x, y, w, h, burilish):
        cx, cy = x + w / 2, y + h / 2
        theta = math.radians(burilish)
        c, s = math.cos(theta), math.sin(theta)
        return [[round(cx + u*c - v*s, 2), round(cy + u*s + v*c, 2)]
                for u, v in ((-w/2,-h/2), (w/2,-h/2), (w/2,h/2), (-w/2,h/2))]

    return {
        "chegara_m": [-75, -70, 375, 330],
        "kochalar": [
            {"nom": nom, "sinf": sinf, "en": en, "chiziq": pts, "yorliq": yorliq}
            for nom, sinf, en, pts, yorliq in yol_malumoti
        ],
        "binolar": [
            {"p": iz(x, y, w, h, burilish), "qavat": qavat}
            for x, y, w, h, qavat, burilish in fon_binolari
        ],
        "hududlar": [
            {"nom": nom, "tur": "park", "p": iz(x,y,w,h,burilish)}
            for nom, x, y, w, h, burilish in [
                ("Shimoliy mavze hovlisi", 178,-3,50,18,0),
                ("Sharqiy daraxtzor", 321,253,17,22,-5),
                ("G'arbiy mavze hovlisi", -25,83,20,35,0),
                ("Janubiy mavze hovlisi", 65,279,41,4,-4),
            ]
        ],
    }


natija = {"hudud": "mahalla", "nom": "Gulzor mahallasi", "shahar": "Toshkent", "tuman": "Shahar ichidagi xayoliy mahalla",
          "olcham_m": [KENG, BALAND], "manba": "Loyihalangan (real joy emas)", "osm_sana": "",
          "izoh": "Koordinatalar metrda, (0,0) shimoli-g'arb. Unreal: X=x*100, Y=y*100 sm.",
          "turlar": TURLAR, "kochalar": kochalar, "hududlar": hududlar, "binolar": binolar,
          "piyoda_otishlari": otishlar, "shahar_konteksti": shahar_konteksti()}
os.makedirs(OUT, exist_ok=True)
data = json.dumps(natija, ensure_ascii=False, indent=1)
Path(OUT, "shahar.json").write_text(data, encoding="utf-8")
viewer = Path(OUT, "Mahalla_xaritasi.html")
if viewer.is_file():
    source = viewer.read_text(encoding="utf-8")
    marker = '<script id="mahalla-data" type="application/json">'
    before, separator, tail = source.partition(marker)
    if separator:
        _, close, after = tail.partition("</script>")
        assert close
        inline = json.dumps(natija, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        viewer.write_text(before + marker + inline + close + after, encoding="utf-8")
print(len(binolar), "bino,", len(kochalar), "ko'cha ->", OUT)
