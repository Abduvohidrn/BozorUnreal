"""Gulzor mahallasi xaritasini PDF qiladi: 1-sahifa - raqamli xarita + chekkada raqamlar ro'yxati,
2-sahifa - o'yinda vazifasi bor joylar jadvali.
python Scripts/mahalla_pdf.py   ->  Docs/Mahalla/Mahalla_xaritasi.pdf (Edge/Chrome headless bilan)
"""
import html
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

ILDIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPKA = os.path.join(ILDIZ, "Docs", "Mahalla")
D = json.load(open(os.path.join(PAPKA, "shahar.json"), encoding="utf-8"))
W, H = D["olcham_m"]
RANG = {"turar": "#d9b98c", "kopqavat": "#b08a5e", "savdo": "#e2943b", "ovqat": "#d2603f", "talim": "#4f86c6",
        "sogliq": "#d9476b", "davlat": "#6b5fb5", "madaniyat": "#2a9d8f", "transport": "#708090",
        "yordamchi": "#b9b3a6", "nomalum": "#7fb069"}
HUD = {"park": "#c5dfb8", "maydon": "#ece6d6", "turargoh": "#dcdcdc", "suv": "#9fc9dc"}
e = html.escape
nr = lambda b: int(b["id"][1:])
nom = lambda b: b["nom"] or b["vazifa"]

# ---------- SVG xarita ----------
P = 8
shahar = D["shahar_konteksti"]
west, north, east, south = shahar["chegara_m"]
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{west - P} {north - P} {east - west + 2 * P} {south - north + 2 * P}" class="xarita">',
     f'<rect x="{west}" y="{north}" width="{east-west}" height="{south-north}" fill="#eceeea" stroke="#afb6ae" stroke-width=".55"/>',
     f'<rect x="0" y="0" width="{W}" height="{H}" fill="#e9ebe6" stroke="#999" stroke-width=".4"/>']
for h in D["hududlar"]:
    o.append('<polygon points="%s" fill="%s"/>' % (" ".join(f"{x},{y}" for x, y in h["p"]), HUD.get(h["tur"], "#ddd")))
for h in shahar["hududlar"]:
    pts = " ".join(f"{x},{y}" for x, y in h["p"])
    o.append(f'<polygon points="{pts}" fill="{HUD[h["tur"]]}"/>')
for g in range(0, W + 1, 50):
    o.append(f'<line x1="{g}" y1="0" x2="{g}" y2="{H}" stroke="#000" stroke-opacity=".06" stroke-width=".3"/>')
for g in range(0, H + 1, 50):
    o.append(f'<line x1="0" y1="{g}" x2="{W}" y2="{g}" stroke="#000" stroke-opacity=".06" stroke-width=".3"/>')
for b in shahar["binolar"]:
    pts = " ".join(f"{x},{y}" for x, y in b["p"])
    o.append(f'<polygon points="{pts}" fill="#a8aaa2" stroke="#858b81" stroke-width=".32"/>')
for k in shahar["kochalar"]:
    if k["sinf"] == "piyoda":
        continue
    pts = " ".join(f"{x},{y}" for x, y in k["chiziq"])
    o.append(f'<polyline points="{pts}" fill="none" stroke="#aeb9be" stroke-width="{k["en"] + 1.4}" stroke-linejoin="round"/>')
for k in shahar["kochalar"]:
    pts = " ".join(f"{x},{y}" for x, y in k["chiziq"])
    if k["sinf"] == "piyoda":
        o.append(f'<polyline points="{pts}" fill="none" stroke="#9b7440" stroke-width=".95" stroke-dasharray="2 1.2"/>')
    else:
        rang = {"magistral": "#d8e4ea", "kocha": "#e0e8ec", "tor": "#f5f7f6", "xizmat": "#f5f7f6"}[k["sinf"]]
        o.append(f'<polyline points="{pts}" fill="none" stroke="{rang}" stroke-width="{k["en"]}" stroke-linejoin="round"/>')
for k in shahar["kochalar"]:
    if k["yorliq"]:
        x, y, rot = k["yorliq"]
        o.append(f'<text x="{x}" y="{y + 1.4}" transform="rotate({rot} {x} {y})" class="kocha shahar">{e(k["nom"])}</text>')
for sinf in ("piyoda", "xizmat", "tor", "kocha", "magistral"):
    for k in D["kochalar"]:
        if k["sinf"] == sinf:
            pts = " ".join(f"{x},{y}" for x, y in k["chiziq"])
            rang = "#d8e4ea" if sinf == "magistral" else "#fff"
            fill = 'stroke="#9b7440" stroke-width=".95" stroke-dasharray="2 1.2"' if sinf == "piyoda" else f'stroke="{rang}" stroke-width="{k["en"]}"'
            o.append(f'<polyline points="{pts}" fill="none" {fill} stroke-linecap="butt" stroke-linejoin="round"/>')
