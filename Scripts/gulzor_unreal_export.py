"""Export mapped Gulzor buildings for the Bozor streaming level."""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Scripts"))
from mahalla_rakurs import Facade, Mesh, palette  # noqa: E402

OUT = ROOT / "Saved/GulzorUnreal"
EXCLUDED = {"M13"}  # Baraka supermarket
BRICK = {"brick_light", "brick_ochre", "plinth"}


def surface(name, roughness, texture=None):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    tree = result.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = roughness
    if texture:
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = texture
        tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    return result


def tile(name, brick=False):
    side = 128
    image = bpy.data.images.new(name, side, side, alpha=False)
    values = []
    for py in range(side):
        for px in range(side):
            x, y = px / side, py / side
            u = Vector((math.cos(math.tau*x), math.sin(math.tau*x), 0))
            v = Vector((0, math.cos(math.tau*y), math.sin(math.tau*y)))
            shade = .85 + .12 * noise.noise_vector((u+v)*7)[0]
            if brick:
                row = py // 8
                mortar = py % 8 == 0 or (px + row % 2 * 13) % 26 <= 1
                shade *= .74 if mortar else 1
            values.extend((shade,shade,shade,1))
    image.pixels.foreach_set(values)
    image.filepath_raw = str(OUT / f"{name}.png")
    image.file_format = "PNG"
    image.save()
    image.pack()
    return image


def optimize_materials(obj, target, textured):
    mesh = obj.data
    original = list(mesh.materials)
    colors = mesh.color_attributes.new(name="FacadeColor", type="FLOAT_COLOR", domain="CORNER")
    mesh.color_attributes.active_color = colors
    uv = mesh.uv_layers.active or mesh.uv_layers.new(name="GulzorUV")
    groups = []
    for face in mesh.polygons:
        mat = original[face.material_index]
        key = mat.name.partition(".")[0]
        kind = 3 if key.startswith("glass") else 2 if key in BRICK else 1 if key in textured else 0
        groups.append(kind)
        rgba = mat.diffuse_color[:]
        normal = [abs(v) for v in face.normal]
        axes = [axis for axis in range(3) if axis != normal.index(max(normal))]
        for loop in face.loop_indices:
            colors.data[loop].color = rgba
            xyz = mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.uv[loop].vector = (xyz[axes[0]] / 1.30, xyz[axes[1]] / 1.20)
    mesh.materials.clear()
    used = sorted(set(groups))
    indices = {kind: idx for idx, kind in enumerate(used)}
    for kind in used:
        mesh.materials.append(target[kind])
    for face, kind in zip(mesh.polygons,groups):
        face.material_index = indices[kind]


def background_mesh(name, w, d, floors, seed, materials, collection):
    """Build context slabs with a cheaper facade than the playable blocks."""
    mesh = Mesh()
    rng = random.Random(seed)
    story = 2.85
    h = floors*story+.28
    mesh.box(0,0,h/2,w,d,h,rng.choice(("sand","cream","gray","brick_light")))
    mesh.box(0,0,.32,w+.06,d+.06,.64,"plinth")
    mesh.box(0,0,h+.17,w+.21,d+.21,.34,"roof_flat")
    facade = Facade(mesh,w,d)
    for side,width in (("front",w),("back",w),("left",d),("right",d)):
        count = max(2,round(width/3.1))
        for i in range(count):
            u = ((i+.5)/count-.5)*width
            for level in range(floors):
                z = 1.63+story*level
                pane = rng.choice(("glass","glass","glass_dim"))
                facade.panel(side,u,z,1.53,1.28,.044,.026,"white")
                facade.panel(side,u,z,1.38,1.13,.033,.051,pane)
                if i%4 == 1 and level and side in ("front","back"):
                    facade.panel(side,u,z-.76,1.83,.25,.66,.33,"concrete")
        if side == "front":
            facade.entrance(side,0,1.40,2.11)
    return mesh.object(name,materials,collection)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    data = json.loads((ROOT / "Docs/Mahalla/shahar.json").read_text(encoding="utf-8"))
    stage = bpy.context.scene.collection
    target = [surface("M_Gulzor_Detail",.61), surface("M_Gulzor_Suvoq",.87,tile("T_Gulzor_Suvoq")),
              surface("M_Gulzor_Gisht",.87,tile("T_Gulzor_Gisht",True)), surface("M_Gulzor_Oyna",.30)]
    materials = palette()
    textured = {key for key, mat in materials.items() if any(n.type=="TEX_NOISE" for n in mat.node_tree.nodes)}
    records = []
    for row in data["binolar"]:
        place = row["id"]
        collection = bpy.data.collections[place]
        if place in EXCLUDED:
            for obj in list(collection.objects):
                bpy.data.objects.remove(obj,do_unlink=True)
            continue
        objects = list(collection.objects)
        for obj in objects:
            obj.location -= collection.instance_offset
            obj.select_set(True)
        primary = collection.objects[place]
        bpy.context.view_layer.objects.active = primary
        if len(objects)>1:
            bpy.ops.object.convert(target="MESH")
            bpy.ops.object.join()
        primary.name = primary.data.name = f"SM_Gulzor_{place}"
        primary.select_set(False)
        optimize_materials(primary,target,textured)
        records.append(dict(mesh=primary.name,id=place,name=row["nom"] or row["vazifa"],x=row["x"],y=row["y"],yaw=0,
                            floors=row["qavat"],type=row["tur"]))
    for i,row in enumerate(data["shahar_konteksti"]["binolar"],1):
        a,b,c,d = [Vector(p) for p in row["p"]]
        center = (a+b+c+d)/4
        place = f"F{i:02d}"
        name = f"SM_Gulzor_{place}"
        obj = background_mesh(name,(b-a).length,(c-b).length,row["qavat"],i,materials,stage)
        optimize_materials(obj,target,textured)
        records.append(dict(mesh=name,id=place,name="Shahar foni",x=center.x,y=center.y,
                            yaw=math.degrees(math.atan2((b-a).y,(b-a).x)),floors=row["qavat"],type="fon"))
    bpy.context.view_layer.update()
    assert len(records) == 71 and len({r["mesh"] for r in records}) == 71
    for record in records:
        obj = bpy.data.objects[record["mesh"]]
        assert len(obj.data.polygons) > 20 and not obj.data.validate(), obj.name
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    only = set(args)
    chosen = [r for r in records if not only or r["id"] in only]
    assert chosen and (not only or len(chosen)==len(only))
    if only:
        selected = {r["mesh"] for r in chosen}
        for obj in bpy.context.scene.objects:
            obj.select_set(obj.name in selected)
    basename = chosen[0]["mesh"] if len(chosen)==1 else "Gulzor_Binolar"
    bpy.ops.export_scene.gltf(filepath=str(OUT / (basename+".glb")),export_format="GLB",
                             use_selection=bool(only),export_yup=True,export_vertex_color="ACTIVE",
                             export_all_vertex_colors=False)
    if not only:
        (OUT / "manifest.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Exported {len(chosen)} building meshes")


main()
