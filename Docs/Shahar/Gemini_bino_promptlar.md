# Farhod bozori hududi: binolar rasmi uchun Gemini promptlari

Hududda 361 ta bino bor (`Docs/Shahar/shahar.json`). Ularning ~300 tasi bir-biriga o'xshash: panel uylar, hovli uylar,
do'konlar. Shuning uchun:
- **A bo'lim**: 12 ta **andoza** (bir andoza = o'nlab bino). Har biriga 2-3 xil variant so'rang.
- **B bo'lim**: 24 ta **nomli bino**, har biri alohida.

**Qanday ishlatish:**
1. Gemini'da yangi chat oching va avval **UMUMIY USLUB** blokini yuboring: "Shu uslubni keyingi hamma rasmlarda saqla" deb.
2. Keyin promptlarni bittadan yuboring. Har prompt bitta rasm beradi.
3. Nomli binoning haqiqiy surati bo'lsa (o'zingiz olgan yoki Yandex panorama skrinshoti), uni prompt bilan birga yuboring va
   "make it look like this photo" qo'shing. Busiz Gemini haqiqiy binoni bilmaydi, faqat ta'rifdan o'ylab topadi.
4. Rasmlarni `Docs/Shahar/andoza/gemini/` ga prompt raqami bilan saqlang (masalan `A01_1.png`).

Promptlar inglizcha: rasm modellari inglizcha ta'rifni aniqroq tushunadi.

---

## UMUMIY USLUB (har chat boshida bir marta)

```text
You are generating reference images of real buildings in Tashkent, Uzbekistan (Uchtepa district, near Farhod bazaar, Chilonzor-style Soviet microdistrict) for a 3D game. Keep this style for every image I ask for:
- Photorealistic, one single building, fully visible from roof to ground, nothing cropped.
- Three-quarter view from street level at a slight elevation (about 10 m), showing the long front facade and one short side.
- Plain light grey studio background, flat ground plane with a thin concrete sidewalk. No people, no cars, no trees in front, no text overlays, no watermark.
- Soft overcast daylight, neutral colors, no dramatic shadows, no wet surfaces.
- Real Central Asian post-Soviet details: seismic-zone construction, air conditioner boxes on facades, satellite dishes, enclosed and glazed balconies of different styles, metal window grilles on low floors, yellow gas pipes along facades, small hand-painted shop signs in Uzbek Latin script.
- Correct real-world proportions: floor height about 2.8 m for apartments, 3.5 m for public buildings.
- Image aspect ratio 16:9.
```

---

## A. Andozalar (takrorlanadigan binolar)

### A01. 4 qavatli panel uy — 103 ta bino (eng ko'p)
```text
A 4-storey Soviet panel apartment block typical of Tashkent Chilonzor/Uchtepa, built in the 1970s. Long and narrow: about 60 m long, 13 m deep, 12 m tall. Flat roof with a low parapet. Facade of light beige and white concrete panels with visible panel seams, three to four entrance doors (podyezd) with small concrete canopies on one side. Rows of identical windows, many balconies glazed by residents in different ways (white plastic, old wooden frames, aluminium), some open balconies with laundry. Air conditioners and satellite dishes scattered on the facade. Ground-floor windows with metal grilles.
```
Variantlar: "with turquoise and white mosaic tiles", "pale yellow painted panels", "with a small shop converted on the ground floor".

### A02. 5 qavatli panel uy — 18 ta
```text
A 5-storey Tashkent panel apartment building, about 74 m long, 13 m deep, 15 m tall, flat roof with parapet. White ceramic tile facade with vertical stripes of turquoise square tiles between window columns, enclosed loggias painted pink and light blue stacked vertically. Four entrances with concrete canopies, steps and a small ramp. Typical late-Soviet seismic design, worn but cared for.
```

### A03. 9 qavatli panel uy — 17 ta
```text
A 9-storey Tashkent panel apartment building (Chilonzor style), about 65 m long, 13 m deep, 27 m tall. Grey and white square tile facade with turquoise checkerboard tile accents, vertical stacks of pink enclosed loggias, decorative concrete sun-shading grilles on staircase windows, lift machine room on the roof, two entrances with concrete canopies. Many air conditioners and satellite dishes.
```

### A04. 6-8 qavatli uy — 8 ta
```text
A 7-storey residential building in Tashkent from the 1980s, about 50 m long and 14 m deep, 21 m tall. Light cream facade with horizontal bands, wide glazed loggias with wavy patterned concrete balustrades (typical Tashkent style), ground floor with shop windows and signs. Flat roof.
```

### A05. Hovli uy (bir qavatli) — 65 ta
```text
A one-storey traditional Tashkent courtyard house (hovli) facing the street, about 12 m wide and 9 m deep. Plastered walls painted off-white or pale yellow, raised concrete plinth, four windows with white frames and black metal grilles, small triangular decorative pediments above the windows, low-pitched hip roof covered with grey corrugated asbestos slate sheets, brick chimney. Next to the house a 2.5 m plastered street wall with a blue double metal gate. A yellow gas pipe runs along the facade at 3 m height on metal brackets.
```
Variantlar: "two-storey version with a balcony over the gate", "brick house with green gate", "older house with peeling plaster".