for k in D["piyoda_otishlari"]:
    pts = " ".join(f"{x},{y}" for x, y in k["chiziq"])
    o.append(f'<polyline points="{pts}" fill="none" stroke="#435e55" stroke-width="2.25" stroke-dasharray=".8 1"/>')
o.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="none" stroke="#326854" stroke-width="1.25" stroke-dasharray="4 3" opacity=".75"/>')
for b in D["binolar"]:
    if "uchastka" in b:
        pts = " ".join(f"{x},{y}" for x, y in b["uchastka"])
        o.append(f'<polygon points="{pts}" fill="#f3e8d4" stroke="#aa9679" stroke-width=".42"/>')
    o.append('<polygon points="%s" fill="%s" stroke="#333" stroke-width=".35"/>' % (
        " ".join(f"{x},{y}" for x, y in b["p"]), RANG.get(b["tur"], "#aaa")))
for k in D["kochalar"]:                                                       # ko'cha nomlari
    (x1, y1), (x2, y2) = k["chiziq"][0], k["chiziq"][-1]
    if k["sinf"] in ("piyoda", "xizmat"):
        continue
    x, y = (x1 + x2) / 2, (y1 + y2) / 2
    rot = 90 if x1 == x2 else 0
    if k["nom"] == "Navro'z ko'chasi":
        x = 75
    o.append(f'<text x="{x}" y="{y + 1.4}" transform="rotate({rot} {x} {y})" class="kocha">{e(k["nom"])}</text>')
for b in D["binolar"]:
    c = "#c0392b" if b["ichida"] else "#7d8480"
    o.append(f'<circle cx="{b["x"]}" cy="{b["y"]}" r="3.6" fill="{c}" stroke="#fff" stroke-width=".6"/>'
             f'<text x="{b["x"]}" y="{b["y"] + 1.35}" class="nr">{nr(b)}</text>')
o.append(f'<line x1="{east - 58}" y1="{south + 4}" x2="{east - 8}" y2="{south + 4}" stroke="#222" stroke-width="1.2"/>'
         f'<text x="{east - 33}" y="{south + 1}" class="olchov">50 m</text>')
o.append(f'<text x="{east - 2}" y="{north + 6}" class="shimol">N ↑</text></svg>')
svg = "\n".join(o)

# ---------- ro'yxat va jadval ----------
def royxat_izohi(b):
    izoh = [b["vazifa"]] if b["nom"] else []
    if b["tur"] == "kopqavat":
        izoh.append(f'{b["qavat"]} qavat')
    return f' <small>· {e(" · ".join(izoh))}</small>' if izoh else ""


royxat = "".join(f'<li><span class="b {"oyin" if b["ichida"] else ""}">{nr(b)}</span>'
                 f'{e(nom(b))}{royxat_izohi(b)}</li>' for b in D["binolar"])
qatorlar = "".join(
    f'<tr><td class="c"><span class="b oyin">{nr(b)}</span></td><td><b>{e(nom(b))}</b><br><small>{e(b["vazifa"])}'
    f'{" · " + e(b["manzil"]) if b["manzil"] else ""}</small></td><td>{"<br>".join(e(r) for r in b["ichida"])}</td></tr>'
    for b in D["binolar"] if b["ichida"])
legend = "".join(f'<span><i style="background:{RANG[t]}"></i>{e(n)}</span>' for t, n in D["turlar"].items()
                 if any(b["tur"] == t for b in D["binolar"]))

