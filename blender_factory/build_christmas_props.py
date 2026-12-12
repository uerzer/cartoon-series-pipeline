"""Christmas asset wave 2026-12-12: snowman, gingerbread, toy train.
Blender factory style: canonical clay materials (matte, SSS, fingerprint bump),
hand-sculpted noise displacement, simple armature + sockets, rig-ready.
Run: blender -b --python build_christmas_props.py
"""
import bpy, sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from build_pottery_characters import get_or_create_clay_material, reset_clean_scene, export_asset_files, render_clay_studio_preview

rng = random.Random(20261212)
EXPORT = Path(__file__).parent / "exports"
RENDER = Path(__file__).parent / "previews"

def blob(name, loc, scale, mat, seed=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    # hand-pressed irregularity
    tex = bpy.data.textures.new(name+"_noise", type='CLOUDS')
    tex.noise_scale = 0.55; tex.noise_depth = 2
    disp = o.modifiers.new("clay_hand", 'DISPLACE'); disp.texture = tex
    disp.strength = 0.035; disp.mid_level = 0.5
    sub = o.modifiers.new("smooth", 'SUBSURF'); sub.levels = 1
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=disp.name)
    bpy.ops.object.modifier_apply(modifier=sub.name)
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(get_or_create_clay_material(mat))
    return o

def cyl(name, loc, radius, depth, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=depth, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name
    bev=o.modifiers.new("soft",'BEVEL'); bev.width=radius*0.35; bev.segments=3
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=bev.name)
    for p in o.data.polygons: p.use_smooth=True
    o.data.materials.append(get_or_create_clay_material(mat)); return o

