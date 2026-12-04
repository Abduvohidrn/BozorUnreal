"""Shahar binolarini (Scripts/bino_*.py chiqargan GLB) /Game/Bozor/Shahar/<Nom> ga import qiladi.

Telefonni hisobga olib: Nanite'siz (mobil Nanite'ni ko'tarmaydi), 3 ta LOD (100% / 45% / 20%),
oddiy quti to'qnashuvi (collision), lightmap 128. Teksturalar 512 px.
Ochiq muharrirda:  exec(open(r"<loyiha>/Scripts/shahar_bino_import.py", encoding="utf-8").read())
yoki:  UnrealEditor-Cmd BozorUnreal.uproject -run=pythonscript -script=Scripts/shahar_bino_import.py
"""
import os

import unreal as ue

PROJ = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())
BINOLAR = (("HovliUy", "SM_HovliUy"), ("Panel9", "SM_Panel9"), ("Maqbara", "SM_ChoponOta"))
EAL = ue.EditorAssetLibrary
SMS = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
natija = []


def pipeline(dest):
    path = dest + "/PL_Bino"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    src = ue.load_asset("/Interchange/Pipelines/DefaultAssetsPipeline.DefaultAssetsPipeline")
    p = ue.AssetToolsHelpers.get_asset_tools().duplicate_asset("PL_Bino", dest, src)
    p.set_editor_property("asset_type_sub_folders", False)
    p.set_editor_property("scene_name_sub_folder", False)
    p.set_editor_property("reimport_strategy", ue.ReimportStrategyFlags.APPLY_PIPELINE_PROPERTIES)
    p.common_meshes_properties.set_editor_property("recompute_normals", False)
    p.common_meshes_properties.set_editor_property("import_lods", False)
    mp = p.mesh_pipeline
    mp.set_editor_property("import_skeletal_meshes", False)
    mp.set_editor_property("build_nanite", False)
    mp.set_editor_property("collision", False)
    EAL.save_loaded_asset(p)
    return path


for papka, nom in BINOLAR:
    glb = os.path.join(PROJ, "Assets", "Shahar", papka, nom + ".glb")
    dest = "/Game/Bozor/Shahar/" + papka
    pl = pipeline(dest)
    mgr = ue.InterchangeManager.get_interchange_manager_scripted()
    params = ue.ImportAssetParameters()
    params.is_automated = True
    params.replace_existing = True
    params.override_pipelines.append(ue.SoftObjectPath(pl))
    mgr.import_asset(dest, mgr.create_source_data(glb), params)
    EAL.delete_asset(pl)
    yol = dest + "/" + nom
    sm = ue.load_asset(yol)
    if sm is None:
        meshes = [p.split(".")[0] for p in EAL.list_assets(dest, recursive=False, include_folder=False)
                  if EAL.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"]
        natija.append("%s: mesh topilmadi, bor: %s" % (nom, meshes))
        continue
    # LOD'lar (telefon va uzoq masofa uchun)
    opt = ue.StaticMeshReductionOptions()
    opt.set_editor_property("auto_compute_lod_screen_size", False)
    sozl = []
    for pct, ekran in ((1.0, 1.0), (0.45, 0.35), (0.2, 0.12)):
        s = ue.StaticMeshReductionSettings()
        s.set_editor_property("percent_triangles", pct)
        s.set_editor_property("screen_size", ekran)
        sozl.append(s)
    opt.set_editor_property("reduction_settings", sozl)
    SMS.set_lods(sm, opt)
    # to'qnashuv: bitta quti
    SMS.remove_collisions(sm)
    SMS.add_simple_collisions(sm, ue.ScriptCollisionShapeType.BOX)
    sm.set_editor_property("light_map_resolution", 128)
    EAL.save_loaded_asset(sm)
    natija.append("%s: LOD=%d, verteks LOD0=%d" % (yol, SMS.get_lod_count(sm), SMS.get_number_verts(sm, 0)))

for t in [p.split(".")[0] for p in EAL.list_assets("/Game/Bozor/Shahar", recursive=True, include_folder=False)
          if EAL.find_asset_data(p).asset_class_path.asset_name == "Texture2D"]:
    tx = ue.load_asset(t)
    tx.set_editor_property("max_texture_size", 512)     # telefon: 512 dan oshmasin
    EAL.save_loaded_asset(tx)
print("\n".join(natija))
