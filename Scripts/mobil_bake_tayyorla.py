# Telefon uchun yorug'lik bake'iga Bozor xaritasini tayyorlaydi (kompyuterdagi Lumen ko'rinishiga ta'sir qilmaydi):
#  - Lightmass Importance Volume (navigatsiya hududi atrofida)
#  - World Settings > Lightmass: osmon rangi (Environment Color) - skylight Movable qolgani uchun osmon nuri shu orqali pishadi
#  - quyosh Stationary, statik soya tashlaydi
import unreal

world = unreal.EditorLoadingAndSavingUtils.load_map("/Game/Bozor/Maps/Bozor")
ws = world.get_world_settings()
ws.modify()
ws.set_editor_property("force_no_precomputed_lighting", False)
lm = ws.get_editor_property("lightmass_settings")
lm.set_editor_property("environment_color", unreal.Color(r=150, g=185, b=235, a=255))
lm.set_editor_property("environment_intensity", 1.0)
lm.set_editor_property("num_indirect_lighting_bounces", 3)
lm.set_editor_property("num_sky_lighting_bounces", 1)
lm.set_editor_property("use_ambient_occlusion", True)
lm.set_editor_property("direct_illumination_occlusion_fraction", 0.5)
lm.set_editor_property("indirect_illumination_occlusion_fraction", 1.0)
ws.set_editor_property("lightmass_settings", lm)
unreal.log_warning("BAKEPREP lightmass {}".format(lm))

for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DirectionalLight):
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    if c.get_editor_property("atmosphere_sun_light"):
        c.modify()
        c.set_editor_property("mobility", unreal.ComponentMobility.STATIONARY)
        c.set_editor_property("cast_static_shadows", True)
        unreal.log_warning("BAKEPREP quyosh {}".format(a.get_actor_label()))

if not unreal.GameplayStatics.get_all_actors_of_class(world, unreal.LightmassImportanceVolume):
    nav = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.NavMeshBoundsVolume)
    bounds = [x.get_actor_bounds(False) for x in nav]
    low = [min(getattr(c, k) - getattr(e, k) for c, e in bounds) for k in "xyz"]
    high = [max(getattr(c, k) + getattr(e, k) for c, e in bounds) for k in "xyz"]
    markaz = unreal.Vector(*[(a + b) / 2 for a, b in zip(low, high)])
    olcham = unreal.Vector(*[max(b - a + 2400, 3000) for a, b in zip(low, high)])
    v = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.LightmassImportanceVolume, markaz)
    v.set_actor_label("Mobil_Lightmass")
    unreal.BozorLevelTools.make_box_brush(v, olcham)
    unreal.log_warning("BAKEPREP importance {} {}".format(markaz, olcham))

if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, False):
    raise RuntimeError("Xarita saqlanmadi")
unreal.log_warning("BAKEPREP saqlandi")
