"""Xaritani ChatGPT/Gemini kabi tashqi AI'ga berish uchun paket: Docs/Shahar/gpt/
  - xarita.svg / xarita.html : binolar turi bo'yicha rangli, nomli binolar raqami bilan, ko'chalar, metr to'ri
  - binolar.csv              : har bino - raqam, nom, vazifa, qavat, balandlik, o'lcham, markaz (metr)
  - kochalar.csv             : nomli ko'chalar
Ishga tushirish: python Scripts/shahar_gpt_paket.py   (keyin xarita.html -> xarita.png, Edge headless bilan)
"""
import csv
import json
import math
import os

ILDIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ILDIZ, "Docs", "Shahar", "shahar.json"), encoding="utf-8"))
OUT = os.path.join(ILDIZ, "Docs", "Shahar", "gpt")
os.makedirs(OUT, exist_ok=True)
W, H = D["olcham_m"]

RANG = {"turar": "#d9b98c", "kopqavat": "#b08a5e", "savdo": "#e2943b", "ovqat": "#d2603f", "talim": "#4f86c6",
        "sogliq": "#d9476b", "davlat": "#6b5fb5", "madaniyat": "#2a9d8f", "mehmonxona": "#b65fa0",
        "transport": "#708090", "muhandislik": "#8e6c8a", "sanoat": "#8a8f6a", "yordamchi": "#b9b3a6", "nomalum": "#a9b0ab"}
TUR_STD = {"kopqavat": 4, "turar": 1, "yordamchi": 1}


def obb(p):
    """eng kichik buriladigan to'rtburchak: (uzunlik, en, burchak)"""
    best = None
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        c, s = math.cos(ang), math.sin(ang)
        xs = [x * c + y * s for x, y in p]
        ys = [-x * s + y * c for x, y in p]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        if best is None or w * h < best[0] * best[1]:
            best = (w, h, math.degrees(ang))
    w, h, a = best
    return (w, h, a) if w >= h else (h, w, a + 90)


