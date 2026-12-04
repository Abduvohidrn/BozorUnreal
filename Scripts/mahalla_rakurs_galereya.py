"""Build an offline gallery and ZIP from the rendered Gulzor elevations."""

import json
import struct
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


HOME = Path(__file__).resolve().parents[1] / "Docs" / "Mahalla"
IMAGE_FOLDER = "Beshta_rakurs"
VIEWS = (("old", "Old"), ("orqa", "Orqa"), ("ong", "O‘ng"), ("chap", "Chap"), ("tepa", "Tepa"))


def jpeg_size(file):
    with file.open("rb") as stream:
        assert stream.read(2) == b"\xff\xd8", file
        while stream.read(1) == b"\xff":
            marker = stream.read(1)
            size = int.from_bytes(stream.read(2), "big")
            if marker in (b"\xc0", b"\xc1", b"\xc2"):
                _, height, width = struct.unpack(">BHH", stream.read(5))
                return width, height
            assert size >= 2, file
            stream.seek(size - 2, 1)
    raise ValueError(f"No JPEG dimensions in {file}")


def gallery(data):
    names = data["turlar"]
    records = [[b["id"], b["nom"] or b["vazifa"], names[b["tur"]], b["qavat"]]
               for b in data["binolar"]]
    rows = json.loads((HOME / "Gulzor_Toshkent_namunalari.json").read_text(encoding="utf-8"))
    references = {place: [row["name"],row["url"],row["detail"]]
                  for row in rows for place in row["ids"].split()}
    assert sorted(place for row in rows for place in row["ids"].split()) == sorted(b[0] for b in records)
    payload = json.dumps({"records": records, "views": VIEWS, "folder": IMAGE_FOLDER, "references": references},
                         ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return HTML.replace("__MAHALLA_DATA__", payload)


def main():
    data = json.loads((HOME / "shahar.json").read_text(encoding="utf-8"))
    expected = [HOME / IMAGE_FOLDER / b["id"] / f'{b["id"]}_{key}.jpg'
                for b in data["binolar"] for key, _ in VIEWS]
    assert len(data["binolar"]) == 38
    assert len(set(expected)) == 190 and set(expected) == set((HOME / IMAGE_FOLDER).glob("*/*.jpg"))
    for file in expected:
        assert jpeg_size(file) == (720,480), file
        assert file.stat().st_size > 3000, file
    page = HOME / "Gulzor_besh_rakurs.html"
    page.write_text(gallery(data), encoding="utf-8")
    archive = HOME / "Gulzor_190_rasm.zip"
    with ZipFile(archive, "w", ZIP_STORED) as bundle:
        for file in (page, *expected):
            bundle.write(file, file.relative_to(HOME))
    with ZipFile(archive) as bundle:
        assert len(bundle.namelist()) == 191 and bundle.testzip() is None
    print(f"Verified {len(expected)} 720×480 images, {page.name}, and {archive.name}")


HTML = """<!doctype html>
<html lang="uz">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gulzor mahallasi — besh rakurs</title>
<style>
:root { color-scheme: light; font-family: Inter, "Segoe UI", sans-serif; color:#182c27; background:#f6f5ef; }
* { box-sizing:border-box; }
body { margin:0; }
main { width:min(1510px,100%); margin:auto; padding:24px clamp(17px,4vw,64px) 42px; }
header, .building { display:flex; align-items:baseline; justify-content:space-between; gap:18px; flex-wrap:wrap; }
header { padding-bottom:20px; border-bottom:1px solid #c9d1c9; }
h1, h2, p { margin:0; }
h1 { font-size:clamp(26px,4vw,44px); letter-spacing:-.045em; line-height:1.05; }
h2 { font-size:clamp(22px,3vw,32px); letter-spacing:-.03em; }
.lead,.meta { color:#475d55; font-size:.91rem; line-height:1.5; }
.layout { display:grid; grid-template-columns:242px minmax(0,1fr); gap:clamp(18px,3vw,40px); padding-top:22px; }
aside { min-width:0; }
input { width:100%; border:1px solid #aab8ad; background:#fffdf8; color:inherit; padding:11px 10px; border-radius:6px; font:inherit; }
nav { display:grid; align-content:start; gap:4px; margin-top:10px; padding-right:6px; max-height:72vh; overflow:auto; }
button,.view { color:inherit; font:inherit; }
button { border:0; background:none; text-align:left; cursor:pointer; }
nav button { display:grid; grid-template-columns:36px auto; gap:8px; padding:8px; border-radius:5px; line-height:1.25; }
nav button:hover { background:#e7ede5; }
nav button[aria-current="true"] { background:#183f35; color:#fffdf8; }
.id { font-size:.76rem; font-variant-numeric:tabular-nums; letter-spacing:.04em; color:inherit; opacity:.82; padding-top:2px; }
.building { margin-bottom:16px; }
.reference { margin:0 0 16px; line-height:1.55; }
.photos { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }
figure { padding:0; margin:0; border:1px solid #c4cdc4; border-radius:8px; overflow:hidden; background:#fffdf8; }
figure button { display:block; width:100%; padding:0; }
img { width:100%; height:auto; aspect-ratio:3/2; display:block; background:#c8ccca; }
figcaption { padding:9px 10px; display:flex; justify-content:space-between; gap:6px; align-items:baseline; font-size:.88rem; }
a { color:#255b49; text-underline-offset:3px; }
button:focus-visible,a:focus-visible,input:focus-visible { outline:2px solid #a56022; outline-offset:2px; }
dialog { border:1px solid #bac8bf; border-radius:10px; padding:12px; background:#f6f5ef; color:inherit; width:min(760px, 95vw); }
dialog::backdrop { background:#10211dc4; }
dialog .close { display:flex; justify-content:space-between; align-items:center; margin:2px 0 8px; }
.close button { border:1px solid #bcc9bf; border-radius:4px; padding:4px 10px; }
@media(max-width:850px) { .layout { grid-template-columns:186px minmax(0,1fr); gap:14px; } .photos { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media(max-width:570px) { .layout { grid-template-columns:1fr; } nav { max-height:155px; grid-template-columns:1fr 1fr; } figcaption { font-size:.78rem; padding:6px; } }
</style>
<main>
  <header>
    <div><h1>Gulzor binolari</h1><p class="lead">38 obyekt · 190 rasm</p></div>
    <p class="lead">Toshkentdagi real namunalarga asoslangan Gulzor maketlari.</p>
  </header>
  <div class="layout">
    <aside>
      <input id="query" type="search" aria-label="Bino qidirish" placeholder="Raqam, nom yoki tur">
      <nav id="buildings" aria-label="Binolar ro‘yxati"></nav>
    </aside>
    <section aria-label="Bino rasmlari">
      <div class="building"><h2 id="title"></h2><p id="meta" class="meta"></p></div>
      <p id="reference" class="meta reference"></p>
      <div class="photos" id="photos"></div>
    </section>
  </div>
</main>
<dialog id="zoom">
  <div class="close"><b id="zoom-title"></b><form method="dialog"><button aria-label="Rasmni yopish">Yopish</button></form></div>
  <img id="zoom-image" alt="">
</dialog>
<script type="application/json" id="data">__MAHALLA_DATA__</script>
<script>
const data = JSON.parse(document.querySelector("#data").textContent);
const nav = document.querySelector("#buildings");
const photos = document.querySelector("#photos");
const query = document.querySelector("#query");
const modal = document.querySelector("#zoom");
const clean = value => value.toLowerCase().replace(/['’‘ʻ]/g, "");
let active = data.records[0][0];

function showImages() {
  const [id, name, group, stories] = data.records.find(record => record[0] === active);
  document.querySelector("#title").textContent = id + " · " + name;
  document.querySelector("#meta").textContent = [group, group === "Transport" ? "" : stories + " qavat"].filter(Boolean).join(" · ");
  const [referenceName, referenceUrl, detail] = data.references[id];
  const reference = document.createElement("a");
  reference.href = referenceUrl;
  reference.target = "_blank";
  reference.rel = "noopener noreferrer";
  reference.textContent = referenceName;
  document.querySelector("#reference").replaceChildren(detail, " Namuna — ", reference);
  photos.replaceChildren(...data.views.map(([key, label]) => {
    const source = data.folder + "/" + id + "/" + id + "_" + key + ".jpg";
    const description = name + " — " + label.toLowerCase() + " ko‘rinish";
    const figure = document.createElement("figure");
    const open = document.createElement("button");
    const image = new Image(720, 480);
    image.src = source;
    image.alt = description;
    open.append(image);
    open.addEventListener("click", () => {
      document.querySelector("#zoom-title").textContent = id + " · " + description;
      const large = document.querySelector("#zoom-image");
      large.src = source;
      large.alt = description;
      modal.showModal();
    });
    const caption = document.createElement("figcaption");
    const title = document.createElement("strong");
    title.textContent = label;
    const save = document.createElement("a");
    save.href = source;
    save.download = id + "_" + key + ".jpg";
    save.textContent = "JPG";
    save.setAttribute("aria-label", label + " rasmini yuklash");
    caption.append(title, save);
    figure.append(open, caption);
    return figure;
  }));
}

function showList() {
  const needle = clean(query.value.trim());
  const found = data.records.filter(([id,name,type]) => clean(id + " " + name + " " + type).includes(needle));
  const items = found.map(([id, name]) => {
    const button = document.createElement("button");
    button.setAttribute("aria-current", String(active === id));
    const number = document.createElement("span");
    number.textContent = id;
    number.className = "id";
    const label = document.createElement("span");
    label.textContent = name;
    button.append(number, label);
    button.addEventListener("click", () => {
      nav.querySelector('[aria-current="true"]')?.setAttribute("aria-current", "false");
      button.setAttribute("aria-current", "true");
      active = id;
      showImages();
    });
    return button;
  });
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "meta";
    empty.textContent = "Bino topilmadi.";
    items.push(empty);
  }
  nav.replaceChildren(...items);
}

query.addEventListener("input", showList);
showList();
showImages();
</script>
</html>
"""


if __name__ == "__main__":
    main()
