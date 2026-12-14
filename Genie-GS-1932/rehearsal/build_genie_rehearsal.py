"""Build or verify a schematic GS-1932 rehearsal scene with native drivers."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import radians, sqrt
from pathlib import Path
import sys
from time import perf_counter

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector


FILE = Path(__file__).resolve() if "__file__" in globals() else None
OUT = FILE.parent if FILE else None
SOURCE = OUT.parent / "GS-1932-2026-en-AU.pdf" if OUT else None
NAME = "GS-1932-rehearsal.blend"
AEST = timezone(timedelta(hours=10), "AEST")
BASE_Z = 0.550
LOW_Z,HIGH_Z = 0.890,5.640
PLATFORM_PIN_DROP = 0.080
STAGES = 3
LINK_LENGTH = 1.820
LEFT_X = -0.908
DECK_TRAVEL = 0.910
FPS = 24
PHASES = ((1,"Stowed"),(12,"Raise"),(132,"Platform up"),(168,"Deck out"),
          (192,"Retract deck"),(228,"Deck in"),(348,"Platform down"),(360,"Hold"))
COLLECTIONS = (
    "01 Base and wheels", "02 Crossed links and pins", "03 Platform",
    "04 Fixed rails", "05 Sliding deck and rails",
)
PIVOT_Z = f"{LOW_Z-PLATFORM_PIN_DROP}+{HIGH_Z-LOW_Z}*min(1,max(0,lift))"
STEP_Z = f"(({PIVOT_Z})-{BASE_Z})/{STAGES}"
SPAN = f"sqrt({LINK_LENGTH}*{LINK_LENGTH}-({STEP_Z})*({STEP_Z}))"
RIGHT_X = f"{LEFT_X}+{SPAN}"


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def material(name,rgb,roughness=0.4,metal=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=mat.diffuse_color
    shader.inputs["Roughness"].default_value=roughness
    shader.inputs["Metallic"].default_value=metal
    return mat


def collection(scene,name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def relocate(obj,group,parent=None):
    group.objects.link(obj)
    for old in tuple(obj.users_collection):
        if old!=group:
            old.objects.unlink(obj)
    obj.parent=parent
    return obj


def empty(name,group,where=(0,0,0),parent=None):
    obj=bpy.data.objects.new(name,None)
    group.objects.link(obj)
    obj.parent=parent
    obj.location=where
    obj.empty_display_size=0.05
    return obj


def drive(obj,axis,control,field,expression):
    fcurve=obj.driver_add("location",axis)
    driver=fcurve.driver
    driver.type="SCRIPTED"
    value=driver.variables.new()
    value.name=field
    value.type="SINGLE_PROP"
    value.targets[0].id=control
    value.targets[0].data_path=f'["{field}"]'
    driver.expression=expression
    assert driver.is_simple_expression,(obj.name,driver.expression)


def box(name,at,size,mat,group,parent=None,bevel=0.007):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    obj=bpy.context.object
    obj.name=obj.data.name=name
    obj.data.transform(Matrix.Diagonal((*size,1)))
    obj.data.materials.append(mat)
    if bevel:
        mod=obj.modifiers.new("Editable edge radius","BEVEL")
        mod.width,mod.segments=bevel,2
        mod.harden_normals=True
    return relocate(obj,group,parent)


def cylinder_y(name,at,radius,width,mat,group,parent=None,sides=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides,radius=radius,depth=width,location=at,
                                       rotation=(radians(90),0,0))
    obj=bpy.context.object
    obj.name=obj.data.name=name
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth=abs(face.normal.z)<0.98 and sides>8
    return relocate(obj,group,parent)


def beam(name,a,b,width,depth,mat,group,parent=None):
    a,b=Vector(a),Vector(b)
    vec=b-a
    obj=box(name,(a+b)/2,(width,depth,vec.length),mat,group,parent,0.003)
    obj.rotation_euler=vec.to_track_quat("Z","Y").to_euler()
    return obj


def attach(obj,lower,upper):
    location=obj.constraints.new("COPY_LOCATION")
    location.name="Lower pin centre"
    location.target=lower
    rotation=obj.constraints.new("DAMPED_TRACK")
    rotation.name="Aim constant-length link at upper pin"
    rotation.track_axis="TRACK_Z"
    rotation.target=upper


def build_base(group,m):
    box("Lower chassis envelope",(0,0,0.275),(1.880,0.706,0.350),m["blue"],group,bevel=0.029)
    box("Lower centre pan",(0,0,0.132),(1.072,0.557,0.064),m["dark"],group,bevel=0.012)
    box("Chassis guide beams",(0,0,0.496),(1.861,0.731,0.079),m["blue"],group,bevel=0.014)
    for x,axle in ((-0.775,"front"),(0.775,"rear")):
        locator=empty(f"{axle}_axle_datum",group,(x,0,0.155))
        locator.hide_set(True)
        cylinder_y(f"{axle}_axle_casting",(x,0,0.155),0.043,0.672,m["dark"],group)
        for sign,side in ((-1,"left"),(1,"right")):
            y=sign*0.350
            cylinder_y(f"solid_tyre_{axle}_{side}",(x,y,0.155),0.155,0.110,m["tyre"],group,sides=48)
            cylinder_y(f"rim_{axle}_{side}",(x,y+sign*0.051,0.155),0.101,0.008,m["iron"],group)
            cylinder_y(f"hub_{axle}_{side}",(x,y+sign*0.052,0.155),0.052,0.006,m["dark"],group)
    for side,sign in (("left",-1),("right",1)):
        y=sign*0.365
        box(f"Service panel {side}",(0.113,y,0.298),(1.030,0.030,0.251),m["blue_dark"],group,bevel=0.018)
        box(f"Panel handle {side}",(0.474,y+sign*0.016,0.311),(0.097,0.018,0.025),m["dark"],group)
        box(f"Lower slide track {side}",(0,sign*0.258,0.523),(1.840,0.087,0.044),m["dark"],group,bevel=0.005)


def joint(group,control,name,level,fraction,y):
    x=LEFT_X if fraction==0 else 0
    obj=empty(name,group,(x,y,BASE_Z))
    if fraction:
        drive(obj,0,control,"lift",f"{LEFT_X}+{fraction}*({SPAN})")
    if level:
        drive(obj,2,control,"lift",f"{BASE_Z}+{level}*({STEP_Z})")
    obj.hide_set(True)
    return obj


def build_links(group,control,m):
    for side,sign in (("left",-1),("right",1)):
        central_y=sign*0.258
        for level in range(STAGES+1):
            for end,fraction in (("fixed",0),("sliding",1)):
                pivot=joint(group,control,f"{side}_level{level}_{end}_pin",level,fraction,central_y)
                cylinder_y(f"{side}_level{level}_{end}_shaft",(0,0,0),0.029,0.120,m["iron"],group,pivot)
                if end=="sliding" and level in (0,STAGES):
                    box(f"{side}_level{level}_roller_carriage",(0,0,0),(0.053,0.090,0.056),
                        m["dark"],group,pivot,0.004)
        for i in range(STAGES):
            cross=joint(group,control,f"{side}_stage{i+1}_cross_pin",i+0.5,0.5,central_y)
            cylinder_y(f"{side}_stage{i+1}_cross_shaft",(0,0,0),0.033,0.124,m["iron"],group,cross)
            for letter, lower, upper, lane in (("A",0,1,-1),("B",1,0,1)):
                y=central_y+lane*0.0245
                start=joint(group,control,f"{side}_stage{i+1}_{letter}_lower",i,lower,y)
                end=joint(group,control,f"{side}_stage{i+1}_{letter}_upper",i+1,upper,y)
                anchor=empty(f"Link {side} {i+1} {letter}",group)
                anchor["pin_to_pin_m"]=LINK_LENGTH
                anchor["lower_pin"]=start.name
                anchor["upper_pin"]=end.name
                attach(anchor,start,end)
                box(f"Link section {side} {i+1} {letter}",(0,0,LINK_LENGTH/2),
                    (0.058,0.030,LINK_LENGTH+0.024),m["link_a" if letter=="A" else "link_b"],group,anchor,0.006)


def build_platform(group,platform,m):
    box("Main platform floor",(0,0,-0.027),(1.880,0.780,0.054),m["dark"],group,platform,0.005)
    for sign,side in ((-1,"left"),(1,"right")):
        box(f"Platform longitudinal flange {side}",(0,sign*0.361,-0.064),(1.877,0.052,0.075),
            m["blue"],group,platform)
        box(f"Upper slider track {side}",(0,sign*0.258,-0.080),(1.846,0.072,0.036),
            m["dark"],group,platform,0.004)
    box("Rear platform crossmember",(0.873,0,-0.066),(0.098,0.712,0.066),m["blue"],group,platform)


def build_rails(group,platform,m):
    for sign,side in ((-1,"left"),(1,"right")):
        y=sign*0.371
        for x,label in ((-0.922,"front"),(-0.244,"middle"),(0.922,"rear")):
            box(f"Fixed {side} {label} post",(x,y,0.551),(0.036,0.037,1.102),m["blue"],group,platform)
            box(f"Fixed {side} {label} cap",(x,y,1.105),(0.035,0.037,0.010),m["dark"],group,platform,0.003)
        for height,label in ((1.082,"top"),(0.559,"middle")):
            box(f"Fixed {side} {label} rail",(0,y,height),(1.867,0.037,0.036),m["blue"],group,platform)
        box(f"Fixed {side} toe board",(0,y-0.004*sign,0.072),(1.868,0.031,0.144),
            m["blue"],group,platform,0.004)
    for height,label in ((1.082,"top"),(0.563,"middle")):
        box(f"Rear access gate {label}",(0.921,0,height),(0.036,0.726,0.036),m["blue_dark"],group,platform)
    box("Rear gate upright",(0.921,0,0.811),(0.032,0.030,0.517),m["blue_dark"],group,platform)
    box("Rear toe board",(0.924,0,0.075),(0.028,0.722,0.150),m["blue"],group,platform,0.004)


def build_extension(group,platform,control,m):
    slide=empty("Deck slide carrier",group,parent=platform)
    drive(slide,0,control,"deck",f"-{DECK_TRAVEL}*min(1,max(0,deck))")
    slide.hide_set(True)
    box("Sliding floor panel",(-0.424,0,0.007),(1.032,0.680,0.014),m["slide"],group,slide,0.003)
    for sign,side in ((-1,"left"),(1,"right")):
        y=sign*0.318
        for x,label in ((-0.922,"outer"),(0.045,"inner")):
            box(f"Extension {side} {label} post",(x,y,0.539),(0.030,0.028,1.078),m["slide"],group,slide,0.004)
        for z,label in ((1.066,"top"),(0.553,"middle")):
            box(f"Nested extension {side} {label} rail",(-0.439,y,z),(0.999,0.028,0.027),
                m["slide"],group,slide,0.005)
        box(f"Extension {side} toe board",(-0.425,y,0.077),(1.020,0.022,0.134),m["slide"],group,slide,0.003)
    for z,label in ((1.066,"top"),(0.553,"middle")):
        box(f"Extension end {label} rail",(-0.923,0,z),(0.032,0.655,0.029),m["slide"],group,slide,0.003)
    box("Extension front toe board",(-0.923,0,0.077),(0.032,0.665,0.134),m["slide"],group,slide,0.003)
    box("Schematic control head",(-0.865,-0.267,1.020),(0.143,0.118,0.080),m["dark"],group,slide,0.012)
    return slide


def key_controls(control):
    for frame,lift,deck in ((1,0,0),(12,0,0),(132,1,0),(168,1,1),
                            (192,1,1),(228,1,0),(348,0,0),(360,0,0)):
        for field,value in (("lift",lift),("deck",deck)):
            control[field]=value
            control.keyframe_insert(data_path=f'["{field}"]',frame=frame,group="Rehearsal")
    action=control.animation_data
    curves=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    for curve in curves:
        for key in curve.keyframe_points:
            key.interpolation="BEZIER"
            key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"


def studio(scene,group):
    camera=bpy.data.objects.new("Full-height rehearsal camera",bpy.data.cameras.new("Full-height rehearsal camera"))
    group.objects.link(camera)
    camera.location=(5.1,-11.1,5.22)
    camera.rotation_euler=(Vector((-0.31,0,3.26))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=7.60
    scene.camera=camera
    for name,loc,energy,size,colour in (
        ("Soft cool key",(-3,-4,8),850,5,(0.70,0.83,1.0)),
        ("Warm separation",(3,3,7),1050,4,(1.0,0.68,0.38)),
    ):
        light=bpy.data.lights.new(name,"AREA")
        light.energy,light.size,light.color=energy,size,colour
        obj=bpy.data.objects.new(name,light)
        group.objects.link(obj)
        obj.location=loc
        obj.rotation_euler=(Vector((0,0,2.8))-obj.location).to_track_quat("-Z","Y").to_euler()
        obj.hide_set(True)
    scene.render.resolution_x,scene.render.resolution_y=960,1200
    scene.render.resolution_percentage=100
    camera.hide_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view=area.spaces.active
                view.shading.type="SOLID"
                view.shading.color_type="MATERIAL"
                view.overlay.show_floor=False
                view.overlay.show_relationship_lines=False
                view.region_3d.view_perspective="ORTHO"
                view.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                view.region_3d.view_location=Vector((0,0,1.0))
                view.region_3d.view_distance=4.1


def visible_stages(show_all):
    root=bpy.context.view_layer.layer_collection
    for i,name in enumerate(COLLECTIONS):
        root.children[name].hide_viewport=not show_all and i>0
    bpy.context.view_layer.update()


def build_in_empty_scene(base_only=False):
    scene=bpy.context.scene
    if scene.objects or any(bpy.data.collections.get(name) for name in COLLECTIONS):
        raise RuntimeError("Open a fresh Blender file with an empty scene before running the rehearsal builder.")
    scene.name="GS-1932 staged rehearsal"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene.render.fps=FPS
    scene.frame_start,scene.frame_end=1,360
    controls=collection(scene,"00 Rehearsal controls")
    groups=[collection(scene,name) for name in COLLECTIONS]
    camera_group=collection(scene,"06 Rehearsal camera and lights")
    m={
        "blue":material("Genie study blue",(0.025,0.245,0.498),0.40,0.13),
        "blue_dark":material("Schematic deep blue",(0.030,0.125,0.260),0.44,0.16),
        "dark":material("Graphite",(0.046,0.061,0.073),0.52,0.21),
        "tyre":material("Grey non-marking tyre",(0.148,0.169,0.177),0.80,0),
        "iron":material("Bright schematic pin",(0.50,0.55,0.59),0.37,0.44),
        "link_a":material("Silver scissor link A",(0.38,0.46,0.56),0.38,0.35),
        "link_b":material("Slate scissor link B",(0.175,0.246,0.300),0.43,0.38),
        "slide":material("Amber extension assembly",(0.83,0.345,0.028),0.42,0.1),
    }
    control=empty("CTRL - Lift and Deck",controls)
    for field,description in (("lift","Normalised platform travel, 0 stowed, 1 full height"),
                              ("deck","Normalised independent deck travel, 0 in, 1 out")):
        control[field]=0.0
        control.id_properties_ui(field).update(min=0.0,max=1.0,description=description)
    control.empty_display_size=0.08
    platform=empty("Platform level carrier",controls)
    drive(platform,2,control,"lift",f"{LOW_Z}+{HIGH_Z-LOW_Z}*min(1,max(0,lift))")
    platform.hide_set(True)
    build_base(groups[0],m)
    build_links(groups[1],control,m)
    build_platform(groups[2],platform,m)
    build_rails(groups[3],platform,m)
    build_extension(groups[4],platform,control,m)
    key_controls(control)
    studio(scene,camera_group)
    for frame,title in PHASES:
        scene.timeline_markers.new(title,frame=frame)
    scene.frame_set(1)
    bpy.ops.object.select_all(action="DESELECT")
    control.select_set(True)
    bpy.context.view_layer.objects.active=control
    visible_stages(not base_only)
    return scene


def bounds(objects):
    points=[obj.matrix_world@v.co for obj in objects if obj.type=="MESH" for v in obj.data.vertices]
    return [round(max(p[i] for p in points)-min(p[i] for p in points),7) for i in range(3)]


def check(scene):
    objects=scene.objects
    mesh_groups=[bpy.data.collections[name] for name in COLLECTIONS]
    all_parts=[obj for group in mesh_groups for obj in group.objects if obj.type=="MESH"]
    layer=bpy.context.view_layer
    stage_visibility=[]
    for count in range(1,len(COLLECTIONS)+1):
        for i,name in enumerate(COLLECTIONS):
            layer.layer_collection.children[name].hide_viewport=i>=count
        layer.update()
        shown=[len([o for o in group.objects if o.type=="MESH" and o.visible_get()]) for group in mesh_groups]
        assert all(bool(n)==(index<count) for index,n in enumerate(shown)),(count,shown)
        stage_visibility.append(shown)
    links=[obj for obj in objects if "pin_to_pin_m" in obj]
    drivers=[curve for obj in objects if obj.animation_data for curve in obj.animation_data.drivers]
    assert len(links)==12 and drivers and all(curve.driver.is_simple_expression for curve in drivers)
    measurements={}
    max_length_error=max_pin_error=max_level_error=0
    translation={obj:obj.matrix_world.copy() for obj in mesh_groups[0].objects}
    platform=objects["Platform level carrier"]
    slide=objects["Deck slide carrier"]
    ctrl=objects["CTRL - Lift and Deck"]
    sample_times=[i/2 for i in range(2,721)]
    for t in sample_times:
        frame=int(t)
        scene.frame_set(frame,subframe=t-frame)
        assert all(obj.matrix_world==matrix for obj,matrix in translation.items())
        expected_floor=LOW_Z+(HIGH_Z-LOW_Z)*ctrl["lift"]
        assert abs(platform.matrix_world.translation.z-expected_floor)<2e-6
        assert abs(slide.location.x+DECK_TRAVEL*ctrl["deck"])<2e-6
        for obj in links:
            first=objects[obj["lower_pin"]].matrix_world.translation
            last=objects[obj["upper_pin"]].matrix_world.translation
            max_length_error=max(max_length_error,abs((last-first).length-LINK_LENGTH))
            tip=obj.matrix_world@Vector((0,0,LINK_LENGTH))
            max_pin_error=max(max_pin_error,(tip-last).length,(obj.matrix_world.translation-first).length)
        floor=objects["Main platform floor"]
        top=[floor.matrix_world@Vector((x,y,0.027)) for x in (-0.94,0.94) for y in (-0.39,0.39)]
        max_level_error=max(max_level_error,max(p.z for p in top)-min(p.z for p in top))
        if t in (1,132,168,228,348):
            measurements[str(frame)]={"platform_floor_m":round(top[0].z,6),
                "deck_travel_m":round(-slide.location.x,6),"length_width_height_m":bounds(all_parts)}
    assert max_length_error<0.000005 and max_pin_error<0.000005 and max_level_error<0.000001
    assert all(abs(actual-target)<0.00001 for actual,target in
               zip(measurements["1"]["length_width_height_m"],(1.88,0.81,2.0))),measurements
    assert measurements["132"]["platform_floor_m"]==5.64 and measurements["132"]["deck_travel_m"]==0
    assert measurements["168"]["deck_travel_m"]==0.91 and abs(measurements["168"]["length_width_height_m"][0]-2.79)<0.00001,measurements
    assert measurements["228"]["platform_floor_m"]==5.64 and measurements["348"]["platform_floor_m"]==0.89
    framing={}
    for frame in (1,132,168):
        scene.frame_set(frame)
        points=[world_to_camera_view(scene,scene.camera,obj.matrix_world@Vector(corner))
                for obj in all_parts for corner in obj.bound_box]
        clip=[round(fn(p[i] for p in points),4) for i in (0,1) for fn in (min,max)]
        assert min(clip[0],clip[2])>0.02 and max(clip[1],clip[3])<0.98,(frame,clip)
        framing[str(frame)]=clip
    return {"sample_count":len(sample_times),"link_count":len(links),"simple_drivers":len(drivers),
            "link_length_mm":LINK_LENGTH*1000,"maximum_link_length_error_mm":round(max_length_error*1000,6),
            "maximum_pin_alignment_error_mm":round(max_pin_error*1000,6),
            "maximum_platform_corner_height_difference_mm":round(max_level_error*1000,6),
            "wheelbase_m":round((objects["front_axle_datum"].location-objects["rear_axle_datum"].location).length,3),
            "main_platform_m":bounds([objects["Main platform floor"]])[:2],
            "visible_mesh_counts_by_reveal":stage_visibility,"camera_bounds_xy":framing,
            "endpoints":measurements}


def background(mode):
    assert bpy.app.background and not bpy.data.filepath
    started,t=now(),perf_counter()
    if mode=="build":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=build_in_empty_scene(base_only=True)
        bpy.context.preferences.filepaths.save_version=0
        assert bpy.ops.wm.save_as_mainfile(filepath=str(OUT/NAME),compress=True)=={"FINISHED"}
        print("GENIE_SAVED",started,now(),round(perf_counter()-t,3),flush=True)
    elif mode=="verify":
        assert bpy.ops.wm.open_mainfile(filepath=str(OUT/NAME),use_scripts=False)=={"FINISHED"}
        scene=bpy.context.scene
        reopened=now()
        layers=bpy.context.view_layer.layer_collection.children
        assert not layers[COLLECTIONS[0]].hide_viewport
        assert all(layers[name].hide_viewport for name in COLLECTIONS[1:])
        report=check(scene)
        report.update({"verify_start_aest":started,"opened_aest":reopened,"verify_end_aest":now(),
                       "verify_seconds":round(perf_counter()-t,3),
                       "source_pdf_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                       "blend_bytes":(OUT/NAME).stat().st_size})
        (OUT/"checks.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print("GENIE_VERIFIED",json.dumps(report),flush=True)
    else:
        raise ValueError(mode)


if __name__=="__main__":
    if bpy.app.background:
        mode,=sys.argv[sys.argv.index("--")+1:]
        background(mode)
    else:
        build_in_empty_scene(base_only=True)