sahifa = f"""<!doctype html><html lang="uz"><head><meta charset="utf-8"><title>Gulzor mahallasi xaritasi</title>
<style>
@page {{ size: A4 landscape; margin: 10mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1d2421; margin: 0; }}
.sahifa {{ height: 190mm; display: grid; grid-template-columns: 1fr 78mm; gap: 6mm; page-break-after: always; }}
.sahifa:last-child {{ page-break-after: auto; }}
h1 {{ font-size: 17pt; margin: 0 0 1mm; }}
.sub {{ font-size: 8.5pt; color: #555; margin: 0 0 2mm; }}
.xarita {{ display: block; width: 100%; height: 153mm; }}
.xarita .nr {{ font-size: 4.2px; font-weight: 700; fill: #fff; text-anchor: middle; }}
.xarita .kocha {{ font-size: 4.5px; fill: #3a4944; text-anchor: middle; font-style: italic; }}
.xarita .shahar {{ font-size: 5.8px; font-weight: 600; font-style: normal; }}
.xarita .olchov {{ font-size: 5.4px; text-anchor: middle; }}
.xarita .shimol {{ font-size: 7px; font-weight: 700; text-anchor: end; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 1mm 4mm; font-size: 7.5pt; }}
.legend i {{ display: inline-block; width: 3mm; height: 3mm; margin-right: 1mm; vertical-align: -.4mm; border: .2mm solid #333; }}
.legend .chegara {{ width: 4mm; height: 0; vertical-align: middle; border: 0; border-top: .5mm dashed #326854; }}
.legend .piyoda {{ width: 4mm; height: 0; vertical-align: middle; border: 0; border-top: .5mm dashed #9b7440; }}
.legend .otish {{ width: 4mm; height: 0; vertical-align: middle; border: 0; border-top: .7mm dotted #435e55; }}
.yon h2 {{ font-size: 11pt; margin: 0 0 1.5mm; }}
.yon p {{ font-size: 7.5pt; color: #555; margin: 0 0 2mm; }}
ol {{ list-style: none; margin: 0; padding: 0; columns: 1; font-size: 7.6pt; line-height: 1.32; }}
li {{ break-inside: avoid; margin-bottom: .4mm; }}
.b {{ display: inline-block; min-width: 5.2mm; text-align: center; font-weight: 700; color: #fff; background: #7d8480;
      border-radius: 3mm; margin-right: 1.5mm; font-size: 7pt; padding: 0 .8mm; }}
.b.oyin {{ background: #c0392b; }}
small {{ color: #666; }}
table {{ width: 100%; border-collapse: collapse; font-size: 8.5pt; }}
th, td {{ border-bottom: .2mm solid #ccc; padding: 1.4mm 2mm; text-align: left; vertical-align: top; }}
th {{ font-size: 8pt; color: #555; text-transform: uppercase; letter-spacing: .03em; }}
td.c {{ width: 10mm; }}
.jadval {{ grid-column: 1 / -1; }}
</style></head><body>
<div class="sahifa">
  <div>
    <h1>Gulzor mahallasi · Toshkent</h1>
    <p class="sub">Shahar ichidagi xayoliy mahalla · {W} × {H} m o'yin hududi · {east-west} × {south-north} m umumiy ko'rinish</p>
    {svg}
    <div class="legend"><span><i class="chegara"></i>Mahalla chegarasi</span><span><i style="background:#a8aaa2"></i>Shahar foni</span><span><i class="piyoda"></i>Piyoda yo'lagi</span><span><i class="otish"></i>Piyodalar o'tishi</span>{legend}</div>
  </div>
  <div class="yon">
    <h2>Binolar raqami</h2>
    <p>Qizil - o'yinda vazifasi bor joy, kulrang - fon binosi.</p>
    <ol>{royxat}</ol>
  </div>
</div>
<div class="sahifa" style="display:block">
  <h1>O'yindagi joylar va vazifalari</h1>
  <p class="sub">1-10 bosqich: bola ota-onasining ro'yxati bilan xarid qiladi va savdolashishni o'rganadi ·
    11-bosqichdan: do'kon, apteka, bozorda ishlaydi · yakunda o'z do'konini ochadi</p>
  <table><tr><th>№</th><th>Joy</th><th>O'yindagi vazifasi</th></tr>{qatorlar}</table>
</div>
</body></html>"""
hp = os.path.join(PAPKA, "Mahalla_xaritasi_pdf.html")
Path(hp).write_text(sahifa, encoding="utf-8")
pdf = Path(PAPKA) / "Mahalla_xaritasi.pdf"
staged = pdf.with_name("Mahalla_xaritasi.render.pdf")
browser_errors = []
with tempfile.TemporaryDirectory(prefix="mahalla_pdf_") as profile:
    for browser in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if not os.path.exists(browser):
            continue
        result = subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run",
                                 f"--user-data-dir={profile}", "--no-pdf-header-footer",
                                 f"--print-to-pdf={staged}", Path(hp).as_uri()],
                                timeout=120, capture_output=True)
        for _ in range(20):
            if staged.is_file() and staged.stat().st_size > 0:
                staged.replace(pdf)
                break
            time.sleep(.25)
        else:
            browser_errors.append(result.stderr.decode(errors="replace"))
            continue
        break
    else:
        raise RuntimeError("PDF chop etilmadi.\n" + "\n".join(browser_errors))
print("PDF:", pdf, pdf.stat().st_size)
