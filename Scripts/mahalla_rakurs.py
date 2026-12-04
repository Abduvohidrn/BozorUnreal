"""Render Gulzor map objects from five orthographic directions in Blender."""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Docs" / "Mahalla" / "shahar.json"
VIEWS = {
    "old": (0, -1, 0),
    "orqa": (0, 1, 0),
    "ong": (1, 0, 0),
    "chap": (-1, 0, 0),
    "tepa": (0, 0, 1),
}
REFERENCES = SOURCE.with_name("Gulzor_Toshkent_namunalari.json")


def material(name, color, roughness=.74, texture=False):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color, 1)
    tree = result.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    if texture:
        coords = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 4.4
        noise.inputs["Detail"].default_value = 3
        tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
        gradient = tree.nodes.new("ShaderNodeValToRGB")
        gradient.color_ramp.elements[0].position = .22
        gradient.color_ramp.elements[0].color = (*(c*.79 for c in color), 1)
        gradient.color_ramp.elements[1].position = .77
        gradient.color_ramp.elements[1].color = (*(min(c*1.10,1) for c in color), 1)
        tree.links.new(noise.outputs["Fac"], gradient.inputs[0])
        tree.links.new(gradient.outputs["Color"], shader.inputs["Base Color"])
        grain = tree.nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 48
        tree.links.new(coords.outputs["Object"], grain.inputs["Vector"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .26
        bump.inputs["Distance"].default_value = .029
        tree.links.new(grain.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return result


def palette():
    result = {key: material(key, rgb, rough, grain) for key, rgb, rough, grain in (
        ("wall", (.58,.45,.30), .86, True), ("sand", (.58,.49,.37), .83, True),
        ("cream", (.69,.61,.48), .87, True), ("peach", (.57,.35,.24), .85, True),
        ("gray", (.37,.38,.35), .83, True), ("concrete", (.39,.37,.32), .88, True),
        ("plinth", (.34,.157,.094), .86, True), ("roof_flat", (.35,.34,.31), .87, True),
        ("roof_gray", (.34,.40,.42), .57, True), ("roof_red", (.31,.118,.091), .65, True),
        ("roof_green", (.25,.32,.255), .65, True), ("seam", (.17,.16,.14), .84, False),
        ("metal", (.065,.084,.088), .48, False), ("white", (.75,.74,.67), .57, False),
        ("glass", (.084,.139,.182), .29, False), ("glass_dim", (.143,.195,.221), .34, False),
        ("glass_green", (.145,.25,.23), .31, False), ("teal", (.05,.16,.16), .58, True),
        ("blue", (.10,.18,.27), .62, True), ("wood", (.233,.12,.064), .81, True),
        ("olive", (.16,.225,.11), .77, True), ("sign_red", (.48,.055,.032), .68, False),
        ("sign_green", (.064,.31,.17), .68, False), ("fabric", (.29,.46,.57), .83, False),
        ("fruit_red", (.60,.071,.042), .60, False), ("fruit_gold", (.70,.34,.035), .58, False),
        ("fruit_green", (.18,.29,.040), .56, False), ("fruit_light", (.53,.54,.11), .58, False),
        ("ground", (.44,.46,.43), .89, False),
        ("brick_ochre", (.57,.397,.218), .86, True),
        ("brick_light", (.66,.526,.331), .86, True),
        ("galvanized", (.40,.43,.41), .43, True),
        ("patch", (.47,.40,.32), .88, True),
    )}
    for key in ("brick_ochre", "brick_light", "plinth"):
        tree = result[key].node_tree
        shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        rgb = result[key].diffuse_color[:3]
        coords = next(n for n in tree.nodes if n.type == "TEX_COORD")
        sep = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(coords.outputs["Object"], sep.inputs[0])
        horizontal = tree.nodes.new("ShaderNodeMath")
        horizontal.operation = "ADD"
        for i, axis in enumerate(("X", "Y")):
            tree.links.new(sep.outputs[axis], horizontal.inputs[i])
        uv = tree.nodes.new("ShaderNodeCombineXYZ")
        tree.links.new(horizontal.outputs[0], uv.inputs["X"])
        tree.links.new(sep.outputs["Z"], uv.inputs["Y"])
        brick = tree.nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 1
        brick.inputs["Brick Width"].default_value = .26
        brick.inputs["Row Height"].default_value = .075
        brick.inputs["Mortar Size"].default_value = .004
        brick.inputs["Color1"].default_value = (*rgb, 1)
        brick.inputs["Color2"].default_value = (*(c*.76 for c in rgb), 1)
        brick.inputs["Mortar"].default_value = (.31,.27,.21,1)
        tree.links.new(uv.outputs[0], brick.inputs["Vector"])
        tree.links.new(brick.outputs["Color"], shader.inputs["Base Color"])
    return result


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, points, faces, mat):
        start = len(self.vertices)
        self.vertices.extend(points)
        self.faces.extend([tuple(start+i for i in face) for face in faces])
        self.materials.extend([mat] * len(faces))

    def box(self, x, y, z, w, d, h, mat):
        a, b = x-w/2, x+w/2
        c, e = y-d/2, y+d/2
        f, g = z-h/2, z+h/2
        self.add([(a,c,f),(b,c,f),(b,e,f),(a,e,f),(a,c,g),(b,c,g),(b,e,g),(a,e,g)],
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], mat)

    def footprint(self, points, height, mat):
        area = sum(x*v-u*y for (x,y),(u,v) in zip(points,points[1:]+points[:1]))
        if area < 0:
            points = points[::-1]
        n = len(points)
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        for i in range(n):
            j = (i+1)%n
            faces.append((i,j,j+n,i+n))
        self.add([(x,y,z) for z in (0,height) for x,y in points],faces,mat)

    def loft(self, x, y, rings, material_key, segments=18):
        points = [(x + r*math.cos(i*math.tau/segments), y + r*math.sin(i*math.tau/segments), z)
                  for z, r in rings for i in range(segments)]
        faces = [tuple(reversed(range(segments)))]
        for row in range(len(rings)-1):
            start, end = row*segments, (row+1)*segments
            for i in range(segments):
                j = (i+1) % segments
                faces.append((start+i,start+j,end+j,end+i))
        faces.append(tuple(range((len(rings)-1)*segments,len(rings)*segments)))
        self.add(points, faces, material_key)

    def object(self, name, material_set, collection):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.vertices, [], self.faces)
        assert not data.validate(), name
        indices = {}
        for mat in dict.fromkeys(self.materials):
            indices[mat] = len(indices)
            data.materials.append(material_set[mat])
        for poly, key in zip(data.polygons,self.materials):
            poly.material_index = indices[key]
        data.update()
        obj = bpy.data.objects.new(name,data)
        collection.objects.link(obj)
        return obj


