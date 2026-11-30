# Kompyuterdagi osmonni (SkyAtmosphere + VolumetricCloud + tuman, Lumen yorug'ligida) HDR cubemap'ga suratga oladi.
# Telefon (ES3.1) bu komponentlarni kompyuterdagidek chiza olmaydi: o'rniga shu surat osmon gumbazi va
# osmon nuri (SkyLight) sifatida ishlatiladi - ranglar kompyuterdagidan farq qilmaydi (BozorGameMode::StartPlay).
# Ishga tushirish: Scripts/mobil_osmon_surat.bat (xaritani o'zgartirmaydi, faqat /Game/Bozor/Mobil'ga yozadi).
import unreal

PAPKA = "/Game/Bozor/Mobil"
RT_NOMI = "RT_Osmon_PC"
CUBE_NOMI = "T_Osmon_PC"
MAT_NOMI = "M_Mobil_Osmon"
OLCHAM = 1024

assets = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

world = unreal.EditorLoadingAndSavingUtils.load_map("/Game/Bozor/Maps/Bozor")

# --- suratga olish nuqtasi: bozor markazi, binolardan baland
nav = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.NavMeshBoundsVolume)
if nav:
    c, e = nav[0].get_actor_bounds(False)
    nuqta = unreal.Vector(c.x, c.y, c.z + e.z + 3000.0)
else:
    nuqta = unreal.Vector(0, 0, 5000)

rt_yol = PAPKA + "/" + RT_NOMI
rt = eal.load_asset(rt_yol) if eal.does_asset_exist(rt_yol) else \
    assets.create_asset(RT_NOMI, PAPKA, unreal.TextureRenderTargetCube, unreal.TextureRenderTargetCubeFactoryNew())
rt.set_editor_property("size_x", OLCHAM)
rt.set_editor_property("hdr", True)

kam = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCaptureCube, nuqta)
comp = kam.get_component_by_class(unreal.SceneCaptureComponentCube)
comp.set_editor_property("texture_target", rt)
comp.set_editor_property("capture_every_frame", False)
comp.set_editor_property("capture_on_movement", False)
# faqat osmon: primitivlar ro'yxati bo'sh (atmosfera, bulut va tuman primitiv emas - baribir chiziladi)
comp.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
for _ in range(4):   # bulut va atmosfera LUT'lari bir necha kadrda yetiladi
    comp.capture_scene()

unreal.EditorLevelLibrary.destroy_actor(kam)

# --- statik HDR cubemap
cube_yol = PAPKA + "/" + CUBE_NOMI
if eal.does_asset_exist(cube_yol):
    eal.delete_asset(cube_yol)
cube = unreal.RenderingLibrary.render_target_create_static_texture_cube_editor_only(
    rt, CUBE_NOMI, unreal.TextureCompressionSettings.TC_HDR, unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
if not cube:
    raise RuntimeError("Cubemap yaratilmadi")
cube.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_SKYBOX)
eal.save_loaded_asset(cube)
unreal.log_warning("MOBILOSMON cubemap {}".format(cube.get_path_name()))

# --- telefon osmon gumbazi materiali: unlit, cubemap ko'rish yo'nalishi bo'yicha
mat_yol = PAPKA + "/" + MAT_NOMI
if not eal.does_asset_exist(mat_yol):
    mat = assets.create_asset(MAT_NOMI, PAPKA, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("is_sky", True)
    kv = mel.create_material_expression(mat, unreal.MaterialExpressionCameraVectorWS, -900, 0)
    teskari = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -700, 0)
    teskari.set_editor_property("const_b", -1.0)
    mel.connect_material_expressions(kv, "", teskari, "A")
    namuna = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameterCube, -500, 0)
    namuna.set_editor_property("parameter_name", "Osmon")
    namuna.set_editor_property("texture", cube)
    namuna.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_expressions(teskari, "", namuna, "UVs")
    yorqin = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -500, 250)
    yorqin.set_editor_property("parameter_name", "Yorqinlik")
    yorqin.set_editor_property("default_value", 1.0)
    kop = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -250, 0)
    mel.connect_material_expressions(namuna, "RGB", kop, "A")
    mel.connect_material_expressions(yorqin, "", kop, "B")
    mel.connect_material_property(kop, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    unreal.log_warning("MOBILOSMON material {}".format(mat.get_path_name()))

eal.save_loaded_asset(rt)
unreal.log_warning("MOBILOSMON tayyor")
