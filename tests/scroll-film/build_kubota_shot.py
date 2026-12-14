"""Build, verify and render the third scroll shot from the checked native rig."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import radians
from pathlib import Path
import runpy
import sys
from time import perf_counter

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


HERE = Path(__file__).resolve().parent
MOTION = HERE.parent / "kubota" / "motion"
RIG = MOTION / "Kubota-KX080-4-motion.blend"
SHOT = HERE / "kubota.blend"
FRAMES = HERE / "kubota"
FILM = HERE / "build_scroll_film.py"
INPUTS = (RIG, MOTION / "motion.json", MOTION / "check_motion.py", FILM)
AEST = timezone(timedelta(hours=10), "AEST")
CONTROLS = {"upper": 2, "boom": 1, "arm": 1, "bucket": 1}
CUES = (
    (1, 8, "Establish folded machine"),
    (9, 30, "Upper slew"),
    (31, 53, "Boom lift"),
    (54, 89, "Arm extension"),
    (90, 110, "Raised reposition"),
    (111, 144, "Bucket curl"),
)
BLOCKS = (
    (1, "folded", 0), (8, "folded", 0), (30, "folded", 28),
    (53, "lift_clear", 28), (69, "half_open", 28), (89, "open_clear", 28),
    (101, "raised", 28), (110, "bucket_neutral", 28), (144, "bucket_curl", 28),
)


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def input_hashes():
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in INPUTS}


def open_file(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False, load_ui=True) == {"FINISHED"}
    return bpy.context.scene


def action_curves(owner):
    data = owner.animation_data
    return data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves


def offsets_from_record():
    data = json.loads(INPUTS[1].read_text(encoding="utf-8"))
    assert data["full_slew_checks"]["folded"]["range_deg"] == [0, 360]
    pairs = {frozenset((left,right)) for row in data["interpolation_paths"].values()
             for left,right in zip(row["keys"],row["keys"][1:])}
    for (_,left,_), (_,right,_) in zip(BLOCKS,BLOCKS[1:]):
        assert left == right or frozenset((left,right)) in pairs, (left,right)
    return [(frame, (yaw, *(-data["key_poses"][key]["offsets_deg"][joint]
                             for joint in ("boom","arm","bucket")))) for frame,key,yaw in BLOCKS]


def key_controls(scene, records):
    for index, (name, axis) in enumerate(CONTROLS.items()):
        obj = scene.objects[name]
        assert obj.rotation_mode == "XYZ"
        for frame, offsets in records:
            obj.rotation_euler[axis] = radians(offsets[index])
            obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=frame, group="Checked joint offsets")
        curve, = action_curves(obj)
        points = curve.keyframe_points
        # All animated joints use the same easing on each checked segment.
        # Horizontal handles keep the actual coupled offsets on that line.
        for i, pt in enumerate(points):
            left = (pt.co.x-points[i-1].co.x)/3 if i else 1
            right = (points[i+1].co.x-pt.co.x)/3 if i+1<len(points) else 1
            pt.interpolation = "BEZIER"
            pt.handle_left_type = pt.handle_right_type = "FREE"
            pt.handle_left = (pt.co.x-left,pt.co.y)
            pt.handle_right = (pt.co.x+right,pt.co.y)
        curve.update()


def stage(scene):
    shared = runpy.run_path(str(FILM))
    previous = bpy.data.collections.get("Inspection studio")
    if previous is not None:
        for obj in tuple(previous.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(previous)
    shared["studio"](scene,"eevee")
    area = shared["area"]
    area("Excavator cool key",(-4.3,-5.1,5.5),(-2.2,-0.6,1.8),1050,(0.56,0.73,1.0),5.2,3.1)
    area("Excavator amber rim",(-1.8,3.8,4.8),(-2.8,-0.6,1.8),1600,(1.0,0.46,0.16),4.8,1.5)
    area("Excavator rear steel separation",(2.2,-0.4,4.5),(0,0,1.2),520,(0.61,0.73,1.0),3.2,1.8)
    area("Excavator low fill",(-7.2,-0.40,2.1),(-4.3,-1,1.1),360,(0.65,0.77,1.0),2.8)
    return shared


def view(scene, camera, meshes):
    result = [world_to_camera_view(scene,camera,obj.matrix_world @ Vector(corner))
              for obj in meshes for corner in obj.bound_box]
    return min(p.x for p in result),max(p.x for p in result),min(p.y for p in result),max(p.y for p in result)


def smooth(values, width=5):
    return [sum(values[max(0,i-width):min(len(values),i+width+1)]) /
            len(values[max(0,i-width):min(len(values),i+width+1)]) for i in range(len(values))]


def camera_fit(scene, shared, meshes):
    centre = Vector((-2.18,-0.46,1.50))
    distances = (14.5,14.35,14.1)
    directions = ((-0.49,-0.84,0.31),(-0.42,-0.89,0.32),(-0.36,-0.93,0.35))
    keys = [(frame,centre + Vector(direction).normalized()*distance,centre,42,0)
            for frame,direction,distance in zip((1,72,144),directions,distances)]
    camera = shared["animation_camera"](scene,keys)
    shifts_x,shifts_y = [],[]
    for frame in range(1,145):
        scene.frame_set(frame)
        x0,x1,y0,y1 = view(scene,camera,meshes)
        shifts_x.append((x0+x1)/2-0.686)
        shifts_y.append(((y0+y1)/2-0.535) * 720/1280)
    for index,(x,y) in enumerate(zip(smooth(shifts_x),smooth(shifts_y)),1):
        camera.data.shift_x,camera.data.shift_y = x,y
        camera.data.keyframe_insert(data_path="shift_x",frame=index)
        camera.data.keyframe_insert(data_path="shift_y",frame=index)
    return camera


def check_shot(scene):
    survey_code = runpy.run_path(str(INPUTS[2]))
    scene.frame_set(1)
    survey = survey_code["Survey"](scene)
    asset = bpy.data.collections["KX080-4 study"]
    meshes = [obj for obj in asset.all_objects if obj.type=="MESH"]
    base = {obj:obj.matrix_world.copy() for obj in
            (scene.objects["undercarriage"],*scene.objects["undercarriage"].children_recursive)}
    max_gaps = dict.fromkeys(("boom","arm","bucket"),0)
    min_overlaps = dict.fromkeys(max_gaps,float("inf"))
    spans = {name:[] for name in max_gaps}
    frame_bounds,clearance = [],[]
    for frame in range(1,145):
        scene.frame_set(frame)
        assert all(obj.matrix_world==matrix for obj,matrix in base.items()), frame
        floor,lowest = survey_code["moving_ground"]()
        hits = survey.collision()
        cylinder_stats = survey.rig_metrics()
        assert floor>=0.025 and not hits,(frame,floor,lowest,hits)
        for cylinder,row in cylinder_stats.items():
            gap = max(row["base_pin_gap_mm"], row["rod_pin_gap_mm"])
            assert gap<0.1 and row["exposed_shaft_mm"]>=35 and row["shaft_insertion_mm"]>=35,(frame,cylinder,row)
            max_gaps[cylinder] = max(max_gaps[cylinder],gap)
            min_overlaps[cylinder] = min(min_overlaps[cylinder],row["shaft_insertion_mm"])
            spans[cylinder].append(row["span_mm"])
        box = view(scene,scene.camera,meshes)
        assert box[0]>=0.380 and box[1]<=0.992 and box[2]>=0.030 and box[3]<=0.970,(frame,box)
        frame_bounds.append(box)
        clearance.append(floor*1000)
    return {
        "checked_frames":144,
        "machine_bounds_xy_screen_fraction":[round(fn(row[i] for row in frame_bounds),4)
                                            for i,fn in enumerate((min,max,min,max))],
        "min_ground_clearance_mm":round(min(clearance),2),
        "stationary_undercarriage_objects":len(base),
        "max_pin_gap_mm":max_gaps,
        "min_shaft_overlap_mm":min_overlaps,
        "cylinder_span_mm":{name:[min(values),max(values)] for name,values in spans.items()},
    }


def test_authored_keys(scene):
    for name,axis in CONTROLS.items():
        curve, = action_curves(scene.objects[name])
        assert curve.data_path=="rotation_euler" and curve.array_index==axis
        assert [round(point.co.x) for point in curve.keyframe_points]==[row[0] for row in BLOCKS]
    assert scene.camera.animation_data and scene.camera.data.animation_data
    assert scene.frame_start==1 and scene.frame_end==144 and scene.render.fps==24


def build():
    started = now()
    hashes = input_hashes()
    scene = open_file(RIG)
    scene.name = "Kubota movement scroll film"
    scene.frame_start,scene.frame_end=1,144
    shared = stage(scene)
    key_controls(scene,offsets_from_record())
    meshes = [obj for obj in bpy.data.collections["KX080-4 study"].all_objects if obj.type=="MESH"]
    camera_fit(scene,shared,meshes)
    test_authored_keys(scene)
    result = check_shot(scene)
    for first,last,name in CUES:
        scene.timeline_markers.new(f"{name} ({first:03d} to {last:03d})",frame=first)
    scene.frame_set(1)
    scene.render.filepath = "//kubota/frame_"
    scene["checked_source_hashes"] = json.dumps(hashes)
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(SHOT),compress=True)=={"FINISHED"}
    assert input_hashes()==hashes
    print("KUBOTA_BUILT",started,now(),json.dumps(result),flush=True)


def verify():
    scene=open_file(SHOT)
    test_authored_keys(scene)
    assert input_hashes()==json.loads(scene["checked_source_hashes"])
    result=check_shot(scene)
    print("KUBOTA_VERIFIED",now(),json.dumps(result),flush=True)


def render(frames):
    scene = open_file(SHOT)
    assert input_hashes() == json.loads(scene["checked_source_hashes"])
    start=perf_counter()
    print("KUBOTA_RENDER_START",frames[0],frames[-1],now(),scene.render.engine,flush=True)
    for frame in frames:
        tick=perf_counter()
        scene.frame_set(frame)
        scene.render.filepath=str(FRAMES / f"frame_{frame:04}.jpg")
        assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
        print("KUBOTA_FRAME",frame,round(perf_counter()-tick,3),now(),flush=True)
    assert input_hashes() == json.loads(scene["checked_source_hashes"])
    print("KUBOTA_RENDER_END",len(frames),round(perf_counter()-start,3),now(),flush=True)


if __name__=="__main__":
    assert bpy.app.background and not bpy.data.filepath
    action,*args = sys.argv[sys.argv.index("--")+1:]
    if action=="build":
        build()
    elif action=="verify":
        verify()
    elif action=="sample":
        render(list(map(int,args)))
    elif action=="render":
        render(list(range(int(args[0]),int(args[1])+1)))
    else:
        raise ValueError(action)
