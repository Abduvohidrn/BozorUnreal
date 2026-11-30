# Telefon (r.AllowStaticLighting=True, Lightmass bake) uchun: materiallarga "StaticLighting" va "SkeletalMesh" usage belgisini qo'yadi.
# Belgisiz material telefonda shader'siz qoladi va uning o'rniga kulrang standart material chiziladi
# (logcat: "missing usage flag StaticLighting! Default Material will be used in game").
# Ro'yxat: telefon logidan olingan (har qatorda "<Usage> <material yo'li>"), standart: Saved/Logs/MobilUsage.txt
# Ishga tushirish: UnrealEditor-Cmd BozorUnreal.uproject -run=pythonscript -script=Scripts/mobil_material_usage.py
import os
import stat
import unreal

loyiha = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
royxat = os.path.join(loyiha, "Saved", "Logs", "MobilUsage.txt")
content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
mel = unreal.MaterialEditingLibrary

USAGE = {"staticlighting": "static_lighting", "skeletalmesh": "skeletal_mesh"}
XUSUSIYAT = {t: "used_with_" + t for t in USAGE.values()}

kerak = {}
for qator in open(royxat, encoding="utf-8"):
    q = qator.split()
    if len(q) != 2 or not q[1].startswith("/"):
        continue
    turi = USAGE.get(q[0].lower())
    if turi is None:
        unreal.log_warning("USAGE noma'lum tur {}".format(q[0]))
        continue
    m = unreal.load_asset(q[1])
    if not m:
        unreal.log_warning("USAGE topilmadi {}".format(q[1]))
        continue
    asos = m.get_base_material() if isinstance(m, unreal.MaterialInstance) else m
    if not isinstance(asos, unreal.Material) or not asos.get_path_name().startswith("/Game/"):
        unreal.log_warning("USAGE o'tkazildi (engine yoki noma'lum) {} -> {}".format(q[1], asos))
        continue
    kerak.setdefault(asos.get_path_name(), (asos, set()))[1].add(turi)

for yol, (asos, turlar) in sorted(kerak.items()):
    fayl = os.path.join(content, yol.split(".")[0][len("/Game/"):] + ".uasset")
    if os.path.exists(fayl):
        os.chmod(fayl, os.stat(fayl).st_mode | stat.S_IWRITE)
    # MaterialEditingLibrary.set_material_usage bu belgini o'zgartirmaydi (muharrirda r.AllowStaticLighting=False):
    # xususiyat to'g'ridan-to'g'ri yoziladi, shader'lar cook paytida kompilyatsiya qilinadi
    asos.modify()
    for t in turlar:
        xususiyat = XUSUSIYAT[t]
        asos.set_editor_property(xususiyat, True)
        unreal.log_warning("USAGE {} {} {}".format(yol, xususiyat, asos.get_editor_property(xususiyat)))
    if not unreal.EditorAssetLibrary.save_loaded_asset(asos, False):
        unreal.log_error("USAGE saqlanmadi " + yol)
unreal.log_warning("USAGE tayyor: {} ta asos material".format(len(kerak)))
