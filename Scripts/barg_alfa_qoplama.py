# Masked (barg, o't, gul) materiallarning BaseMap teksturalarida mip'lar bo'yicha alfa qoplamasini saqlaydi.
# Sabab: telefonda kichik mip'lar ishlatiladi, ularda alfa o'rtachalanib kesish chegarasidan (0.4) tushadi -
# daraxtlar bargsiz ko'rinardi. Kompyuterda ham uzoqdagi barglar siyraklashmaydi.
import unreal

mel = unreal.MaterialEditingLibrary
qilindi = {}
for d in unreal.EditorAssetLibrary.list_assets("/Game/Bozor/Materials", recursive=True, include_folder=False):
    mi = unreal.load_asset(d)
    if not isinstance(mi, unreal.MaterialInstanceConstant):
        continue
    o = mi.get_editor_property("base_property_overrides")
    if not (o.get_editor_property("override_blend_mode") and o.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_MASKED):
        continue
    chegara = o.get_editor_property("opacity_mask_clip_value") if o.get_editor_property("override_opacity_mask_clip_value") else 0.3333
    t = mel.get_material_instance_texture_parameter_value(mi, "BaseMap")
    if not isinstance(t, unreal.Texture2D) or not t.get_path_name().startswith("/Game/"):
        continue
    qilindi.setdefault(t.get_path_name(), (t, chegara))

import os, stat, re
loyiha = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
osimlik = re.compile(r"BlackAlder|Grass|flower|vgztealha|vmcobd0ja", re.I)
qilindi = {k: v for k, v in qilindi.items() if osimlik.search(k)}
for yol, (t, chegara) in qilindi.items():
    fayl = os.path.join(loyiha, yol.split(".")[0][len("/Game/"):] + ".uasset")
    os.chmod(fayl, os.stat(fayl).st_mode | stat.S_IWRITE)   # LFS fayllari read-only
    t.modify()
    t.set_editor_property("do_scale_mips_for_alpha_coverage", True)
    t.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0.0, 0.0, 0.0, float(chegara)))
    unreal.EditorAssetLibrary.save_loaded_asset(t, False)
    unreal.log_warning("BARGALFA {} chegara={}".format(yol, chegara))
unreal.log_warning("BARGALFA jami {}".format(len(qilindi)))