### A06. 2 qavatli do'kon binosi — 31 ta
```text
A 2-storey small commercial building on a busy Tashkent street, about 20 m long and 12 m deep. Ground floor fully glazed shop fronts with metal roller shutters partly open, colorful shop signs in Uzbek Latin script (grocery, mobile phones, clothes), upper floor with offices and small windows. Facade of composite aluminium panels in white and grey, flat roof with air conditioner units.
```

### A07. 4-5 qavatli savdo-idora binosi — 12 ta
```text
A 4-storey modern commercial and office building in Tashkent, about 30 m long, 18 m deep. Ground floor glass storefronts, upper floors with blue-tinted glass ribbon windows and beige stone-look panels, main entrance with a glass canopy and the shop name sign. Flat roof with a technical box.
```

### A08. Kichik kafe / choyxona / nonvoyxona — 13 ta
```text
A small one-storey cafe and tea house (choyxona) in Tashkent, about 15 m long and 10 m deep. Plastered walls, large windows, a covered terrace with wooden tapchan platforms (low raised seating) under a metal canopy, a tandir clay oven by the entrance, a simple sign "CHOYXONA" in Latin letters. Flat roof.
```

### A09. Tipik maktab binosi — 7 ta
```text
A typical Soviet-era 3-storey school building in Tashkent, L-shaped, main wing about 80 m long and 16 m deep. Light brick and white plaster facade, long rows of large classroom windows, a separate single-storey gym wing with high windows, main entrance with a concrete portico and a sign "189-MAKTAB", schoolyard fence.
```

### A10. Bolalar bog'chasi — 4 ta
```text
A two-storey Soviet kindergarten (bog'cha) in Tashkent, about 50 m by 36 m, H-shaped plan, with several separate group entrances, each with its own small canopy. Pale yellow plaster, colorful painted window frames, a fenced green yard with playground pavilions. Flat roof.
```

### A11. 5-6 qavatli davlat idorasi / poliklinika — 8 ta
```text
A 5-storey late-Soviet public building in Tashkent (government office or polyclinic), about 50 m long, 18 m deep. Modernist facade with vertical concrete fins acting as sun breakers in front of the windows (typical of 1970s Tashkent architecture), a glass entrance hall on the ground floor, flagpole, steps and ramp. Flat roof.
```

### A12. Garajlar va yordamchi binolar — 2+ ta
```text
A row of 10 single-storey metal and brick garages typical of a Tashkent microdistrict courtyard, each 3 m wide, 6 m deep, painted metal doors in different faded colors, flat roof with tar paper, some doors open showing old Lada cars and junk.
```

---

## B. Nomli binolar (har biri alohida)

Agar haqiqiy surat bo'lsa, birga yuboring. O'lchamlar OSM konturidan olingan (uzunlik x en, qavat).