class Facade:
    def __init__(self, mesh, w, d):
        self.mesh = mesh
        self.w = w
        self.d = d

    def panel(self, side, u, z, width, height, thickness, projection, mat):
        if side == "front":
            self.mesh.box(u,-self.d/2-projection,z,width,thickness,height,mat)
        elif side == "back":
            self.mesh.box(-u,self.d/2+projection,z,width,thickness,height,mat)
        elif side == "right":
            self.mesh.box(self.w/2+projection,u,z,thickness,width,height,mat)
        else:
            self.mesh.box(-self.w/2-projection,-u,z,thickness,width,height,mat)

    def window(self, side, u, z, w, h, rng, frame="white", projection=0):
        pane = "glass_dim" if rng.random() < .30 else "glass"
        self.panel(side,u,z,w+.14,h+.15,.105,projection+.043,"seam")
        self.panel(side,u,z,w,h,.09,projection+.114,pane)
        for du in (-w/2,0,w/2):
            self.panel(side,u+du,z,.052,h+.055,.06,projection+.175,frame)
        for dz in (-h/2,h/2):
            self.panel(side,u,z+dz,w,.052,.064,projection+.175,frame)
        self.panel(side,u,z-h/2-.047,w+.22,.064,.21,projection+.135,"concrete")

    def entrance(self, side, u, width, height, tone="metal", canopy=True):
        self.panel(side,u,.16+height/2,width+.16,height+.13,.11,.06,"seam")
        for du in (-width*.25,width*.25):
            self.panel(side,u+du,.16+height/2,width*.49,height,.105,.126,tone)
        self.panel(side,u,.16+height*.51,.08,.28,.058,.20,"white")
        self.panel(side,u,.10,width+.60,.20,.66,.26,"concrete")
        if canopy:
            self.panel(side,u,height+.42,width+.92,.17,1.16,.51,"concrete")
            self.panel(side,u,height+.52,width+.96,.045,1.20,.51,"metal")


