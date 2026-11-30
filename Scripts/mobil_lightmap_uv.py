# Telefon uchun yorug'likni bake qilishdan oldin: Bozor xaritasidagi statik meshlarga alohida lightmap UV yaratadi.
# Unity'dan glTF orqali kelgan modellarda lightmap UV0 (tekstura UV'si) bilan bir - ustma-ust tushadi, bake dog'-dog' chiqadi.
# Ishlatish: UnrealEditor-Cmd BozorUnreal.uproject -run=pythonscript -script=Scripts/mobil_lightmap_uv.py [-Tuzat]
import os
import stat
import unreal

tuzat = "-tuzat" in unreal.SystemLibrary.get_command_line().lower()
world = unreal.EditorLoadingAndSavingUtils.load_map("/Game/Bozor/Maps/Bozor")
content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
unreal.load_module("StaticMeshEditor")
sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.new_object(unreal.StaticMeshEditorSubsystem)

meshlar = {}
for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        m = c.get_editor_property("static_mesh")
        if m and c.get_editor_property("mobility") == unreal.ComponentMobility.STATIC:
            meshlar[m.get_path_name()] = m

kerak = []
for yol, m in sorted(meshlar.items()):
    if not yol.startswith("/Game/"):
        continue
    kanallar = sm_sub.get_num_uv_channels(m, 0)
    lm = m.get_editor_property("light_map_coordinate_index")
    if lm == 0 or lm >= kanallar:
        kerak.append((yol, m, kanallar, lm))
unreal.log_warning("LMUV statik meshlar {}, lightmap UV kerak {}".format(len(meshlar), len(kerak)))

for yol, m, kanallar, lm in kerak:
    unreal.log_warning("LMUV {} kanal={} lm={}".format(yol, kanallar, lm))
    if not tuzat:
        continue
    fayl = os.path.join(content, yol.split(".")[0][len("/Game/"):] + ".uasset")
    if os.path.exists(fayl):
        os.chmod(fayl, os.stat(fayl).st_mode | stat.S_IWRITE)   # LFS fayllari read-only
    m.modify()
    yangi = min(kanallar, 7)
    for lod in range(m.get_num_lods()):
        bs = sm_sub.get_lod_build_settings(m, lod)
        bs.set_editor_property("generate_lightmap_u_vs", True)
        bs.set_editor_property("src_lightmap_index", 0)
        bs.set_editor_property("dst_lightmap_index", yangi)
        sm_sub.set_lod_build_settings(m, lod, bs)
    m.set_editor_property("light_map_coordinate_index", yangi)
    if m.get_editor_property("light_map_resolution") < 32:
        m.set_editor_property("light_map_resolution", 32)
    if not unreal.EditorAssetLibrary.save_loaded_asset(m, False):
        unreal.log_error("LMUV saqlanmadi " + yol)
