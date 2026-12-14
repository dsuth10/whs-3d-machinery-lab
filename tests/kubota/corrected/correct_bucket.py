"""Rebuild the digging bucket, verify preserved motion and render the scroll shot."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import cos, pi, radians, sin
from pathlib import Path
import runpy
import sys
from time import perf_counter

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
KUBOTA = HERE.parent
SCROLL = KUBOTA.parent / "scroll-film"
MOTION = KUBOTA / "motion"
SOURCE = MOTION / "Kubota-KX080-4-motion.blend"
RIG_FILE = HERE / "motion.blend"
GLB = HERE / "excavator.glb"
SHOT = HERE / "kubota.blend"
INPUTS = (SOURCE, MOTION / "motion.json", MOTION / "check_motion.py", KUBOTA / "model" / "build_excavator.py",
          KUBOTA / "profile.jpg", SCROLL / "build_kubota_shot.py", SCROLL / "build_scroll_film.py")
AEST = timezone(timedelta(hours=10), "AEST")
EXTENSION_FRAME = 89
CURL_START = 110
CURL_END = 144
# Native Y turns opposite glTF +Z. A negative native curl draws the toe
# back inward from the newly oriented cutting plane.
CURL_NATIVE = -36
# Define the silhouette in the extended digging frame, then back-rotate
# into the existing folded bucket pivot's bind coordinates.
EXTENSION_ROTATION = 133
OUTER = [(0.310,-0.101),(0.191,-0.107),(0.029,-0.126),(-0.099,-0.169),
         (-0.188,-0.254),(-0.222,-0.364),(-0.194,-0.470),(-0.111,-0.553),
         (0.020,-0.607),(0.151,-0.614),(0.245,-0.589),(0.296,-0.556)]
INNER = [(0.309,-0.132),(0.196,-0.139),(0.040,-0.158),(-0.075,-0.194),
         (-0.159,-0.275),(-0.184,-0.363),(-0.159,-0.452),(-0.091,-0.521),
         (0.022,-0.567),(0.144,-0.575),(0.232,-0.553),(0.280,-0.529)]
MOUTH_NORMAL = Vector((OUTER[0][1]-OUTER[-1][1],0,OUTER[-1][0]-OUTER[0][0])).normalized()
TOOTH_PROFILE = [(0.265,-0.539),(0.320,-0.541),(0.522,-0.619),
                 (0.522,-0.643),(0.478,-0.651),(0.289,-0.588)]
TEETH = tuple(f"bucket_tooth_{i}" for i in range(1,6))
REQUIRED = {"bucket_curved_shell","bucket_cutting_edge","bucket_tooth_3"}
REPLACED = {"bucket_curved_shell","bucket_cheek_left","bucket_cheek_right","bucket_cutting_edge",
            "bucket_link_left","bucket_link_right","bucket_rod_pin_mount_left","bucket_rod_pin_mount_right",
            *TEETH,*(f"bucket_wear_rib_{i}" for i in range(1,4))}
BORE_R = 0.061
PIN_R = 0.053


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def source_hashes():
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in INPUTS}


def open_file(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=True)=={"FINISHED"}
    return bpy.context.scene


def save(path):
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)=={"FINISHED"}


def reposition(obj, group):
    group.objects.link(obj)
    for old in tuple(obj.users_collection):
        if old!=group:
            old.objects.unlink(obj)
    return obj


def geometry(scene):
    model = runpy.run_path(str(INPUTS[3]))
    bucket = scene.objects["bucket"]
    arm = scene.objects["arm"]
    pivot = bucket.matrix_world.translation.copy()
    bind = Matrix.Rotation(radians(-EXTENSION_ROTATION),3,"Y")
    group = bpy.data.collections["Bucket"]
    arm_group = bpy.data.collections["Arm"]
    steel = bpy.data.materials["Warm grey ground-engaging steel"]
    wear = bpy.data.materials["Polished cutting edges"]
    iron = bpy.data.materials["Graphite cast iron"]
    chrome = bpy.data.materials["Ground hydraulic steel"]
    for name in REPLACED:
        bpy.data.objects.remove(scene.objects[name],do_unlink=True)

    def at(x,y,z):
        return pivot + bind @ Vector((x,y,z))

    def prism(name, profile, lateral, thickness, material, radius=0.007):
        outline = [at(x,0,z) for x,z in profile]
        obj = model["prism"](name,[(p.x,p.z) for p in outline],pivot.y+lateral,
                             thickness,material,bucket,radius)
        return reposition(obj,group)

    prism("bucket_curved_shell",OUTER+INNER[::-1],0,0.720,steel,0.008)
    plate = OUTER + [(0.314,-0.530),(0.326,-0.228)]
    for side,sign in (("left",-1),("right",1)):
        prism(f"bucket_cheek_{side}",plate,sign*0.354,0.036,steel,0.013)
        prism(f"bucket_cheek_wear_{side}",[(0.208,-0.59),(0.291,-0.563),(0.319,-0.524),
                    (0.291,-0.514),(0.255,-0.555),(0.175,-0.575)],sign*0.373,0.010,wear,0.004)
    prism("bucket_cutting_edge",[(0.240,-0.580),(0.289,-0.573),(0.337,-0.551),
                                 (0.308,-0.523),(0.255,-0.546)],0,0.732,wear,0.005)
    for index,name in enumerate(TEETH):
        obj = prism(name,TOOTH_PROFILE,-0.270+index*0.135,0.093,wear,0.007)
        # Locate the real bevelled cutting tip on the mesh, in the design frame.
        points = [bind.inverted() @ ((obj.matrix_world @ v.co)-pivot) for v in obj.data.vertices]
        obj["cutting_tip_vertex"] = max(range(len(points)),key=lambda i:points[i].x-0.20*points[i].z)
    for i,y in enumerate((-0.225,0,0.225),1):
        prism(f"bucket_wear_rib_{i}",[(-0.203,-0.408),(-0.198,-0.478),(-0.117,-0.568),
                (0.019,-0.625),(0.159,-0.633),(0.240,-0.604),(0.235,-0.581),
                (0.151,-0.610),(0.024,-0.601),(-0.100,-0.548),(-0.169,-0.466)],y,0.039,wear,0.009)

    # Two bored, solid plates flank the shortened stick boss. Their bore
    # centres coincide with the unchanged stick/bucket pivot.
    for side,sign in (("left",-1),("right",1)):
        n=48
        rings = []
        for y in (sign*0.144-0.020,sign*0.144+0.020):
            rings.extend([[at(-0.009+0.124*cos(t),y,-0.061+0.149*sin(t))
                            for t in (2*pi*i/n for i in range(n))],
                          [at(BORE_R*cos(t),y,BORE_R*sin(t))
                            for t in (2*pi*i/n for i in range(n))]])
        quads=[]
        for i in range(n):
            j=(i+1)%n
            quads.extend(((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                          (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)))
        ear=model["mesh"](f"bucket_mount_ear_{side}",sum(rings,[]),quads,iron,bucket)
        ear["bore_centre_local_y_m"]=sign*0.144
        ear["bore_radius_m"]=BORE_R
        reposition(ear,group)
    stick_boss = scene.objects["bucket_joint_boss"]
    stick_boss.scale.z *= 0.67
    axle = model["round_bar"]("bucket_pin_axle",pivot-Vector((0,0.176,0)),pivot+Vector((0,0.176,0)),
                             PIN_R,chrome,arm,48,0.002)
    reposition(axle,arm_group)
    for side,sign in (("left",-1),("right",1)):
        pin_axis = pivot+Vector((0,sign*0.152,0))
        locator = model["marker"](f"bucket_bore_axis_{side}",pin_axis,bucket)
        reposition(locator,group)
        locator.hide_set(True)

    # Keep the existing hydraulic pin and cylinder constraints. Two
    # paired cheeks connect the rod cross pin to a secondary ear pin.
    rod_pin = scene.objects["bucket_cylinder_rod_pin"].matrix_world.translation.copy()
    secondary = at(0.030,0,-0.117)
    for side,sign in (("left",-1),("right",1)):
        lateral=Vector((0,sign*0.091,0))
        link=model["beam"](f"bucket_link_{side}",rod_pin+lateral,secondary+lateral,
                          0.070,0.039,iron,bucket,0.012)
        reposition(link,group)
        offset=Vector((0,sign*0.042,0))
        clevis=model["beam"](f"bucket_rod_pin_mount_{side}",rod_pin+offset,rod_pin+lateral,
                            0.055,0.047,iron,bucket,0.008)
        reposition(clevis,group)
    for name,centre,span,radius in (("bucket_secondary_link_pin",secondary,0.292,0.040),
                                    ("bucket_rod_cross_pin",rod_pin,0.213,0.031)):
        pin=model["round_bar"](name,centre-Vector((0,span/2,0)),centre+Vector((0,span/2,0)),
                              radius,chrome,bucket,32,0.003)
        reposition(pin,group)
    bucket["test_delta_degrees"]=CURL_NATIVE
    scene["bucket_update"]="Upper rear bored ears with downward/inward cutting profile and negative Blender Y curl."
    assert REQUIRED <= set(scene.objects.keys())
    bpy.context.view_layer.update()


def coords(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def component_bounds(objects):
    points=[p for obj in objects for p in coords(obj)]
    return [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]


def folded_metrics(scene):
    meshes=[o for o in bpy.data.collections["KX080-4 study"].all_objects if o.type=="MESH"]
    w=component_bounds(meshes)
    roof=max(p.z for p in coords(scene.objects["cab_roof"]))
    pin_gap=(scene.objects["arm"].matrix_world.translation-scene.objects["bucket"].matrix_world.translation).length
    return {"folded_length_mm":round(w[0]*1000,3),"width_mm":round(w[1]*1000,3),
            "cab_height_mm":round(roof*1000,3),"arm_pin_spacing_mm":round(pin_gap*1000,3)}


def glb_export(scene):
    asset=bpy.data.collections["KX080-4 study"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in asset.all_objects:
        obj.hide_set(False)
        obj.select_set(True)
    assert bpy.ops.export_scene.gltf(filepath=str(GLB),export_format="GLB",
            use_selection=True,export_animations=False)=={"FINISHED"}
    raw=GLB.read_bytes()
    json_length=int.from_bytes(raw[12:16],"little")
    schema=json.loads(raw[20:20+json_length])
    assert raw[:4]==b"glTF" and int.from_bytes(raw[8:12],"little")==len(raw)
    nodes={node["name"]:node for node in schema["nodes"]}
    names=[node["name"] for node in schema["nodes"]]
    parent={names[index]:node["name"] for node in schema["nodes"] for index in node.get("children",[])}
    assert REQUIRED <= nodes.keys()
    assert parent["boom"]=="upper" and parent["arm"]=="boom" and parent["bucket"]=="arm"
    assert all(parent[name]=="bucket" for name in REQUIRED)
    assert all(parent[f"bucket_mount_ear_{side}"]=="bucket" for side in ("left","right"))
    assert parent["bucket_pin_axle"]=="arm"
    return len(nodes)


def tip_measure(scene,tooth_name="bucket_tooth_3"):
    upper=scene.objects["upper"].matrix_world.inverted()
    bucket=scene.objects["bucket"]
    tooth=scene.objects[tooth_name]
    tip=upper@tooth.matrix_world@tooth.data.vertices[tooth["cutting_tip_vertex"]].co
    pin=upper@bucket.matrix_world.translation
    cab_points=[upper@p for p in coords(scene.objects["cab_roof"])]
    cab_centre=sum(p.x for p in cab_points)/len(cab_points)
    bind=Matrix.Rotation(radians(-EXTENSION_ROTATION),3,"Y")
    normal=upper.to_3x3()@bucket.matrix_world.to_3x3()@bind@MOUTH_NORMAL
    cut_direction=upper.to_3x3()@bucket.matrix_world.to_3x3()@bind@Vector((0.23,0,-0.088)).normalized()
    return {"tooth_upper_x_mm":round(tip.x*1000,3),
            "tooth_from_pivot_x_mm":round((tip.x-pin.x)*1000,3),
            "tooth_from_cab_x_mm":round((tip.x-cab_centre)*1000,3),
            "tooth_from_pivot_z_mm":round((tip.z-pin.z)*1000,3),
            "mouth_normal_upper_xz":[round(normal.x,4),round(normal.z,4)],
            "cut_direction_upper_xz":[round(cut_direction.x,4),round(cut_direction.z,4)]}


def pin_checks(scene):
    bucket=scene.objects["bucket"]
    origin=bucket.matrix_world.translation
    axle=scene.objects["bucket_pin_axle"]
    z_axis=(axle.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
    assert (axle.matrix_world.translation-origin).length<0.0001
    gaps=[]
    for side in ("left","right"):
        bore=scene.objects[f"bucket_bore_axis_{side}"].matrix_world.translation
        delta=bore-origin
        radial=(delta-delta.dot(z_axis)*z_axis).length
        assert radial<0.0001 and abs(delta.dot(z_axis))<0.176
        gaps.append(radial*1000)
    rod_pin=scene.objects["bucket_cylinder_rod_pin"].matrix_world.translation
    cross_pin=scene.objects["bucket_rod_cross_pin"].matrix_world.translation
    assert (cross_pin-rod_pin).length<0.0001
    return max(gaps)


def bucket_stick_contact(scene):
    arm=scene.objects["arm_weldment"]
    base=coords(arm)
    tree=BVHTree.FromPolygons(base,[tuple(p.vertices) for p in arm.data.polygons])
    pivot=scene.objects["bucket"].matrix_world.translation
    hits=[]
    # Ears and pin interfaces intentionally touch at the hinge. The main
    # bucket casing, edge and teeth should remain clear of the stick.
    for name in ("bucket_curved_shell","bucket_cheek_left","bucket_cheek_right","bucket_cutting_edge",*TEETH):
        obj=scene.objects[name]
        points=coords(obj)
        faces=[tuple(p.vertices) for p in obj.data.polygons]
        other=BVHTree.FromPolygons(points,faces)
        for _,index in tree.overlap(other):
            if min((points[i]-pivot).length for i in faces[index])>0.145:
                hits.append(name)
                break
    return hits


def check(scene, scroll):
    scene.frame_set(1)
    motion=runpy.run_path(str(INPUTS[2]))
    survey=motion["Survey"](scene)
    test_frames=(EXTENSION_FRAME,CURL_START,CURL_END)
    snapshots={}
    pin_gap=0
    arm_gap=0
    minimum_ground=float("inf")
    minimum_insertion=float("inf")
    bounds=[]
    previous_tooth=None
    meshes=[o for o in bpy.data.collections["KX080-4 study"].all_objects if o.type=="MESH"]
    undercarriage=scene.objects["undercarriage"]
    base={obj:obj.matrix_world.copy() for obj in (undercarriage,*undercarriage.children_recursive)}
    for frame in range(1,145):
        scene.frame_set(frame)
        assert all(obj.matrix_world==matrix for obj,matrix in base.items())
        floor,lowest=motion["moving_ground"]()
        collision=survey.collision()
        detailed=bucket_stick_contact(scene)
        assert floor>=0.025 and not collision and not detailed,(frame,floor,lowest,collision,detailed)
        minimum_ground=min(minimum_ground,floor*1000)
        for cylinder,row in survey.rig_metrics().items():
            g=max(row["base_pin_gap_mm"],row["rod_pin_gap_mm"])
            assert g<0.10 and row["shaft_insertion_mm"]>=35 and row["exposed_shaft_mm"]>=35,(frame,cylinder,row)
            pin_gap=max(pin_gap,g)
            minimum_insertion=min(minimum_insertion,row["shaft_insertion_mm"])
        arm_gap=max(arm_gap,pin_checks(scene))
        projected=scroll["view"](scene,scene.camera,meshes)
        assert projected[0]>=0.380 and projected[1]<=0.992 and projected[2]>=0.030 and projected[3]<=0.970,(frame,projected)
        bounds.append(projected)
        if frame in test_frames or frame>=CURL_START:
            angles=tip_measure(scene)
            if frame in test_frames:
                snapshots[frame]=angles
            if frame>=CURL_START:
                tip=angles["tooth_from_cab_x_mm"]
                assert previous_tooth is None or tip>=previous_tooth-0.2,(frame,previous_tooth,tip)
                previous_tooth=tip
    extended=snapshots[EXTENSION_FRAME]
    assert extended["mouth_normal_upper_xz"][0]>0.90 and extended["mouth_normal_upper_xz"][1]<0
    assert extended["cut_direction_upper_xz"][0]>0.80 and extended["cut_direction_upper_xz"][1]<0
    inward=snapshots[CURL_END]["tooth_from_cab_x_mm"]-snapshots[CURL_START]["tooth_from_cab_x_mm"]
    assert inward>200,(snapshots,inward)
    timeline=[[first,last,title] for first,last,title in scroll["CUES"]]
    return {"checked_frames":144,"tip_inward_travel_mm":round(inward,3),"side_measurements":snapshots,
            "max_stick_bore_radial_gap_mm":round(arm_gap,6),"max_cylinder_pin_gap_mm":pin_gap,
            "minimum_cylinder_overlap_mm":minimum_insertion,"minimum_ground_mm":round(minimum_ground,3),
            "projected_xy":[round(fn(row[i] for row in bounds),4) for i,fn in enumerate((min,max,min,max))],
            "stationary_undercarriage_objects":len(base),"timeline":timeline,
            "interactive_gltf_degrees":{
                "extended":{"upper":28,"boom":-30,"arm":-103,"bucket":0},
                "curl_start":{"upper":28,"boom":-45,"arm":-105,"bucket":0},
                "curl_end":{"upper":28,"boom":-45,"arm":-105,"bucket":-CURL_NATIVE}}}


def configure_shot(scene,scroll):
    scene.frame_start,scene.frame_end=1,144
    scene.name="KX080-4 corrected bucket scroll shot"
    shared=scroll["stage"](scene)
    records=scroll["offsets_from_record"]()
    records[-1]=(144,(*records[-1][1][:3],CURL_NATIVE))
    scroll["key_controls"](scene,records)
    for first,last,title in scroll["CUES"]:
        scene.timeline_markers.new(f"{title} ({first:03d} to {last:03d})",frame=first)
    meshes=[obj for obj in bpy.data.collections["KX080-4 study"].all_objects if obj.type=="MESH"]
    scroll["camera_fit"](scene,shared,meshes)


def write_check(result):
    (HERE/"checks.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")


def build():
    start=now()
    original=source_hashes()
    scene=open_file(SOURCE)
    before=folded_metrics(scene)
    geometry(scene)
    after=folded_metrics(scene)
    assert before==after,(before,after)
    scene["preserved_sources"]=json.dumps(original)
    text=bpy.data.texts.get("Start here - KX080-4")
    if text:
        text.clear()
        text.write("Corrected bucket study. The unchanged primary pivot passes through the two upper rear ears.\n"
                   "Use negative Blender local Y to curl inward, equivalent to positive glTF local Z.\n"
                   "See notes.md and checks.json for the verified angles and pin movement.\n")
    save(RIG_FILE)
    nodes=glb_export(scene)
    open_file(RIG_FILE)
    scene=bpy.context.scene
    scroll=runpy.run_path(str(INPUTS[5]))
    configure_shot(scene,scroll)
    result=check(scene,scroll)
    scene.frame_set(1)
    scene.render.filepath="//kubota/frame_"
    save(SHOT)
    assert source_hashes()==original
    result.update({"folded_dimensions_mm":after,"glb_nodes":nodes,"source_hashes":original,
                   "build_start_aest":start,"build_end_aest":now()})
    write_check(result)
    print("CORRECTED_BUILT",json.dumps(result),flush=True)


def proof():
    scene=open_file(SHOT)
    helper=runpy.run_path(str(INPUTS[3]))
    objects=[obj for obj in bpy.data.collections["KX080-4 study"].all_objects if obj.type=="MESH"]
    start=now()
    data=bpy.data.cameras.new("Proof side camera")
    data.type="ORTHO"
    camera=bpy.data.objects.new("Proof side camera",data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    scene.render.resolution_x,scene.render.resolution_y=1920,1080
    for frame,filename in ((89,"side-extended.jpg"),(110,"side-curl-start.jpg"),(144,"side-curled.jpg")):
        timer=perf_counter()
        scene.frame_set(frame)
        basis=scene.objects["upper"].matrix_world
        local=basis.inverted()
        projected=[local@p for obj in objects for p in coords(obj)]
        lo=[min(p[i] for p in projected) for i in range(3)]
        hi=[max(p[i] for p in projected) for i in range(3)]
        ctr=Vector(tuple((a+b)/2 for a,b in zip(lo,hi)))
        camera.location=basis@(ctr+Vector((0,-13,0)))
        helper["aim"](camera,basis@ctr)
        data.ortho_scale=1.10*max(hi[0]-lo[0],16/9*(hi[2]-lo[2]))
        scene.render.filepath=str(HERE/filename)
        assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
        print("PROOF_READY",filename,frame,round(perf_counter()-timer,3),now(),flush=True)
    print("PROOF_DONE",start,now(),flush=True)


def render():
    scene=open_file(SHOT)
    start=perf_counter()
    print("CORRECTED_RENDER_START",now(),flush=True)
    for frame in range(1,145):
        frame_start=perf_counter()
        scene.frame_set(frame)
        scene.render.filepath=str(HERE/"kubota"/f"frame_{frame:04d}.jpg")
        assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
        print("CORRECTED_FRAME",frame,round(perf_counter()-frame_start,3),now(),flush=True)
    assert source_hashes()==json.loads(scene["preserved_sources"])
    print("CORRECTED_RENDER_END",round(perf_counter()-start,3),now(),flush=True)


def compare_native_asset():
    def snapshot(path):
        open_file(path)
        asset=bpy.data.collections["KX080-4 study"]
        saved={}
        for obj in asset.all_objects:
            attributes=(obj.type,obj.parent.name if obj.parent else None,
                        tuple(tuple(row) for row in obj.matrix_basis),
                        tuple(tuple(row) for row in obj.matrix_parent_inverse),
                        tuple((c.type,c.target.name if getattr(c,"target",None) else None,
                               getattr(c,"track_axis",None),c.owner_space,c.target_space) for c in obj.constraints))
            if obj.type=="MESH":
                attributes+=(tuple(tuple(v.co) for v in obj.data.vertices),
                             tuple(tuple(face.vertices) for face in obj.data.polygons),
                             tuple(mat.name for mat in obj.data.materials))
            saved[obj.name]=attributes
        return saved

    before,after=snapshot(SOURCE),snapshot(RIG_FILE)
    preserved=set(before)-REPLACED-{"bucket_joint_boss"}
    mismatches=[name for name in preserved if before[name]!=after.get(name)]
    assert not mismatches,mismatches
    return len(preserved)


def verify():
    scene=open_file(SHOT)
    scroll=runpy.run_path(str(INPUTS[5]))
    scroll["test_authored_keys"](scene)
    result=check(scene,scroll)
    previous=json.loads((HERE/"checks.json").read_text())
    assert all(previous[name]==json.loads(json.dumps(value)) for name,value in result.items())
    sides={}
    per_tooth={name:[] for name in TEETH}
    for frame in range(CURL_START,CURL_END+1):
        scene.frame_set(frame)
        for name in TEETH:
            sampled=tip_measure(scene,name)
            per_tooth[name].append(sampled["tooth_from_cab_x_mm"])
            if frame in (CURL_START,CURL_END):
                sides.setdefault(name,{})[frame]=sampled["tooth_upper_x_mm"]
    tooth_travel={}
    for name,values in per_tooth.items():
        assert all(b>=a-0.2 for a,b in zip(values,values[1:])),name
        assert values[-1]-values[0]>200,name
        tooth_travel[name]={"upper_x_start_mm":sides[name][CURL_START],
                           "upper_x_end_mm":sides[name][CURL_END],
                           "inward_mm":round(values[-1]-values[0],3)}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(GLB))=={"FINISHED"}
    objects=bpy.context.scene.objects
    assert REQUIRED <= set(objects.keys())
    assert all(objects[name].parent==objects["bucket"] for name in REQUIRED)
    assert objects["bucket"].parent==objects["arm"]
    assert len(objects)==previous["glb_nodes"]
    assert pin_checks(bpy.context.scene)<0.1
    preserved=compare_native_asset()
    assert source_hashes()==previous["source_hashes"]
    previous.update({"reopened_tooth_travel":tooth_travel,"native_asset_nodes_preserved":preserved,"verified_aest":now()})
    write_check(previous)
    print("CORRECTED_VERIFIED",now(),"preserved",preserved,json.dumps(tooth_travel),flush=True)


if __name__=="__main__":
    assert bpy.app.background and not bpy.data.filepath
    mode,=sys.argv[sys.argv.index("--")+1:]
    {"build":build,"proof":proof,"verify":verify,"render":render}[mode]()
