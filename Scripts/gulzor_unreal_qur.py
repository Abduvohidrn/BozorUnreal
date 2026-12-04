"""Import Gulzor meshes and place them in an always-loaded Bozor sublevel."""

import json
from pathlib import Path

import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
STAGE = ROOT / "Saved/GulzorUnreal"
DEST = "/Game/Bozor/Shahar/Gulzor"
PERSISTENT = "/Game/Bozor/Maps/Bozor"
MAP = "/Game/Bozor/Maps/Gulzor_Binolar"
ORIGIN = (27000, -13000, 0)
EAL = ue.EditorAssetLibrary
SMS = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def import_meshes(rows):
    expected = {row["mesh"] for row in rows}
    meshes = {name: EAL.load_asset(f"{DEST}/{name}") for name in expected
              if EAL.does_asset_exist(f"{DEST}/{name}")}
    if not meshes.get("SM_Gulzor_M32"):
        recovered = EAL.load_asset(f"{DEST}/Tiklangan/SM_Gulzor_M32")
        if recovered:
            meshes["SM_Gulzor_M32"] = recovered
    if len(meshes)==len(expected):
        return save_meshes(rows,meshes)
    source_pipeline = ue.load_asset("/Interchange/Pipelines/DefaultAssetsPipeline.DefaultAssetsPipeline")
    pipeline_path = DEST + "/PL_Gulzor"
    pipeline = EAL.load_asset(pipeline_path) if EAL.does_asset_exist(pipeline_path) else \
        ue.AssetToolsHelpers.get_asset_tools().duplicate_asset("PL_Gulzor",DEST,source_pipeline)
    pipeline.set_editor_property("asset_type_sub_folders",False)
    pipeline.set_editor_property("scene_name_sub_folder",False)
    pipeline.common_meshes_properties.set_editor_property("recompute_normals",False)
    pipeline.common_meshes_properties.set_editor_property("vertex_color_import_option",ue.InterchangeVertexColorImportOption.IVCIO_REPLACE)
    mp = pipeline.mesh_pipeline
    mp.set_editor_property("combine_static_meshes_behavior",ue.InterchangeCombineStaticMeshesBehavior.DO_NOT_COMBINE)
    mp.set_editor_property("build_nanite",False)
    mp.set_editor_property("collision",False)
    mp.set_editor_property("import_skeletal_meshes",False)
    manager = ue.InterchangeManager.get_interchange_manager_scripted()
    parameters = ue.ImportAssetParameters()
    parameters.is_automated = True
    parameters.replace_existing = False
    parameters.override_pipelines.append(ue.SoftObjectPath(pipeline.get_path_name()))
    assets = manager.import_asset(DEST,manager.create_source_data(str(STAGE / "Gulzor_Binolar.glb")),parameters)
    meshes.update({asset.get_name(): asset for asset in (assets or []) if isinstance(asset,ue.StaticMesh)})
    missing = expected - meshes.keys()
    assert not missing, f"Missing mesh names: {sorted(missing)}; imported: {sorted(meshes)[:80]}"
    return save_meshes(rows,meshes)


def save_meshes(rows, meshes):
    from collections import Counter
    print("Mesh material slots",Counter(len(mesh.static_materials) for mesh in meshes.values()))
    for row in rows:
        mesh = meshes[row["mesh"]]
        if row["id"] not in ("M01","M08") and row["type"]!="fon":
            shape = ue.ScriptCollisionShapeType.NDOP18 if row["type"]=="turar" else ue.ScriptCollisionShapeType.BOX
            if SMS.get_simple_collision_count(mesh)==0:
                SMS.add_simple_collisions(mesh,shape)
        if mesh.get_editor_property("light_map_resolution")!=64:
            mesh.set_editor_property("light_map_resolution",64)
        package_name = mesh.get_path_name().split(".")[0].removeprefix("/Game/")
        package = ROOT / "Content" / f"{package_name}.uasset"
        on_disk = package.exists() and package.stat().st_size>1024
        assert EAL.save_loaded_asset(mesh,only_if_is_dirty=on_disk), mesh.get_path_name()
    assert EAL.save_directory(DEST,only_if_is_dirty=True,recursive=True)
    return meshes


def place(rows, meshes, world):
    streaming = ue.GameplayStatics.get_streaming_level(world,ue.Name(MAP))
    if streaming is None:
        assert not EAL.does_asset_exist(MAP), "Existing Gulzor level is not attached to Bozor"
        streaming = ue.EditorLevelUtils.create_new_streaming_level(ue.LevelStreamingAlwaysLoaded,MAP)
    assert streaming is not None
    sublevel = streaming.get_loaded_level()
    assert sublevel is not None
    existing = {}
    for actor in ACTORS.get_all_level_actors():
        for tag in actor.tags:
            key = str(tag)
            if key.startswith("GulzorBinolar_"):
                assert key not in existing, key
                existing[key] = actor
    if all(f"GulzorBinolar_{row['id']}" in existing for row in rows):
        return
    to_move = []
    for row in rows:
        identifier = row["id"]
        key = f"GulzorBinolar_{identifier}"
        loc = ue.Vector(ORIGIN[0] + row["x"]*100, ORIGIN[1] + row["y"]*100, ORIGIN[2])
        rotation = ue.Rotator(roll=0,pitch=0,yaw=row["yaw"])
        actor = existing.get(key)
        if actor is None:
            actor = ACTORS.spawn_actor_from_class(ue.StaticMeshActor,loc,rotation)
            assert actor is not None, key
            actor.tags = [ue.Name(key)]
        actor.set_actor_label(f"{identifier} {row['name']}")
        actor.set_folder_path("Gulzor/Binolar" if row["type"]!="fon" else "Gulzor/Shahar_foni")
        if identifier.startswith("M"):
            actor.set_actor_scale3d(ue.Vector(1,-1,1))
        component = actor.static_mesh_component
        component.set_static_mesh(meshes[row["mesh"]])
        component.set_collision_profile_name("BlockAll" if identifier not in ("M01","M08") and row["type"]!="fon" else "NoCollision")
        if actor.get_level() != sublevel:
            to_move.append(actor)
    if to_move:
        assert ue.EditorLevelUtils.move_actors_to_level(to_move,streaming,False,False) == len(to_move)
    for target in (MAP,PERSISTENT):
        file = ROOT / "Content" / f"{target.removeprefix('/Game/')}.umap"
        ue.SystemLibrary.execute_console_command(world,f'OBJ SAVEPACKAGE PACKAGE="{target}" FILE="{file.as_posix()}" SILENT=true')
        with file.open("rb") as saved:
            header = saved.read(4)
            saved.seek(-4,2)
            assert header == saved.read() == bytes.fromhex("c1832a9e"), file
    placed = [actor for actor in ACTORS.get_all_level_actors()
              if actor.get_level()==sublevel and any(str(tag).startswith("GulzorBinolar_") for tag in actor.tags)]
    assert len(placed)==len(rows), len(placed)
    print(f"Saved {len(placed)} actors in {MAP}")


def main():
    editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    world = editor.get_editor_world()
    assert world.get_path_name().split('.')[0]==PERSISTENT and editor.get_game_world() is None
    rows = json.loads((STAGE / "manifest.json").read_text(encoding="utf-8"))
    assert len(rows)==71 and not any(r["id"]=="M13" for r in rows)
    meshes = import_meshes(rows)
    place(rows, meshes, world)


if __name__ == "__main__":
    main()