| # | Bino | Prompt |
|---|---|---|
| B01 | **Farhod bozori** (246 x 144 m) | `The main covered building of Farhod bazaar in Tashkent: a huge low market hall about 246 m by 144 m, one to two storeys, steel frame with arched and pitched metal roofs with skylights, open sides with rows of produce stalls, a main entrance gate with a large sign "FARHOD BOZORI", Uzbek ornamental details on the gate.` |
| B02 | Farhod bozori kirish darvozasi (17 x 5 m) | `The entrance gate pavilion of Farhod bazaar in Tashkent, 17 m wide, decorative arch with blue and turquoise tile ornaments, sign "FARHOD BOZORI", metal gates.` |
| B03 | Farhod yarmarkasi (15 x 6 m, 1 qavat) | `A one-storey fair pavilion "FARHOD YARMARKASI" in Tashkent, 15 m long, with stalls under a metal canopy and a bright sign.` |
| B04 | Avtoehtiyot qismlar bozori (86 x 75 m) | `A car spare parts market in Tashkent, about 86 m by 75 m: rows of small one-storey container-like shops with roller shutters and signs (avtoehtiyot qismlar), a central covered aisle with a corrugated metal roof.` |
| B05 | **Scopus mall** (214 x 74 m, 5 qavat) | `A modern 5-storey shopping mall in Tashkent, about 214 m long and 74 m deep, glass curtain wall facade with large vertical LED advertising screens, the name "SCOPUS" on top, grand glass entrance, parking in front.` |
| B06 | Atlant do'koni (49 x 17 m, 3 qavat) | `A 3-storey department store "ATLANT" in Tashkent, 49 m long, glass ground floor, composite panel facade with the store logo.` |
| B07 | Mebel do'konlari (38 x 17 m va 18 x 17 m) | `A furniture store building in Tashkent, 2 to 4 storeys, big display windows showing sofas, sign "MEBEL" in Latin letters.` |
| B08 | **Oazis restorani** (121 x 81 m, 4 qavat) | `A large 4-storey restaurant and wedding hall (to'yxona) "OAZIS" in Tashkent, about 121 m by 81 m, ornate facade with columns, golden lighting details, large arched windows, a wide stair entrance — typical Uzbek banquet hall style.` |
| B09 | Xan kafe (23 x 12 m) | `A small modern cafe "XAN" in Tashkent, 23 m long, one storey, wood and dark metal facade, big windows, summer terrace.` |
| B10 | Chempion osh (17 x 11 m) | `A small plov restaurant "CHEMPION OSH" in Tashkent, one storey, big kazan cauldrons visible under a canopy by the entrance, steam, simple bright sign.` |
| B11 | **Cho'pon ota maqbarasi** (7 x 7 m) | `The Chopon-ota mausoleum in Tashkent: small baked brick mausoleum about 7 m square, front portal with a pointed arch niche and a wooden door, two corner minarets with ribbed brick bands topped by small silver scale-patterned domes with crescents, a larger silver scale-patterned dome behind, surrounded by a cemetery wall.` (Docs/Shahar/andoza/Chopon-ota_mausoleum_in_Tashkent.jpg ni birga yuboring) |
| B12 | **UzGUMYa** (210 x 108 m, 6 qavat) | `The large 6-storey university building of the Uzbekistan State University of World Languages in Tashkent, campus complex about 210 m by 108 m, late-Soviet modernist architecture with long horizontal window bands, a main entrance with tall columns and the university name, inner courtyard.` |
| B13 | 2-ingliz filologiya fakulteti (121 x 85 m, 3 qavat) | `A 3-storey university faculty building in Tashkent, about 121 m by 85 m around a courtyard, white and beige facade, rows of tall windows, main entrance with a sign "INGLIZ FILOLOGIYASI FAKULTETI".` |
| B14 | Toshkent iqtisodiyot va texnologiyalar universiteti (135 x 69 m, 3 qavat) | `A modern private university building in Tashkent, 3 storeys, 135 m long, glass and white composite panel facade, the university name on top, plaza with flagpoles in front.` |
| B15 | Wise School (93 x 84 m, 3 qavat) | `A modern private school "WISE SCHOOL" in Tashkent, 3 storeys, colorful facade panels, big windows, fenced sports field.` |
| B16 | 189-maktab (78 x 52 m, 3 qavat) | `A Soviet-era 3-storey public school "189-MAKTAB" in Tashkent, 78 m long, white and light brick facade, renovated with new plastic windows, entrance portico, schoolyard with a flag.` |
| B17 | 283-maktab (34 x 16 m, 4 qavat) | `A 4-storey school building "283-MAKTAB" in Tashkent, 34 m long, renovated facade in light yellow, plastic windows.` |
| B18 | 341- va 328-bolalar bog'chalari | `A renovated Soviet kindergarten in Tashkent, 2 storeys, about 55 m by 50 m, pastel colors, sign "341-SON DMTT", playground in the fenced yard.` |
| B19 | LOLA (o'quv binolari, 4 ta, 40 x 13 m, 1-2 qavat) | `A group of long 1–2 storey educational buildings "LOLA" in Tashkent, each about 40 m by 13 m, simple plastered facades, many windows, connected by a covered walkway.` |
| B20 | Musiqa maktabi (30 x 13 m) | `A small children's music school in Tashkent, 2 storeys, 30 m long, decorative facade with musical notes ornament, sign "BOLALAR MUSIQA MAKTABI".` |
| B21 | ATS 274/275 (53 x 18 m, 5 qavat) | `A 5-storey Soviet telephone exchange building (ATS) in Tashkent, 53 m long, almost windowless concrete facade with narrow vertical windows and antennas on the roof.` |
| B22 | TTJ yotoqxonalari (2 ta, 87 x 16 m, 4 qavat) | `A long 4-storey student dormitory (TTJ) in Tashkent, about 90 m long and 15 m deep, plain plastered facade, many small windows, balconies with laundry, one central entrance.` |
| B23 | Fonon zargarlik zavodi (83 x 54 m, 3 qavat) | `A 3-storey jewelry factory "FONON" in Tashkent, 83 m by 54 m, industrial Soviet building with renovated glass entrance, company sign, fenced territory with a guard booth.` |
| B24 | Registon binosi (47 x 14 m, 3 qavat) | `A 3-storey commercial building named "REGISTON" in Tashkent, 47 m long, facade with Uzbek ornamental arches and blue tile accents, shops on the ground floor.` |

---

### Rasmlar tayyor bo'lgach

- Ularni andoza sifatida modellashtiramiz: `Scripts/shahar_qur.py` dagi fasad turlarini rasmlar bo'yicha aniqlashtiramiz
  (rang, plitka, lodjiya uslubi), nomli binolarni esa alohida "qahramon" model qilamiz.
- Gemini rasmlari o'ylab topilgan: haqiqiy bino bilan farq qilishi mumkin. Aniq o'xshashlik kerak bo'lsa, haqiqiy surat eng yaxshi andoza.
