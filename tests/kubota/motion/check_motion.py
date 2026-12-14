"""Headless motion survey for the existing KX080-4 teaching model."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
from time import perf_counter

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / "model"
PROJECT = MODEL / "Kubota-KX080-4-rigged.blend"
MOTION_BLEND = HERE / "Kubota-KX080-4-motion.blend"
MOTION_GLB = HERE / "excavator-motion.glb"
AEST = timezone(timedelta(hours=10), "AEST")
JOINTS = ("upper", "boom", "arm", "bucket")
LINKS = JOINTS[1:]
PARENTS = ("upper", "boom", "arm")
EXPOSED_MIN = 0.035
INSERTION_MIN = 0.035
GROUPS = {
    "upper": ["cab_roof", "cab_sill", "rear_counterweight", "engine_service_cowl", "upper_turntable_deck",
              "side_glass_upper_door", "front_windscreen"],
    "boom": ["boom_weldment"],
    "arm": ["arm_weldment"],
    "bucket": ["bucket_curved_shell", "bucket_cheek_left", "bucket_cheek_right", "bucket_cutting_edge",
               *[f"bucket_tooth_{i}" for i in range(1, 6)]],
    "base": ["rubber_track_left", "rubber_track_right", "dozer_blade", "blade_cutting_edge", "carbody"],
}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def model_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in MODEL.iterdir() if p.is_file()}


def position(obj):
    return np.array(obj.matrix_world.translation, dtype=float)


def vertices(obj):
    return np.array([obj.matrix_world @ v.co for v in obj.data.vertices])


def ends(obj):
    bottom = min(v.co.z for v in obj.data.vertices)
    top = max(v.co.z for v in obj.data.vertices)
    return tuple(np.array(obj.matrix_world @ Vector((0, 0, z))) for z in (bottom, top))


def around(pivot, angle, vertical=False):
    sin, cos = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    spin = np.array(((cos,-sin,0),(sin,cos,0),(0,0,1)) if vertical else
                    ((cos,0,sin),(0,1,0),(-sin,0,cos)))
    out = np.eye(4)
    out[:3,:3] = spin
    out[:3,3] = pivot - spin @ pivot
    return out


def point(matrix, value):
    return matrix[:3,:3] @ value + matrix[:3,3]


class Survey:
    def __init__(self, scene):
        self.scene = scene
        self.pivots = {name: position(scene.objects[name]) for name in JOINTS}
        self.parts = {name: np.concatenate([vertices(scene.objects[mesh]) for mesh in names])
                      for name, names in GROUPS.items() if name in JOINTS}
        self.actuators = {}
        for name in LINKS:
            prefix = f"{name}_cylinder"
            base, tip = (position(scene.objects[f"{prefix}_{end}_pin"]) for end in ("base","rod"))
            barrel = ends(scene.objects[f"{prefix}_gland"])[1]
            rod_root, rod_tip = ends(scene.objects[f"{prefix}_rod"])
            self.actuators[name] = {
                "base": base, "tip": tip,
                "rest": float(np.linalg.norm(tip - base)),
                "gland": float(np.linalg.norm(barrel - base)),
                "rod_length": float(np.linalg.norm(rod_tip - rod_root)),
            }

    def transforms(self, angles):
        combined = np.eye(4)
        matrices = {}
        for index, name in enumerate(JOINTS):
            combined = combined @ around(self.pivots[name], angles[index], name == "upper")
            matrices[name] = combined
        return matrices

    def spans(self, angles):
        # A cylinder's span depends on its own hinge. Ancestor rotation
        # carries both ends and does not change its length.
        return {name: float(np.linalg.norm(point(around(self.pivots[name], angles[i+1]), a["tip"]) - a["base"]))
                for i, (name, a) in enumerate(self.actuators.items())}

    def metrics(self, angles):
        matrices = self.transforms(angles)
        span = self.spans(angles)
        floor = {name: float((values @ matrix[2,:3] + matrix[2,3]).min())
                 for name, values in self.parts.items() for matrix in (matrices[name],)}
        return span, floor

    def apply(self, angles):
        for angle, name in zip(angles, JOINTS):
            self.scene.objects[name].rotation_euler[2 if name == "upper" else 1] = math.radians(angle)
        bpy.context.view_layer.update()

    def rig_metrics(self):
        distances = {}
        for name in LINKS:
            prefix = f"{name}_cylinder"
            base = position(self.scene.objects[f"{prefix}_base_pin"])
            tip = position(self.scene.objects[f"{prefix}_rod_pin"])
            base_mesh = self.scene.objects[f"{prefix}_barrel"]
            rod_mesh = self.scene.objects[f"{prefix}_rod"]
            barrel_base, _ = ends(base_mesh)
            rod_start, rod_end = ends(rod_mesh)
            _, gland_end = ends(self.scene.objects[f"{prefix}_gland"])
            axis = (tip - base) / np.linalg.norm(tip - base)
            distances[name] = {
                "span_mm": round(float(np.linalg.norm(tip - base)) * 1000, 2),
                "base_pin_gap_mm": round(float(np.linalg.norm(barrel_base - base)) * 1000, 4),
                "rod_pin_gap_mm": round(float(np.linalg.norm(rod_end - tip)) * 1000, 4),
                "shaft_insertion_mm": round(float(np.dot(gland_end - rod_start, axis)) * 1000, 2),
                "exposed_shaft_mm": round(float(np.dot(tip - gland_end, axis)) * 1000, 2),
            }
        return distances

    def collision(self):
        objects = self.scene.objects
        names = {name: [objects[obj] for obj in group] for name, group in GROUPS.items()}
        broad = (
            ("base","upper"), ("base","boom"), ("base","arm"), ("base","bucket"),
            ("upper","boom"), ("upper","arm"), ("upper","bucket"),
            ("boom","arm"), ("boom","bucket"), ("arm","bucket"),
        )
        joints = {("upper","boom"): ("boom", 0.52), ("boom","arm"): ("arm", 0.48),
                  ("arm","bucket"): ("bucket", 0.46)}
        world = {o.name: vertices(o) for rows in names.values() for o in rows}
        limits = {name:(part.min(axis=0), part.max(axis=0)) for name,part in world.items()}
        geometry = {}

        def tree(obj):
            if obj.name not in geometry:
                faces = [tuple(face.vertices) for face in obj.data.polygons]
                pts = world[obj.name]
                geometry[obj.name] = (BVHTree.FromPolygons(pts, faces), faces, pts)
            return geometry[obj.name]

        collisions = []
        for a,b in broad:
            exempt = joints.get((a,b))
            for obj in names[a]:
                for other in names[b]:
                    low,high = limits[obj.name]
                    low2,high2 = limits[other.name]
                    if np.any(high < low2) or np.any(high2 < low):
                        continue
                    first, faces, pts = tree(obj)
                    second, other_faces, other_pts = tree(other)
                    for i,j in first.overlap(second):
                        if exempt:
                            origin = position(objects[exempt[0]])
                            if min(np.linalg.norm(pts[list(faces[i])] - origin, axis=1).min(),
                                   np.linalg.norm(other_pts[list(other_faces[j])] - origin, axis=1).min()) < exempt[1]:
                                continue
                        # The overlapping own-design fixed deck and chassis
                        # at the slew bearing are an intentional assembly fit.
                        collisions.append(f"{obj.name}/{other.name}")
                        break
        return collisions


def open_project():
    assert bpy.app.background and not bpy.data.filepath
    assert bpy.ops.wm.open_mainfile(filepath=str(PROJECT), load_ui=False, use_scripts=False) == {"FINISHED"}
    bpy.context.view_layer.update()
    return bpy.context.scene


KEYS = {
    "folded": (0, 0, 0, 0), "lowered_fold": (0, -7, 0, 0),
    "lift_clear": (0, 28, 0, 0), "half_open": (0, 28, 60, 0),
    "open_clear": (0, 30, 103, 0), "low_reach": (0, 10, 125, 25),
    "raised": (0, 55, 110, 0), "high": (0, 65, 110, 0),
    "bucket_neutral": (0, 45, 105, 0), "bucket_curl": (0, 45, 105, 105),
    "bucket_release": (0, 45, 105, -8),
}
PATHS = {
    "open_for_reach": ["lowered_fold", "folded", "lift_clear", "half_open", "open_clear", "low_reach"],
    "raise_from_reach": ["low_reach", "open_clear", "raised", "high"],
    "bucket_demo": ["raised", "bucket_neutral", "bucket_release", "bucket_neutral", "bucket_curl"],
}


def moving_ground():
    return min((float(vertices(obj)[:, 2].min()), obj.name)
               for obj in bpy.context.scene.objects["upper"].children_recursive if obj.type == "MESH")


def widen_arm_shaft(scene):
    rod = scene.objects["arm_cylinder_rod"]
    high = max(v.co.z for v in rod.data.vertices)
    length = math.dist(*ends(rod))
    tip = Vector((0, 0, high))
    rod.matrix_basis = (rod.matrix_basis @ Matrix.Translation(tip)
                        @ Matrix.Diagonal((1, 1, 1.320 / length, 1))
                        @ Matrix.Translation(-tip))
    bpy.context.view_layer.update()
    assert abs(math.dist(*ends(rod)) - 1.320) < 0.00001
    return length


def to_gltf(angles):
    return {name: angle if name == "upper" else -angle for name, angle in zip(JOINTS, angles)}


def between(left, right):
    count = max(1, math.ceil(max(abs(b - a) for a, b in zip(left, right)) / 3))
    for index in range(count + 1):
        yield tuple(round(a + (b - a) * index / count, 5) for a, b in zip(left, right))


def evaluate(survey, old_length, started):
    observations = {}

    def inspect(angles):
        if angles not in observations:
            survey.apply(angles)
            ground, lowest = moving_ground()
            collisions = survey.collision()
            cylinders = survey.rig_metrics()
            row = {"ground_clearance_mm": round(ground * 1000, 2), "lowest_moving_part": lowest,
                   "major_surface_contacts": collisions, "cylinders": cylinders}
            if ground < 0.025 or collisions or any(
                entry["shaft_insertion_mm"] < INSERTION_MIN * 1000 or
                entry["exposed_shaft_mm"] < EXPOSED_MIN * 1000 or
                max(entry["base_pin_gap_mm"], entry["rod_pin_gap_mm"]) > 0.1
                for entry in cylinders.values()
            ):
                raise ValueError((angles, row))
            observations[angles] = row
        return observations[angles]

    key_poses = {name: {"offsets_deg": to_gltf(angles), **inspect(angles)} for name, angles in KEYS.items()}
    tested_paths = {}
    for name, sequence in PATHS.items():
        samples = list(dict.fromkeys(pose for first, last in zip(sequence, sequence[1:])
                                     for pose in between(KEYS[first], KEYS[last])))
        rows = [inspect(pose) for pose in samples]
        tested_paths[name] = {"keys": sequence, "samples": len(samples),
                              "minimum_ground_mm": min(row["ground_clearance_mm"] for row in rows)}
    slew = {}
    for name in ("folded", "low_reach", "high"):
        rows = [inspect((angle, *KEYS[name][1:])) for angle in range(0, 361, 10)]
        slew[name] = {"range_deg": [0, 360], "step_deg": 10, "samples": len(rows),
                      "minimum_ground_mm": min(row["ground_clearance_mm"] for row in rows)}

    actuator_data = {}
    for name, entry in survey.actuators.items():
        prefix = f"{name}_cylinder"
        tested = [row["cylinders"][name] for row in observations.values()]
        actuator_data[name] = {
            "base_pin": f"{prefix}_base_pin", "rod_pin": f"{prefix}_rod_pin",
            "barrel_frame": f"{prefix}_barrel_frame", "rod_frame": f"{prefix}_rod_frame",
            "frame_shaft_axis_gltf": [0, 1, 0],
            "gland_from_base_mm": round(entry["gland"] * 1000, 2),
            "rod_length_mm": round(entry["rod_length"] * 1000, 2),
            "rest_pin_span_mm": round(entry["rest"] * 1000, 2),
            "observed_pin_span_mm": [min(row["span_mm"] for row in tested), max(row["span_mm"] for row in tested)],
            "model_usable_pin_span_mm": [round((entry["gland"] + EXPOSED_MIN) * 1000, 2),
                                        round((entry["gland"] + entry["rod_length"] - INSERTION_MIN) * 1000, 2)],
            "minimum_observed_overlap_mm": min(row["shaft_insertion_mm"] for row in tested),
        }
    return {
        "schema_version": 1,
        "study": "Model-derived teaching demonstration. No OEM joint or hydraulic limits.",
        "time_aest": {"started": started, "checks_finished": now()},
        "file": MOTION_GLB.name,
        "basis": "glTF Y-up metres, folded rest pose, joint-local additive degrees",
        "axes": {"upper": [0, 1, 0], "boom": [0, 0, 1], "arm": [0, 0, 1], "bucket": [0, 0, 1]},
        "model_sampled_offsets_deg": {
            name: [min(to_gltf(pose)[name] for pose in observations), max(to_gltf(pose)[name] for pose in observations)]
            for name in JOINTS
        },
        "offset_envelope_is_not_independent": True,
        "key_poses": key_poses, "interpolation_paths": tested_paths, "full_slew_checks": slew,
        "distinct_tested_poses": len(observations), "actuators": actuator_data,
        "original_arm_rod_mm": round(old_length * 1000, 2),
        "maximum_pin_gap_mm": max(max(c["base_pin_gap_mm"], c["rod_pin_gap_mm"])
                                  for row in observations.values() for c in row["cylinders"].values()),
        "minimum_ground_mm": min(row["ground_clearance_mm"] for row in observations.values()),
    }


def probe(survey):
    for name,a in survey.actuators.items():
        print("CYLINDER",name,{key:value for key,value in a.items() if key not in ("base","tip")})
        for angle in range(-160,161,10):
            offsets=[0]*4
            offsets[JOINTS.index(name)]=angle
            length=survey.spans(offsets)[name]
            if a["gland"]+EXPOSED_MIN <= length <= a["gland"]+a["rod_length"]-INSERTION_MIN:
                print("SPAN",name,angle,round(length,3))
    for angles in ((0,0,0,0),(0,20,60,-35),(0,35,100,-35),(0,45,125,-45),
                   (0,55,145,-55),(0,35,60,0),(0,20,25,35),(0,55,25,0)):
        survey.apply(angles)
        print("PROBE",angles,survey.metrics(angles),survey.collision())


def candidates(survey):
    rows = [
        (0, 10, 25, 0), (0, 15, 45, 0), (0, 25, 60, 0), (0, 25, 75, 0),
        (0, 23, 90, 0), (0, 18, 100, 0), (0, 17, 110, 0), (0, 20, 125, 0),
        (0, 10, 110, 25), (0, 10, 125, 25), (0, 44, 115, -55), (0, 48, 120, -55),
        (0, 50, 110, 20), (0, 55, 115, 0), (0, 55, 90, 0), (0, 65, 100, 0),
        (0, 70, 90, 0), (0, 35, 75, 55), (0, 35, 75, 75), (0, 35, 75, 95),
        (0, 45, 105, -45), (0, 45, 105, -50), (0, 45, 105, -65),
        (0, 45, 105, 15), (0, 45, 105, 90), (0, 45, 105, 105),
        (0, 10, 0, 0), (0, -3, 0, 0), (0, -8, 0, 0), (0, 0, -10, 10),
    ]
    for angles in rows:
        survey.apply(angles)
        span, floor = survey.metrics(angles)
        bucket = position(survey.scene.objects["bucket"])
        print("CANDIDATE", angles, "floor", round(min(floor.values()),3),
              "tip", [round(float(value),2) for value in bucket],
              "collisions", survey.collision(), flush=True)


def export_models(scene):
    bpy.context.preferences.filepaths.save_version = 0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(MOTION_BLEND), compress=True) == {"FINISHED"}
    asset = bpy.data.collections["KX080-4 study"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in asset.all_objects:
        obj.hide_set(False)
        obj.select_set(True)
    assert bpy.ops.export_scene.gltf(filepath=str(MOTION_GLB), export_format="GLB",
                                     use_selection=True, export_animations=False) == {"FINISHED"}
    raw = MOTION_GLB.read_bytes()
    assert raw[:4] == b"glTF" and int.from_bytes(raw[8:12], "little") == len(raw)
    length = int.from_bytes(raw[12:16], "little")
    doc = json.loads(raw[20:20 + length])
    assert not doc.get("extensionsRequired") and not doc.get("cameras")
    assert all("uri" not in item for item in doc["buffers"])
    nodes = {node["name"]: node for node in doc["nodes"]}
    names = [node["name"] for node in doc["nodes"]]
    parents = {names[index]: node["name"] for node in doc["nodes"] for index in node.get("children", [])}
    for name, parent in zip(JOINTS, (None, *JOINTS[:-1])):
        assert parents.get(name) == parent
        assert nodes[name].get("rotation", [0, 0, 0, 1]) == [0, 0, 0, 1]
    for name, parent in zip(LINKS, PARENTS):
        for tail in ("base_pin", "rod_pin", "barrel_frame", "rod_frame", "gland", "barrel", "rod", "clevis"):
            assert f"{name}_cylinder_{tail}" in nodes
        for tail in ("barrel_frame", "rod_frame"):
            assert parents[f"{name}_cylinder_{tail}"] == parent
    return len(nodes)


def check_export(node_count):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assert bpy.ops.import_scene.gltf(filepath=str(MOTION_GLB)) == {"FINISHED"}
    objects = scene.objects
    assert len(objects) == node_count
    assert abs(np.linalg.norm(position(objects["bucket"]) - position(objects["arm"])) - 2.1) < 0.00001
    for name in LINKS:
        stem = f"{name}_cylinder"
        barrel = ends(objects[f"{stem}_barrel"])[0]
        rod = ends(objects[f"{stem}_rod"])[1]
        for endpoint, suffix in ((barrel, "base"), (rod, "rod")):
            assert np.linalg.norm(endpoint - position(objects[f"{stem}_{suffix}_pin"])) < 0.0001
    assert abs(math.dist(*ends(objects["arm_cylinder_rod"])) - 1.320) < 0.00001


def run(survey, started):
    original = model_hashes()
    scene = survey.scene
    old_length = widen_arm_shaft(scene)
    survey = Survey(scene)
    data = evaluate(survey, old_length, started)
    survey.apply(KEYS["folded"])
    scene["motion_scope"] = "Model-derived motion study. See motion/notes.md and motion.json."
    node_count = export_models(scene)
    check_export(node_count)
    assert model_hashes() == original
    data["glb_nodes"] = node_count
    data["time_aest"]["export_verified"] = now()
    data["files"] = {p.name: p.stat().st_size for p in (MOTION_BLEND, MOTION_GLB)}
    (HERE / "motion.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("MOTION_RESULT", json.dumps({key: data[key] for key in (
        "time_aest", "model_sampled_offsets_deg", "interpolation_paths", "full_slew_checks",
        "distinct_tested_poses", "actuators", "maximum_pin_gap_mm", "minimum_ground_mm", "files",
    )}), flush=True)


if __name__ == "__main__":
    started=now()
    timer=perf_counter()
    survey=Survey(open_project())
    mode, = sys.argv[sys.argv.index("--")+1:]
    if mode == "probe":
        probe(survey)
    elif mode == "candidates":
        candidates(survey)
    elif mode == "run":
        run(survey, started)
    else:
        raise ValueError(mode)
    print("MOTION_FINISHED",started,now(),round(perf_counter()-timer,3),flush=True)