def flat_roof(mesh,w,d,h,rng,mat="roof_flat",equipment=True):
    mesh.box(0,0,h+.075,w+.26,d+.26,.19,"concrete")
    mesh.box(0,0,h+.20,w+.14,d+.14,.09,mat)
    for sign in (-1,1):
        mesh.box(0,sign*(d/2+.065),h+.30,w+.25,.15,.31,"gray")
        mesh.box(sign*(w/2+.065),0,h+.30,.15,d-.04,.31,"gray")
    for index in range(max(2, int(w/4))):
        x = -w*.39 + index*(w*.79/max(1, int(w/4)-1))
        x = min(x,w*.39)
        mesh.box(x,0,h+.251,.035,d*.97,.015,"seam")
    if equipment:
        for x in (-w*.29,w*.11,w*.34):
            y = rng.uniform(-d*.28,d*.28)
            mesh.box(x,y,h+.49,.63,.82,.49,"concrete")
            mesh.box(x,y,h+.756,.72,.91,.054,"metal")
        mesh.box(-w*.17,-d*.21,h+.43,.78,1.16,.34,"gray")
        mesh.box(w*.26,d*.24,h+.29,w*.20,d*.24,.08,"gray")


def hipped(mesh,x,y,w,d,z,rise,key,ribs=True):
    a, b = w/2, d/2
    ridge = max(.08,(w-d*.70)/2)
    ridge = min(ridge,a*.83)
    points = [(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),
              (x-ridge,y,z+rise),(x+ridge,y,z+rise)]
    mesh.add(points,[(3,2,1,0),(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],key)
    mesh.box(x,y,z+rise,.1+ridge*2,.09,.065,key)
    if ribs:
        for sign in (-1,1):
            for index in range(1,4):
                t = index/4
                span = (1-t)*w + t*(2*ridge)
                mesh.box(x,y+sign*b*(1-t),z+rise*t+.019,span*.96,.025,.030,key)


def apartment(mesh,w,d,floors,rng,number):
    large = number in (32,33,34)
    brick = floors == 4
    pilasters = number in (19,23,25,26,27,29,30)
    story = 2.98 if brick else 2.82
    h = floors*story+.35
    wall = rng.choice(("brick_ochre","brick_light")) if brick else rng.choice(("cream","sand","gray"))
    mesh.box(0,0,h/2,w,d,h,wall)
    mesh.box(0,0,.40,w+.045,d+.039,.80,"plinth")
    a = Facade(mesh,w,d)
    main = 27 if large else (5 if number % 3 == 0 or w < 15 else 7)
    entrances = [-w/3,0,w/3] if large else [0]
    for side,length,count in (("front",w,main),("back",w,main),("right",d,5),("left",d,5)):
        pitch = length/count
        long_face = side in ("front","back")
        if not brick:
            for j in range(1,floors):
                a.panel(side,0,.35+j*story,length-.03,.033,.029,.012,"patch")
            for i in range(1,count):
                a.panel(side,-length/2+i*pitch,h/2,.027,h-.10,.027,.012,"patch")
        elif long_face and pilasters:
            for j in range(1,floors):
                a.panel(side,0,.46+j*story,length-.08,.085,.085,.041,"concrete")
            for sign in (-1,1):
                a.panel(side,sign*(length/2-.38),h/2,.34,h-.12,.10,.05,"roof_gray")
        for u in (-length/2+.22,length/2-.22):
            a.panel(side,u,h/2,.065,h-.08,.06,.045,"galvanized")
        for i in range(count):
            u = -length/2+(i+.5)*pitch
            stair = side == "front" and any(abs(u-x)<pitch*.28 for x in entrances)
            balcony_stack = (i % (9 if large else main)) in ((1,6) if large else (1,main-2))
            for j in range(floors):
                if stair:
                    if j:
                        a.window(side,u,.93+story*j,.83,1.48,rng,"galvanized")
                    continue
                if not long_face and (i in (1,2,3) or (large and number == 33)):
                    continue
                z = 1.65+story*j
                if j > 0 and long_face and balcony_stack:
                    balcony_width = pitch*.83
                    base = z-1.03
                    a.panel(side,u,base,balcony_width,.16,.91,.40,"concrete")
                    a.panel(side,u,base+2.24,balcony_width,.105,.88,.41,"concrete")
                    clad = rng.choice(("white","gray","wood","white","roof_gray"))
                    enclosed = rng.random() < (.38 if brick else .68)
                    for sign in (-1,1):
                        a.panel(side,u+sign*(balcony_width*.5-.04),base+.61,.07,1.03,.91,.40,clad)
                    if enclosed:
                        a.panel(side,u,base+.46,balcony_width-.05,.74,.086,.84,clad)
                        for strip in range(1,13):
                            ur = u+(strip/13-.5)*balcony_width
                            a.panel(side,ur,base+.46,.024,.72,.029,.884,clad)
                        a.window(side,u,base+1.54,balcony_width-.11,1.22,rng,
                                 "white" if clad != "wood" else "wood",.75)
                    else:
                        a.panel(side,u,base+1.02,balcony_width,.064,.047,.86,"metal")
                        for bar in range(9):
                            a.panel(side,u+(bar/8-.5)*(balcony_width-.12),base+.54,.028,.94,.03,.86,"metal")
                        a.window(side,u,z,min(1.65,pitch*.66),1.39,rng)
                else:
                    a.window(side,u,z,min(1.58,pitch*.66),1.27 if side in ("left","right") else 1.41,rng,
                             "wood" if rng.random()<.08 else "white")
                    if long_face and rng.random()<.16:
                        a.panel(side,u+.40,z-.87,.60,.31,.27,.18,"white")
                        a.panel(side,u+.40,z-.87,.37,.18,.026,.32,"metal")
        if side == "front":
            for u in entrances:
                a.entrance(side,u,1.42,2.10)
        if long_face:
            for i in range(max(2, int(length/4.5))):
                u = ((i+.5)/max(2,int(length/4.5))-.5)*length
                if side != "front" or all(abs(u-entry)>1.1 for entry in entrances):
                    a.panel(side,u,.43,.62,.29,.024,.04,"metal")
    flat_roof(mesh,w,d,h,rng)
    for u in (-w*.23,w*.27):
        mesh.box(u,d*.18,h+.83,.035,.04,1.24,"galvanized")
        mesh.box(u,d*.18,h+1.26,.84,.035,.032,"galvanized")


def house(mesh,b,w,d,rng):
    style = rng.choice(("cream","sand","peach","cream","wall"))
    roofing = rng.choice(("roof_gray","roof_gray","roof_red","roof_green"))
    gate = rng.choice(("teal","blue","wood","olive"))
    h = 3.02 + .11*(int(b["id"][1:])%3)
    polygon = b["p"]
    xs = sorted({p[0]-b["x"] for p in polygon})
    ys = sorted({p[1]-b["y"] for p in polygon})
    if len(polygon)==4:
        wings = [(0,0,w,d)]
    else:
        # The front roof wing is continuous and the shorter wings frame the courtyard.
        front = ys[1]-ys[0]
        wings = [(0,(ys[0]+ys[1])/2,w,front)]
        left, right = min(p[0] for p in polygon), max(p[0] for p in polygon)
        bottom = max(p[1] for p in polygon)
        if [left,bottom] in polygon:
            wings.append(((xs[0]+xs[1])/2,(ys[1]+ys[-1])/2,xs[1]-xs[0],ys[-1]-ys[1]))
        if [right,bottom] in polygon:
            wings.append(((xs[-2]+xs[-1])/2,(ys[1]+ys[-1])/2,xs[-1]-xs[-2],ys[-1]-ys[1]))
    mesh.footprint([(x-b["x"],y-b["y"]) for x,y in polygon],h,style)
    for index,(x,y,width,depth) in enumerate(wings):
        # Build this wing at its own origin, then offset its geometry in the compound.
        unit = Mesh()
        a = Facade(unit,width,depth)
        side = "back" if index == 0 else ("right" if x < 0 else "left")
        length = width if side == "back" else depth
        if len(wings)==1 or index:
            count = max(1, int(length / 3.4))
            for n in range(count):
                u = ((n+.5)/count-.5)*length
                a.window(side,u,1.79,min(1.17,length/count*.64),1.18,rng)
        if len(wings)==1:
            a.entrance("back",0,1.03,2.02,"wood",True)
        if index == 0:
            for u in (-width*.31,width*.30):
                a.panel("front",u,2.30,.62,.37,.06,.035,"wood")
            if len(wings)>1:
                ends = sorted((wx-ww/2,wx+ww/2) for wx,_,ww,_ in wings[1:])
                left = ends[0][1] if ends[0][0]<0 else -width/2
                right = ends[-1][0] if ends[-1][1]>0 else width/2
                middle = (left+right)/2
                a.entrance("back",-middle,1.00,2.03,"wood",False)
                if right-left>3:
                    a.window("back",-middle+1.33,1.68,.98,1.27,rng,"wood")
                    awning = right-left-.24
                    a.panel("back",-middle,h-.24,awning,.13,1.35,.62,roofing)
                    for pos in (-.42,.42):
                        a.panel("back",-middle+awning*pos,1.34,.12,2.68,.12,1.17,"wood")
        hipped(unit,0,0,width+.24,depth+.24,h+.08,.75 if index else 1.02,roofing)
        if index == 0:
            unit.box(width*.25,depth*.16,h+.81,.43,.53,1.08,"gray")
            unit.box(width*.25,depth*.16,h+1.37,.58,.68,.08,"metal")
        offset = len(mesh.vertices)
        mesh.vertices.extend([(vx+x,vy+y,vz) for vx,vy,vz in unit.vertices])
        mesh.faces.extend([tuple(i+offset for i in face) for face in unit.faces])
        mesh.materials.extend(unit.materials)
    wall_y = -d/2-.58
    entry=2.65 if w>8 else 2.15
    for sign in (-1,1):
        length=(w-entry)/2
        mesh.box(sign*(entry/2+length/2),wall_y,.96,length,.20,1.92,style)
        mesh.box(sign*entry*.25,wall_y-.06,1.06,entry*.486,.13,2.05,gate)
        for offset in (-.36,-.12,.12,.36):
            mesh.box(sign*entry*.25+offset*entry*.49,wall_y-.135,1.07,.035,.03,1.94,gate)
        mesh.box(sign*(entry/2+.09),wall_y,1.13,.25,.27,2.26,"concrete")
        mesh.box(sign*(entry/2+length/2),wall_y,1.97,length,.27,.09,"concrete")
    mesh.box(0,wall_y,2.27,entry+.41,.64,.13,roofing)
    mesh.box(0,wall_y-.19,1.08,.08,.09,.29,"metal")


def text_mesh(text,size,z,y,material_set,collection):
    data=bpy.data.curves.new(text,"FONT")
    data.body=text
    data.align_x="CENTER"
    data.align_y="CENTER"
    data.size=size
    data.extrude=.003
    data.materials.append(material_set["white"])
    ob=bpy.data.objects.new(text,data)
    collection.objects.link(ob)
    ob.location=(0,y,z)
    ob.rotation_euler.x=math.pi/2
    return ob


def mosque_entry(mesh,x,y):
    width=2.7
    path=[(x-width/2,.16),(x+width/2,.16),(x+width/2,1.68)]
    path.extend((x+width*.50*math.cos(i*math.pi/12),1.68+1.13*math.sin(i*math.pi/12))
                for i in range(1,13))
    for scale,offset,mat in ((1,.13,"concrete"),(.80,.23,"wood")):
        points=[(x+(px-x)*scale,y-proj,.16+(z-.16)*scale) for proj in (offset-.09,offset)
                for px,z in path]
        n=len(path)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        mesh.add(points,faces,mat)
    mesh.box(x,y-.32,.08,3.10,.71,.16,"concrete")
    mesh.box(x,y-.26,.94,.064,.07,.27,"metal")


def public_building(mesh,b,w,d,rng):
    idx=int(b["id"][1:])
    a=Facade(mesh,w,d)
    h=3.25*b["qavat"]+.16
    if idx in (1,8,10):
        roof = "roof_gray" if idx!=8 else "roof_green"
        mesh.box(0,0,.08,w+.15,d+.15,.16,"concrete")
        if idx==1:
            for x in (-w*.45,0,w*.45):
                for y in (-d*.35,d*.37):
                    mesh.box(x,y,1.45,.098,.098,2.74,"teal")
            for x in (-w*.29,0,w*.29):
                mesh.box(x,d*.34,1.42,w*.30,.045,1.81,"glass_green")
            mesh.box(0,d*.14,.56,w*.61,.48,.13,"wood")
            mesh.box(0,d*.30,.84,w*.61,.11,.33,"wood")
            for x in (-w*.27,0,w*.27):
                mesh.box(x,d*.14,.32,.13,.25,.39,"metal")
                mesh.box(x,d*.24,.55,.10,.43,.075,"metal")
                mesh.box(x,d*.31,.71,.10,.09,.40,"metal")
            mesh.box(0,-d*.44,2.73,w*.94,.26,.32,"blue")
            mesh.box(w*.40,d*.35,1.20,.09,.09,2.12,"metal")
            mesh.box(w*.40,d*.30,1.67,.55,.25,1.18,"white")
            for line in range(5):
                mesh.box(w*.40,d*.30-.129,1.96-line*.15,.39,.013,.019,"blue")
        elif idx==8:
            mesh.box(0,d*.46,1.37,w,.17,2.58,"wood")
            mesh.box(0,-d*.10,.49,w*.88,.88,.70,"wood")
            for n in range(9):
                x = ((n+.5)/9-.5)*w*.87
                mesh.box(x,-d*.28,.87,w*.088,.53,.16,"wood")
                for j in range(9):
                    mesh.loft(x+rng.uniform(-w*.032,w*.032),-d*.27+rng.uniform(-.18,.18),
                              [(.955,.048),(1.03,.091),(1.096,.055)],rng.choice(
                                  ("fruit_red","fruit_gold","fruit_green","fruit_light")),6)
            for x in (-w*.46,w*.46):
                mesh.box(x,-d*.4,1.42,.10,.11,2.67,"metal")
            for i in range(11):
                mesh.box(w*(i/11-.455),-d*.52,2.71,w*.082,.045,.27,
                         "sign_red" if i%2 else "cream")
        else:
            mesh.box(0,0,1.32,w,d,2.55,"teal")
            a.window("front",0,1.68,w*.72,1.13,rng)
            a.window("right",0,1.62,d*.67,1.08,rng)
            a.panel("front",0,1.02,w*.77,.10,.41,.13,"roof_gray")
            a.entrance("back",0,.86,2.00,"wood",False)
            a.panel("front",0,2.50,w*.89,.37,.085,.12,"teal")
            hipped(mesh,0,0,w+.34,d+.40,2.66,.15,roof)
            return "MATBUOT",.28,2.50,-d/2-.174
        hipped(mesh,0,0,w+.34,d+.40,2.80,.27,roof)
        return None
    if idx==38:
        n = max(5,round(w/3.24))
        for j in range(n):
            x=((j+.5)/n-.5)*w
            width = w/n
            height = 2.57 + rng.choice((0,.12,.23))
            mesh.box(x,0,height/2,width-.025,d,height,"brick_light" if j%4==0 else "gray")
            mesh.box(x,0,height+.06,width-.03,d+.19,.13,"roof_gray")
            tint = rng.choice(("roof_red","blue","galvanized","olive"))
            for shift in (-width*.211,width*.211):
                a.panel("front",x+shift,1.11,width*.411,2.12,.10,.059,tint)
                for i in range(1,6):
                    a.panel("front",x+shift,1.11+(i-3)*.31,width*.41,.023,.03,.119,tint)
            a.panel("front",x,.99,.23,.089,.044,.13,"metal")
        return None
    shell = {9:"brick_light",11:"sand",12:"cream",13:"gray",14:"cream",15:"sand",
             35:"brick_light",36:"peach",37:"cream"}[idx]
    mesh.box(0,0,h/2,w,d,h,shell)
    mesh.box(0,0,.27,w+.03,d+.03,.54,"plinth")
    if idx in (9,12,14,36):
        color = "roof_red" if idx in (14,36) else "roof_gray"
        hipped(mesh,0,0,w+.26,d+.26,h+.05,1.05,color)
    elif idx==37:
        flat_roof(mesh,w,d,h,rng,equipment=False)
        cx=w*.13
        radius=min(d*.26,w*.175)
        mesh.loft(cx,0,[(h+.25,radius*.92),(h+.88,radius*.92)],"concrete",24)
        mesh.loft(cx,0,[(h+.88+radius*.88*math.sin(j*math.pi/14),
                          max(.055,radius*math.cos(j*math.pi/14))) for j in range(8)],"teal",30)
        mesh.loft(cx,0,[(h+.86+radius*.88,.07),(h+1.22+radius*.88,.042)],"metal")
    else:
        flat_roof(mesh,w,d,h,rng,"roof_green" if idx==15 else "roof_gray",idx!=15)
    main_entry=w*.13 if idx==37 else 0
    for side,length in (("front",w),("back",w),("left",d),("right",d)):
        count=max(1,min(13,int(length/(3.1 if idx==35 else 3.6))))
        for floor in range(b["qavat"]):
            for i in range(count):
                u=((i+.5)/count-.5)*length
                if floor==0 and side=="front" and abs(u-main_entry)<(2.05 if idx in (13,37) else 1.15):
                    continue
                if side=="front" and idx==15:
                    continue
                if idx==13 and side in ("left","right","back"):
                    continue
                if side=="front" and idx in (11,12,13,14):
                    a.window(side,u,1.52,min(3.6,length/count*.88),1.88,rng,"metal")
                    continue
                a.window(side,u,1.65+floor*3.25,min(2.25,length/count*.62),1.63 if idx==13 else 1.31,rng)
    if idx==37:
        mosque_entry(mesh,main_entry,-d/2)
        a.panel("front",main_entry,3.28,4.70,.37,.18,.17,"teal")
        for shift in (-2.12,2.12):
            a.panel("front",main_entry+shift,1.69,.38,3.17,.27,.13,"brick_light")
    else:
        a.entrance("front",main_entry,min(w*.50,3.35 if idx in (13,35) else 2.2),
                   2.28,"glass_dim" if idx in (11,12,13,14,35) else "wood",idx!=15)
    if idx==13:
        a.entrance("back",w*.22,3.10,2.57,"galvanized",True)
        a.panel("front",0,.32,w*.95,.36,.17,.10,"concrete")
    else:
        a.entrance("back",w*.22,1.16,2.10,"metal",False)
    if idx==9:
        mesh.box(w*.31,d*.23,h+.65,.57,.57,1.56,"brick_ochre")
        mesh.box(w*.31,d*.23,h+1.45,.70,.70,.09,"galvanized")
    if idx==14:
        a.panel("front",w*.25,2.86,.16,.61,.14,.24,"sign_green")
        a.panel("front",w*.25,2.86,.61,.16,.15,.24,"sign_green")
    if idx==35:
        a.panel("front",0,3.13,w*.27,.22,2.02,.91,"concrete")
        for x in (-w*.115,w*.115):
            a.panel("front",x,1.50,.33,3.07,.34,1.69,"concrete")
        a.panel("front",0,.125,w*.27,.25,2.15,.94,"concrete")
    if idx==15:
        a.panel("front",0,1.31,w*.60,2.47,.16,.20,"gray")
        for j in range(13):
            a.panel("front",0,.21+j*.177,w*.59,.028,.033,.30,"metal")
    elif idx in (9,11,12,13,14,35,36,37):
        label = {9:"NON",11:"OILA",12:"SARDOR",13:"BARAKA",14:"SHIFO",35:"12-MAKTAB",
                 36:"GULZOR CHOYXONASI",37:"MFY"}[idx]
        sign_z = {13:2.96,35:3.54}.get(idx,2.99)
        a.panel("front",0,sign_z,min(w*.77,len(label)*.41+1),.57,.13,.27,
                "sign_green" if idx==14 else ("teal" if idx in (35,37) else "sign_red"))
        if idx in (12,13,36):
            a.panel("front",0,2.66,w*.91,.09,2.12 if idx==36 else 1.41,1.03 if idx==36 else .69,"roof_red")
        if idx==36:
            for x in (-w*.38,-w*.13,w*.13,w*.38):
                mesh.box(x,-d/2-1.18,1.32,.13,.13,2.64,"wood")
        return label, min(.39,w*.76/max(len(label),1)),sign_z,-d/2-.347
    return None


def scene_setup():
    scene=bpy.context.scene
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    for group in list(scene.collection.children):
        if not group.objects and not group.children:
            bpy.data.collections.remove(group)
    scene.render.engine="CYCLES"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.use_adaptive_sampling=True
    scene.render.resolution_x,scene.render.resolution_y=720,480
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=90
    scene.render.use_persistent_data=True
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.18
    world=scene.world.node_tree
    world.nodes.clear()
    ambient=world.nodes.new("ShaderNodeBackground")
    ambient.inputs["Color"].default_value=(.66,.72,.79,1)
    ambient.inputs["Strength"].default_value=.64
    backdrop=world.nodes.new("ShaderNodeBackground")
    backdrop.inputs["Color"].default_value=(.65,.69,.69,1)
    backdrop.inputs["Strength"].default_value=.95
    ray=world.nodes.new("ShaderNodeLightPath")
    mix=world.nodes.new("ShaderNodeMixShader")
    out=world.nodes.new("ShaderNodeOutputWorld")
    world.links.new(ray.outputs["Is Camera Ray"],mix.inputs[0])
    world.links.new(ambient.outputs[0],mix.inputs[1])
    world.links.new(backdrop.outputs[0],mix.inputs[2])
    world.links.new(mix.outputs[0],out.inputs["Surface"])
    lights=((-.55,-.42,.82,2.15,(1,.91,.80)),(.51,.46,.73,1.02,(.81,.89,1)))
    for i,(x,y,z,power,color) in enumerate(lights):
        sun=bpy.data.lights.new(f"Studio {i+1}","SUN")
        sun.energy=power
        sun.angle=math.radians(14)
        sun.color=color
        obj=bpy.data.objects.new(sun.name,sun)
        scene.collection.objects.link(obj)
        obj.rotation_euler=(-Vector((x,y,z))).to_track_quat("-Z","Y").to_euler()
    camera=bpy.data.objects.new("Orthographic camera",bpy.data.cameras.new("Orthographic camera"))
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera.data.type="ORTHO"
    camera.data.clip_end=400
    return scene,camera


def dims(b):
    outline=b.get("uchastka",b["p"])
    xs,ys=zip(*outline)
    return max(xs)-min(xs),max(ys)-min(ys)


def main(out, subset, blend_path=None, render_only=None):
    records=json.loads(SOURCE.read_text(encoding="utf-8"))["binolar"]
    references=json.loads(REFERENCES.read_text(encoding="utf-8"))
    by_id={place: row["url"] for row in references for place in row["ids"].split()}
    assert set(by_id) == {b["id"] for b in records}
    scene,camera=scene_setup()
    materials=palette()
    ground=Mesh()
    ground.box(0,0,-.14,240,240,.20,"ground")
    platform=ground.object("Studio ground",materials,scene.collection)
    out.mkdir(parents=True,exist_ok=True)
    for b in records:
        n=int(b["id"][1:])
        if subset and n not in subset:
            continue
        place=b["id"]
        group=bpy.data.collections.new(place)
        scene.collection.children.link(group)
        model=Mesh()
        rng=random.Random(870+n*51)
        w,d=dims(b)
        if b["tur"]=="kopqavat":
            apartment(model,w,d,b["qavat"],rng,n)
        elif b["tur"]=="turar":
            house(model,b,w,d,rng)
        else:
            label=public_building(model,b,w,d,rng)
            if label:
                text_mesh(*label,materials,group)
        building=model.object(place,materials,group)
        building["Gulzor ID"] = place
        building["Toshkent reference"] = by_id[place]
        building["Storeys"] = b["qavat"]
        group["Toshkent reference"] = by_id[place]
        bpy.context.view_layer.update()
        assert len(building.data.polygons) > 20 and all(p.area>1e-9 for p in building.data.polygons), place
        x,y,z=zip(*model.vertices)
        height=max(z)-min(z)
        cx,cy,cz=(min(x)+max(x))/2,(min(y)+max(y))/2,(min(z)+max(z))/2
        w,d=max(x)-min(x),max(y)-min(y)
        target=Vector((cx,cy,cz))
        folder=out/place
        folder.mkdir(exist_ok=True)
        view_items = VIEWS.items() if render_only is None or n in render_only else ()
        for suffix,direction in view_items:
            platform.hide_render=suffix!="tepa"
            vector=Vector(direction)
            camera.location=target+vector*max(60,w*2,d*2)
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
            if suffix=="tepa":
                camera.rotation_euler=(0,0,0)
                scale=max(w,1.5*d)
            else:
                scale=max(w if direction[1] else d,1.5*height)
            camera.data.ortho_scale=max(4.5,scale*1.24)
            scene.render.filepath=str(folder/f"{place}_{suffix}.jpg")
            bpy.ops.render.render(write_still=True)
        print(f"RESULT {place} {len(building.data.polygons)} faces, {height:.1f}m, {len(view_items)} views",flush=True)
        if blend_path:
            group.hide_render = True
            group.asset_mark()
            group.instance_offset = ((n-1)%6*70,(n-1)//6*49,0)
            for obj in group.objects:
                obj.location += group.instance_offset
        else:
            for obj in list(group.objects):
                data=obj.data
                bpy.data.objects.remove(obj,do_unlink=True)
                if not data.users:
                    (bpy.data.meshes if isinstance(data,bpy.types.Mesh) else bpy.data.curves).remove(data)
            bpy.data.collections.remove(group)
    if blend_path:
        for group in scene.collection.children:
            group.hide_render = False
        for obj in list(scene.objects):
            if obj in scene.collection.objects.values():
                bpy.data.objects.remove(obj,do_unlink=True)
        scene.unit_settings.system = "METRIC"
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    view = area.spaces.active.region_3d
                    view.view_location = (170,140,0)
                    view.view_distance = 415
                    view.view_rotation = Vector((-.20,.50,-1)).to_track_quat("-Z","Y")
                    view.view_perspective = "ORTHO"
                    area.spaces.active.shading.color_type = "MATERIAL"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))


if __name__ == "__main__":
    output,*ids=sys.argv[sys.argv.index("--")+1:]
    blend = None
    if ids and ids[0].endswith(".blend"):
        blend = Path(ids.pop(0)).resolve()
    main(Path(output).resolve(),{int(x) for x in ids},blend)
