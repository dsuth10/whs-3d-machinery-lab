"""Sweep the corrected bucket at the actual interactive lesson presets."""

import hashlib
import json
from pathlib import Path
import runpy
from time import perf_counter

import bpy


HERE = Path(__file__).resolve().parent
BASE = runpy.run_path(str(HERE / "check_opening.py"))
PRESETS = {
    "reach": {"upper": 0, "boom": -30, "arm": -103},
    "curl_start": {"upper": 0, "boom": -45, "arm": -105},
    "raised": {"upper": 0, "boom": -65, "arm": -110},
    "turned": {"upper": 28, "boom": -30, "arm": -103},
}
PRESERVED = tuple(HERE / name for name in ("check_opening.py", "opening-results.json", "notes.md"))


def original_hashes():
    return {
        **BASE["hashes"](),
        **{path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in PRESERVED},
    }


def sample(scene, survey, motion, corrected, edge, pose, angle):
    survey.apply((pose["upper"], -pose["boom"], -pose["arm"], -angle))
    floor, lowest = motion["moving_ground"]()
    contacts = survey.collision()
    stick = corrected["bucket_stick_contact"](scene)
    cylinders = survey.rig_metrics()
    stick_gap = corrected["pin_checks"](scene)
    cylinder_gap = max(max(row["base_pin_gap_mm"], row["rod_pin_gap_mm"]) for row in cylinders.values())
    overlap = min(row["shaft_insertion_mm"] for row in cylinders.values())
    exposed = min(row["exposed_shaft_mm"] for row in cylinders.values())
    failures = []
    if floor * 1000 < BASE["MIN_CLEARANCE_MM"]:
        failures.append("ground_margin" if floor >= 0 else "ground_penetration")
    if contacts:
        failures.append("major_mesh_contact")
    if stick:
        failures.append("bucket_stick_contact")
    if (overlap < BASE["MIN_INSERTION_MM"] or exposed < BASE["MIN_EXPOSED_MM"]
            or cylinder_gap >= BASE["MAX_PIN_GAP_MM"]):
        failures.append("cylinder_limit")
    return {
        "bucket_gltf_deg": angle, "passes": not failures, "fails": failures,
        "ground_mm": round(floor * 1000, 3), "lowest_moving_part": lowest,
        "major_mesh_contacts": contacts, "bucket_stick_contacts": stick,
        "max_cylinder_pin_gap_mm": cylinder_gap, "stick_pin_radial_gap_mm": round(stick_gap, 6),
        "minimum_shaft_overlap_mm": overlap, "minimum_exposed_shaft_mm": exposed,
        "bucket_cylinder_span_mm": cylinders["bucket"]["span_mm"],
        "flank": BASE["flank_measure"](scene, edge),
    }


def main():
    assert bpy.app.background and not bpy.data.filepath
    started, timer = BASE["now"](), perf_counter()
    originals = original_hashes()
    motion = runpy.run_path(str(BASE["MOTION"]))
    corrected = runpy.run_path(str(BASE["CORRECTED"]))
    assert bpy.ops.wm.open_mainfile(
        filepath=str(BASE["RIG"]), use_scripts=False, load_ui=False,
    ) == {"FINISHED"}
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    survey = motion["Survey"](scene)
    edge = BASE["tooth_edge"](scene, corrected["EXTENSION_ROTATION"])
    poses = {}
    for name, pose in PRESETS.items():
        rows = [sample(scene, survey, motion, corrected, edge, pose, angle) for angle in BASE["ANGLES"]]
        summary = BASE["summarise"](rows)
        poses[name] = {"preset_gltf_degrees": pose, "summary": summary, "samples": rows}
        print("BROWSER_OPENING", name, json.dumps(summary), flush=True)
    assert original_hashes() == originals
    output = {
        "started_aest": started, "finished_aest": BASE["now"](),
        "elapsed_s": round(perf_counter() - timer, 3),
        "sample_count": sum(len(pose["samples"]) for pose in poses.values()),
        "bucket_sweep_gltf_degrees": {"start": -69, "end": 36, "step": 1},
        "preserved_sha256": originals,
        "limits_mm": {
            "ground_clearance": BASE["MIN_CLEARANCE_MM"],
            "minimum_insertion": BASE["MIN_INSERTION_MM"],
            "minimum_exposed_shaft": BASE["MIN_EXPOSED_MM"],
            "maximum_cylinder_pin_gap": BASE["MAX_PIN_GAP_MM"],
        },
        "measured_centre_tooth_edge_vertex_ids": edge,
        "poses": poses,
    }
    (HERE / "browser-results.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print("BROWSER_DONE", output["finished_aest"], output["elapsed_s"], flush=True)


if __name__ == "__main__":
    main()