def box(name, loc, scale, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(scale=True)
    bev=o.modifiers.new("soft",'BEVEL'); bev.width=0.045; bev.segments=3
    sub=o.modifiers.new("smooth",'SUBSURF'); sub.levels=1
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.modifier_apply(modifier=bev.name); bpy.ops.object.modifier_apply(modifier=sub.name)
    for p in o.data.polygons: p.use_smooth=True
    o.data.materials.append(get_or_create_clay_material(mat)); return o

def cone(name, loc, r1, depth, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=0.01, depth=depth, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name
    for p in o.data.polygons: p.use_smooth=True
    o.data.materials.append(get_or_create_clay_material(mat)); return o

def join_all(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o=bpy.context.object; o.name=name; return o

def armature(name, bones):
    arm=bpy.data.armatures.new(name); obj=bpy.data.objects.new(name,arm)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode='EDIT')
    for bn,head,tail,parent in bones:
        b=arm.edit_bones.new(bn); b.head=head; b.tail=tail
        if parent: b.parent=arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj

def finish(mesh, arm, asset):
    mesh.parent=arm
    mod=mesh.modifiers.new("Armature",'ARMATURE'); mod.object=arm
    # root socket empty
    sock=bpy.data.objects.new(asset+"_socket_root",None); sock.empty_display_size=0.15
    bpy.context.collection.objects.link(sock); sock.parent=arm
    blend,fbx=export_asset_files(asset, EXPORT)
    try: render_clay_studio_preview(asset, mesh, RENDER)
    except Exception as e: print("preview failed",e)
    print(f"[OK] {asset} -> {fbx}")
    return mesh,arm

def snowman():
    reset_clean_scene(); P=[]
    P.append(blob("body_low",(0,0,0.42),(0.46,0.42,0.42),"Clay_Kaolin"))
    P.append(blob("body_mid",(0,0,1.02),(0.34,0.31,0.32),"Clay_Kaolin"))
    P.append(blob("head",(0,0,1.52),(0.27,0.25,0.26),"Clay_Kaolin"))
    P.append(cone("carrot",(0,-0.34,1.50),0.055,0.34,"Clay_Ochre",(math.radians(96),0,0)))
    for sx in (-1,1):
        P.append(blob("eye",(sx*0.10,-0.23,1.60),(0.035,0.03,0.035),"Clay_EyeBead"))
        P.append(cyl("arm",(sx*0.48,0,1.12),0.035,0.62,"Clay_Umber",(0,math.radians(sx*58),0)))
        P.append(blob("mitten",(sx*0.74,0,1.30),(0.10,0.09,0.11),"Clay_BerryGlaze"))
    for i,z in enumerate((1.08,0.92,0.72)):
        P.append(blob("button",(0,-0.33 if i<2 else -0.42,z),(0.045,0.035,0.045),"Clay_Ironstone"))
    # scarf: torus-ish ring of blobs + tail
    for i in range(12):
        a=i/12*math.tau
        P.append(blob("scarf",(math.cos(a)*0.26,math.sin(a)*0.24,1.30),(0.09,0.09,0.07),"Clay_BerryGlaze" if i%2 else "Clay_Kaolin"))
    P.append(box("scarf_tail",(0.18,-0.30,1.05),(0.09,0.035,0.24),"Clay_BerryGlaze",(math.radians(8),0,math.radians(-6))))
    # hat
    P.append(cyl("hat_brim",(0,0,1.76),0.30,0.05,"Clay_Ironstone"))
    P.append(cyl("hat_top",(0,0,1.94),0.20,0.34,"Clay_Ironstone",(math.radians(4),0,math.radians(3))))
    mesh=join_all(P,"snowman_clay")
    arm=armature("snowman_rig",[("root",(0,0,0),(0,0,0.5),None),("spine",(0,0,0.5),(0,0,1.25),"root"),
        ("head",(0,0,1.25),(0,0,1.75),"spine"),("arm.L",(-0.3,0,1.12),(-0.74,0,1.30),"spine"),
        ("arm.R",(0.3,0,1.12),(0.74,0,1.30),"spine")])
    return finish(mesh,arm,"snowman_clay")

def gingerbread():
    reset_clean_scene(); P=[]
    P.append(blob("body",(0,0,0.62),(0.34,0.16,0.44),"Clay_Earthenware"))
    P.append(blob("head",(0,0,1.28),(0.30,0.17,0.29),"Clay_Earthenware"))
    for sx in (-1,1):
        P.append(cyl("arm",(sx*0.44,0,0.82),0.11,0.52,"Clay_Earthenware",(0,math.radians(sx*72),0)))
        P.append(cyl("leg",(sx*0.17,0,0.16),0.12,0.42,"Clay_Earthenware",(0,math.radians(sx*10),0)))
        P.append(blob("eye",(sx*0.11,-0.16,1.36),(0.04,0.03,0.045),"Clay_Kaolin"))
        P.append(blob("cheek",(sx*0.19,-0.155,1.22),(0.055,0.025,0.04),"Clay_BerryGlaze"))
        # icing cuff
        P.append(blob("cuff",(sx*0.66,0,0.94),(0.12,0.12,0.10),"Clay_Kaolin"))
    # icing smile + buttons (gumdrops)
    for i in range(5):
        a=math.radians(200+i*35)
        P.append(blob("smile",(math.cos(a)*0.13,-0.165,1.24+math.sin(a)*0.07),(0.028,0.02,0.028),"Clay_Kaolin"))
    for z,m in ((0.82,"Clay_BerryGlaze"),(0.62,"Clay_Moss"),(0.42,"Clay_Ochre")):
        P.append(blob("gumdrop",(0,-0.17,z),(0.055,0.04,0.055),m))
    # icing squiggle on head
    for i in range(7):
        P.append(blob("icing",(-0.18+i*0.06,-0.10,1.52+math.sin(i*1.4)*0.03),(0.045,0.05,0.04),"Clay_Kaolin"))
    mesh=join_all(P,"gingerbread_clay")
    arm=armature("gingerbread_rig",[("root",(0,0,0),(0,0,0.45),None),("spine",(0,0,0.45),(0,0,1.0),"root"),
        ("head",(0,0,1.0),(0,0,1.5),"spine"),("arm.L",(-0.3,0,0.82),(-0.66,0,0.94),"spine"),
        ("arm.R",(0.3,0,0.82),(0.66,0,0.94),"spine"),("leg.L",(-0.17,0,0.35),(-0.2,0,0),"root"),
        ("leg.R",(0.17,0,0.35),(0.2,0,0),"root")])
    return finish(mesh,arm,"gingerbread_clay")

def toy_train():
    reset_clean_scene(); P=[]
    # loco body + cab + boiler + chimney + dome
    P.append(box("loco_base",(0,0,0.34),(0.85,0.34,0.14),"Clay_BerryGlaze"))
    P.append(cyl("boiler",(0.34,0,0.62),0.24,0.85,"Clay_Moss",(0,math.radians(90),0)))
    P.append(box("cab",(-0.52,0,0.72),(0.34,0.34,0.42),"Clay_BerryGlaze"))
    P.append(box("cab_roof",(-0.52,0,1.18),(0.42,0.42,0.07),"Clay_Kaolin"))
    P.append(cyl("chimney",(0.66,0,0.98),0.11,0.34,"Clay_Ironstone"))
    P.append(blob("dome",(0.28,0,0.88),(0.14,0.14,0.12),"Clay_Ochre"))
    P.append(blob("lamp",(0.82,0,0.62),(0.09,0.09,0.09),"Clay_Ochre"))
    P.append(cone("cowcatcher",(0.92,0,0.30),0.30,0.34,"Clay_Ochre",(0,math.radians(-90),0)))
    # wagon with gifts
    P.append(box("wagon",(-1.55,0,0.42),(0.55,0.36,0.26),"Clay_Ochre"))
    P.append(box("gift1",(-1.70,0.08,0.82),(0.22,0.22,0.20),"Clay_Moss",(0,0,math.radians(8))))
    P.append(box("gift2",(-1.38,-0.10,0.78),(0.18,0.18,0.16),"Clay_BerryGlaze",(0,0,math.radians(-10))))
    P.append(blob("gift_ball",(-1.55,0,1.02),(0.13,0.13,0.13),"Clay_Kaolin"))
    # wheels (separate names kept via vertex groups after join is complex; wheels as part of mesh, rig bones for spin)
    for x in (0.58,0.05,-0.55,-1.30,-1.82):
        for sy in (-1,1):
            P.append(cyl("wheel",(x,sy*0.36,0.20),0.20,0.09,"Clay_Ironstone",(math.radians(90),0,0)))
            P.append(cyl("hub",(x,sy*0.42,0.20),0.07,0.05,"Clay_Ochre",(math.radians(90),0,0)))
    mesh=join_all(P,"toy_train_clay")
    arm=armature("toy_train_rig",[("root",(0,0,0),(0,0,0.4),None),("loco",(0.3,0,0.4),(0.3,0,0.9),"root"),
        ("wagon",(-1.55,0,0.4),(-1.55,0,0.8),"root"),("chimney",(0.66,0,0.85),(0.66,0,1.2),"loco")])
    return finish(mesh,arm,"toy_train_clay")

if __name__=="__main__":
    snowman(); gingerbread(); toy_train()
    print("=== Christmas asset wave done ===")