# --- CSV ---
nomli = []
with open(os.path.join(OUT, "binolar.csv"), "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f)
    wr.writerow(["raqam", "nom", "vazifa", "turi", "qavat", "qavat_manba", "balandlik_m", "uzunlik_m", "en_m",
                 "maydon_m2", "markaz_x_m", "markaz_y_m", "burilish_grad", "osm_id"])
    for i, b in enumerate(sorted(D["binolar"], key=lambda b: (b["y"], b["x"])), 1):
        L, E, A = obb(b["p"])
        q = b["qavat"] or TUR_STD.get(b["tur"], 2)
        qh = 2.8 if b["tur"] in ("kopqavat",) else (3.2 if b["tur"] in ("turar", "yordamchi") else 3.6)
        b["_n"] = i
        wr.writerow([i, b["nom"], b["vazifa"], D["turlar"][b["tur"]], q, "OSM" if b["qavat"] else "taxmin",
                     round(q * qh + 0.5, 1), round(L, 1), round(E, 1), b["maydon"], b["x"], b["y"], round(A % 180), b["osm"]])
        if b["nom"]:
            nomli.append(b)

kochalar = {}
for k in D["kochalar"]:
    if k["nom"] and k["sinf"] in ("magistral", "kocha", "tor"):
        L = sum(math.dist(a, c) for a, c in zip(k["chiziq"], k["chiziq"][1:]))
        kochalar.setdefault(k["nom"], [k["sinf"], 0])[1] += L
with open(os.path.join(OUT, "kochalar.csv"), "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f)
    wr.writerow(["nom", "sinf", "uzunlik_m"])
    for n, (s, L) in sorted(kochalar.items(), key=lambda x: -x[1][1]):
        wr.writerow([n, s, round(L)])

# --- SVG xarita ---
P = 40   # chekka
o = []
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 2 * P + 330}" height="{H + 2 * P}" viewBox="{-P} {-P} {W + 2 * P + 330} {H + 2 * P}" font-family="Segoe UI, Arial">')
o.append(f'<rect x="{-P}" y="{-P}" width="{W + 2 * P + 330}" height="{H + 2 * P}" fill="#f4f4f1"/>')
o.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#e7e9e4" stroke="#999"/>')
HUD = {"park": "#c5dfb8", "suv": "#9fc9dc", "maydon": "#ece6d6", "turargoh": "#dcdcdc", "bozor": "#f3dfc1"}
for h in D["hududlar"]:
    if h["tur"] in HUD:
        o.append('<polygon points="%s" fill="%s"/>' % (" ".join(f"{x},{y}" for x, y in h["p"]), HUD[h["tur"]]))
for g in range(0, int(W) + 1, 100):
    o.append(f'<line x1="{g}" y1="0" x2="{g}" y2="{H}" stroke="#000" stroke-opacity=".07"/><text x="{g}" y="-8" font-size="11" text-anchor="middle" fill="#666">{g}</text>')
for g in range(0, int(H) + 1, 100):
    o.append(f'<line x1="0" y1="{g}" x2="{W}" y2="{g}" stroke="#000" stroke-opacity=".07"/><text x="-6" y="{g + 4}" font-size="11" text-anchor="end" fill="#666">{g}</text>')
EN = {"magistral": 20, "kocha": 14, "tor": 7, "xizmat": 4, "piyoda": 2}
for sinf in ("piyoda", "xizmat", "tor", "kocha", "magistral"):
    for k in D["kochalar"]:
        if k["sinf"] == sinf:
            pts = " ".join(f"{x},{y}" for x, y in k["chiziq"])
            o.append(f'<polyline points="{pts}" fill="none" stroke="{"#fff" if sinf != "piyoda" else "#cdbfa8"}" stroke-width="{EN[sinf]}" stroke-linecap="round" stroke-linejoin="round"/>')
for b in D["binolar"]:
    pts = " ".join(f"{x},{y}" for x, y in b["p"])
    o.append(f'<polygon points="{pts}" fill="{RANG.get(b["tur"], "#aaa")}" stroke="#333" stroke-width=".5"/>')
for b in nomli:                                                           # nomli binolar - qizil doirada raqam
    o.append(f'<circle cx="{b["x"]}" cy="{b["y"]}" r="9" fill="#c0392b" stroke="#fff" stroke-width="1.5"/>'
             f'<text x="{b["x"]}" y="{b["y"] + 4}" font-size="10" font-weight="700" fill="#fff" text-anchor="middle">{b["_n"]}</text>')
eng = {}
for k in D["kochalar"]:                                                   # ko'cha nomlari: eng uzun bo'lakda
    if k["nom"] and k["sinf"] in ("magistral", "kocha"):
        for a, c in zip(k["chiziq"], k["chiziq"][1:]):
            L = math.dist(a, c)
            if L > eng.get(k["nom"], (0,))[0]:
                eng[k["nom"]] = (L, a, c)
for n, (L, a, c) in eng.items():
    if L < 70:
        continue
    ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
    ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
    x, y = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
    o.append(f'<text x="{x}" y="{y + 4}" font-size="12" font-weight="600" fill="#333" text-anchor="middle" transform="rotate({ang:.1f} {x} {y})" paint-order="stroke" stroke="#fff" stroke-width="3">{n}</text>')
# o'lchov chizig'i va shimol
o.append(f'<line x1="20" y1="{H - 20}" x2="120" y2="{H - 20}" stroke="#000" stroke-width="3"/><text x="70" y="{H - 28}" font-size="12" text-anchor="middle">100 m</text>')
o.append(f'<text x="{W - 25}" y="30" font-size="20" font-weight="700" text-anchor="middle">N ↑</text>')
# afsona va nomli binolar ro'yxati
lx = W + 25
o.append(f'<text x="{lx}" y="0" font-size="15" font-weight="700">{D["nom"]}</text>')
o.append(f'<text x="{lx}" y="18" font-size="11" fill="#555">{D["tuman"]}, Toshkent · {W}x{H} m · {len(D["binolar"])} bino</text>')
y = 42
for t, nom in D["turlar"].items():
    if any(b["tur"] == t for b in D["binolar"]):
        o.append(f'<rect x="{lx}" y="{y - 9}" width="12" height="12" fill="{RANG[t]}" stroke="#333" stroke-width=".5"/><text x="{lx + 18}" y="{y + 1}" font-size="11">{nom}</text>')
        y += 16
y += 10
o.append(f'<text x="{lx}" y="{y}" font-size="13" font-weight="700">Nomli binolar</text>')
y += 16
for b in nomli:
    o.append(f'<text x="{lx}" y="{y}" font-size="10.5"><tspan font-weight="700" fill="#c0392b">{b["_n"]}</tspan> {b["nom"][:42]}</text>')
    y += 13.5
o.append(f'<text x="{lx}" y="{H + 25}" font-size="9" fill="#777">© OpenStreetMap hissadorlari (ODbL), {D.get("osm_sana", "")[:10]}</text>')
o.append("</svg>")
svg = "\n".join(o)
open(os.path.join(OUT, "xarita.svg"), "w", encoding="utf-8").write(svg)
open(os.path.join(OUT, "xarita.html"), "w", encoding="utf-8").write(
    '<!doctype html><meta charset="utf-8"><style>body{margin:0}</style>' + svg)
print("OK", len(D["binolar"]), "bino,", len(nomli), "nomli,", len(kochalar), "ko'cha ->", OUT, "| svg", W + 2 * P + 330, "x", H + 2 * P)
