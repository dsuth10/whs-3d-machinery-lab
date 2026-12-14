"""Read-only check of bucket opening about local glTF +Z in the corrected rig."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import runpy
from time import perf_counter

import bpy
from mathutils import Matrix


HERE = Path(__file__).resolve().parent
KUBOTA = HERE.parent
RIG = KUBOTA / "corrected" / "motion.blend"
CORRECTED = KUBOTA / "corrected" / "correct_bucket.py"
MOTION = KUBOTA / "motion" / "check_motion.py"
RECORD = KUBOTA / "motion" / "motion.json"
MIN_CLEARANCE_MM = 25
MIN_INSERTION_MM = 35
MIN_EXPOSED_MM = 35
MAX_PIN_GAP_MM = 0.10
ANGLES = range(-69,37)
AEST = timezone(timedelta(hours=10),"AEST")


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def hashes():
    return {path.name:hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (RIG,CORRECTED,MOTION,RECORD)}


def pose_definitions():
    poses=json.loads(RECORD.read_text(encoding="utf-8"))["key_poses"]
    return {
        "reach":{"upper":28,"boom":-30,"arm":-103},
        "curl_start":{"upper":28,"boom":-45,"arm":-105},
        "folded":{joint:poses["folded"]["offsets_deg"][joint] for joint in ("upper","boom","arm")},
        "raised":{"upper":28,**{joint:poses["raised"]["offsets_deg"][joint] for joint in ("boom","arm")}},
    }


def tooth_edge(scene, extension_angle):
    """Choose the longest descending cutting flank on the bevelled centre tooth."""
    tooth=scene.objects["bucket_tooth_3"]
    pivot=scene.objects["bucket"].matrix_world.inverted()
    to_design=Matrix.Rotation(math.radians(extension_angle),3,"Y")
    points=[to_design @ (pivot @ (tooth.matrix_world @ vertex.co)) for vertex in tooth.data.vertices]
    candidates=[]
    for edge in tooth.data.edges:
        a,b=sorted(edge.vertices,key=lambda index:points[index].x)
        v=points[b]-points[a]
        if v.x>0.12 and v.z<-0.03 and abs(v.y)<0.0001:
            candidates.append((v.length,a,b))
    assert candidates
    _,tail,tip=max(candidates)
    return tail,tip


def flank_measure(scene,edge):
    tooth=scene.objects["bucket_tooth_3"]
    upper=scene.objects["upper"].matrix_world.inverted()
    tail,tip=(upper @ tooth.matrix_world @ tooth.data.vertices[index].co for index in edge)
    span=tip-tail
    return {
        "degrees_from_vertical_down":round(math.degrees(math.atan2(span.x,-span.z)),4),
        "horizontal_tip_offset_mm":round(span.x*1000,4),
        "vertical_tip_offset_mm":round(span.z*1000,4),
        "tooth_tip_upper_x_mm":round(tip.x*1000,3),
    }


def segments(values):
    out=[]
    for value in values:
        if out and value==out[-1][1]+1:
            out[-1][1]=value
        else:
            out.append([value,value])
    return out


def summarise(rows):
    pass_range=segments([row["bucket_gltf_deg"] for row in rows if row["passes"]])
    reach_end=next((segment for segment in pass_range if 36 in segment),None)
    failures={}
    for reason in sorted({reason for row in rows for reason in row["fails"]}):
        failures[reason]=segments([row["bucket_gltf_deg"] for row in rows if reason in row["fails"]])
    vertical_nearest=min(rows,key=lambda row:abs(row["flank"]["degrees_from_vertical_down"]))
    return {
        "pass_segments_gltf_deg":pass_range,
        "segment_connected_to_36_gltf_deg":reach_end,
        "failed_segments_by_reason_gltf_deg":failures,
        "minimum_ground_clearance_mm":min(row["ground_mm"] for row in rows),
        "maximum_cylinder_pin_gap_mm":max(row["max_cylinder_pin_gap_mm"] for row in rows),
        "maximum_stick_pin_radial_gap_mm":max(row["stick_pin_radial_gap_mm"] for row in rows),
        "minimum_gland_insertion_mm":min(row["minimum_shaft_overlap_mm"] for row in rows),
        "minimum_exposed_shaft_mm":min(row["minimum_exposed_shaft_mm"] for row in rows),
        "bucket_cylinder_span_mm":[min(row["bucket_cylinder_span_mm"] for row in rows),
                                   max(row["bucket_cylinder_span_mm"] for row in rows)],
        "nearest_sample_to_vertical_gltf_deg":vertical_nearest["bucket_gltf_deg"],
        "estimated_exact_vertical_gltf_deg":round(vertical_nearest["bucket_gltf_deg"]-
            vertical_nearest["flank"]["degrees_from_vertical_down"],4),
        "flank_at_minus_69":rows[0]["flank"],
        "minus_69_passes":rows[0]["passes"],
        "plus_36_passes":rows[-1]["passes"],
    }


def main():
    assert bpy.app.background and not bpy.data.filepath
    started,t0=now(),perf_counter()
    original=hashes()
    corrected=runpy.run_path(str(CORRECTED))
    motion=runpy.run_path(str(MOTION))
    assert bpy.ops.wm.open_mainfile(filepath=str(RIG),use_scripts=False,load_ui=False)=={"FINISHED"}
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    survey=motion["Survey"](scene)
    defined=pose_definitions()
    edge=tooth_edge(scene,corrected["EXTENSION_ROTATION"])
    result={}
    for name,pose in defined.items():
        rows=[]
        for angle in ANGLES:
            # +Y Blender rotation maps to -Z in the glTF frame.
            survey.apply((pose["upper"],-pose["boom"],-pose["arm"],-angle))
            ground,lowest=motion["moving_ground"]()
            model_contacts=survey.collision()
            stick_contacts=corrected["bucket_stick_contact"](scene)
            cylinders=survey.rig_metrics()
            stick_gap=corrected["pin_checks"](scene)
            max_gap=max(max(row["base_pin_gap_mm"],row["rod_pin_gap_mm"]) for row in cylinders.values())
            overlap=min(row["shaft_insertion_mm"] for row in cylinders.values())
            exposed=min(row["exposed_shaft_mm"] for row in cylinders.values())
            fails=[]
            if ground*1000<MIN_CLEARANCE_MM:
                fails.append("ground_margin" if ground>=0 else "ground_penetration")
            if model_contacts:
                fails.append("major_mesh_contact")
            if stick_contacts:
                fails.append("bucket_stick_contact")
            if overlap<MIN_INSERTION_MM or exposed<MIN_EXPOSED_MM or max_gap>=MAX_PIN_GAP_MM:
                fails.append("cylinder_limit")
            rows.append({
                "bucket_gltf_deg":angle, "passes":not fails, "fails":fails,
                "ground_mm":round(ground*1000,3),"lowest_moving_part":lowest,
                "major_mesh_contacts":model_contacts,"bucket_stick_contacts":stick_contacts,
                "max_cylinder_pin_gap_mm":max_gap,"stick_pin_radial_gap_mm":round(stick_gap,6),
                "minimum_shaft_overlap_mm":overlap,"minimum_exposed_shaft_mm":exposed,
                "bucket_cylinder_span_mm":cylinders["bucket"]["span_mm"],
                "flank":flank_measure(scene,edge),
            })
        result[name]={"pose_gltf_degrees":pose,"summary":summarise(rows),"samples":rows}
        print("OPENING_POSE",name,json.dumps(result[name]["summary"]),flush=True)
    assert hashes()==original
    output={"started_aest":started,"finished_aest":now(),"runtime_s":round(perf_counter()-t0,3),
            "source_sha256":original,"checks":424,"sweep_deg":[-69,36,1],
            "limits":{"ground_mm":MIN_CLEARANCE_MM,"cylinder_insertion_mm":MIN_INSERTION_MM,
                      "exposed_shaft_mm":MIN_EXPOSED_MM,"pin_gap_mm":MAX_PIN_GAP_MM},
            "measured_centre_tooth_edge_vertex_ids":edge,"poses":result}
    (HERE/"opening-results.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    print("OPENING_DONE",output["finished_aest"],output["runtime_s"],flush=True)


if __name__=="__main__":
    main()
