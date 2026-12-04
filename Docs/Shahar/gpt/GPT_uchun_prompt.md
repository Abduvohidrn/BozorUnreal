# ChatGPT'ga xaritani berish

ChatGPT'ga shu 3 ta faylni yuklang: `xarita.png`, `binolar.csv`, `kochalar.csv`, keyin quyidagi matnni yuboring.

```text
Ilova qilingan fayllar - o'zim yasayotgan 3D o'yin (Unreal Engine 5.8, avval kompyuter, keyin telefon) uchun Toshkentdagi haqiqiy hudud: Uchtepa tumani, Farhod bozori va atrofi, 1255 x 1216 m, 361 ta bino. Ma'lumot OpenStreetMap'dan.

- xarita.png - yuqoridan ko'rinish. Binolar vazifasi bo'yicha rangli (afsona o'ngda), nomli binolar qizil doirada raqam bilan, o'ng tomonda raqamlar ro'yxati. Chekkadagi sonlar - metr. Shimol tepada. 100 m o'lchov chizig'i chap pastda.
- binolar.csv - har bir bino: raqam (xaritadagi qizil raqam bilan bir xil), nom, vazifa, turi, qavat (qavat_manba = OSM yoki taxmin), balandlik_m, uzunlik_m va en_m (eng kichik o'ralgan to'rtburchak), maydon_m2, markaz_x_m / markaz_y_m (0,0 - shimoli-g'arbiy burchak, x sharqqa, y JANUBGA o'sadi), burilish_grad, osm_id.
- kochalar.csv - nomli ko'chalar va uzunligi.

Asosiy binolar turlari: 4-5-9 qavatli sovet panel uylari (Chilonzor uslubi), bir qavatli hovli uylar, 2 qavatli do'konlar, maktab va bog'chalar, Farhod bozori, Scopus savdo markazi, Oazis to'yxonasi, Cho'pon ota maqbarasi.

Avval fayllarni o'qib, hududni qisqacha tasvirlab ber: qaysi joyda nima bor, ko'chalar, eng katta binolar. Keyin men senga vazifa beraman.
```

## Keyingi vazifalar uchun misollar
- "binolar.csv bo'yicha har bino uchun Unreal'da joylash jadvalini tuz: X = markaz_x_m*100, Y = markaz_y_m*100 sm, Z burilish = burilish_grad."
- "O'yinchi Farhod bozoridan (163/183) avtobus bekatigacha yuradigan 3 ta qiziqarli yo'l taklif qil."
- "Har bino turi uchun nechta 3D model kerakligini hisobla va eng ko'p takrorlanadigan 10 tasini ayt."
- "Hududni 200 m li kataklarga bo'lib, har katakda nechta bino va qaysi turlar borligini jadval qil."
