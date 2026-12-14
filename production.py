"""Record individual work events and export a reviewed dashboard snapshot."""
import argparse
import base64
import hashlib
import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVENTS = ROOT / "production-events"
ZONE = timezone(timedelta(hours=10))
STAGES = ("Research", "Design", "Modelling", "Refinement", "Content", "Verification", "Deployment")
CLASSES = ("System", "Machine")
STATES = ("Recorded", "Passed", "Failed", "Started", "Blocked", "Reconstructed")


def number(value):
    result = float(value)
    if result < 0 or not math.isfinite(result):
        raise ValueError("Expected a non-negative measurement")
    return result


def local_time(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=ZONE)
    return stamp.astimezone(ZONE)


def record(args):
    event = vars(args).copy()
    event.pop("action")
    if not args.id.replace("-", "").isalnum():
        raise ValueError("Use letters, numbers and hyphens for the event ID")
    if args.end and (not args.start or args.end < args.start):
        raise ValueError("A finish requires a matching earlier start")
    if args.end:
        event["elapsed"] = (args.end - args.start).total_seconds()
    event["logged"] = datetime.now(ZONE).isoformat(timespec="seconds")
    EVENTS.mkdir(exist_ok=True)
    with (EVENTS / (args.id + ".json")).open("x", encoding="utf8") as target:
        json.dump(event, target, indent=2, default=lambda t: t.isoformat(), ensure_ascii=False)


def trials():
    """Only include validated results. Keep local identifiers out of the public report."""
    runs = []
    studies = {
        ROOT / "tests/kubota/trial/03-trellis-textured/glb-validation.json": "Kubota photograph",
        ROOT / "tests/toyota/trellis/glb-validation.json": "8FG25 render",
    }
    for path in [*sorted((ROOT / "tests/trellis").glob("*/glb-validation.json")), *studies]:
        check = json.loads(path.read_text(encoding="utf-8-sig"))
        run = json.loads(path.with_name("run.json").read_text(encoding="utf-8-sig"))
        if check["status"] != "passed" or run["status"] != "success":
            continue
        asset = path.with_name(check["file"])
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()
        expected = run["outputs"][asset.name]["sha256"] if path in studies else run["glb_sha256"]
        if digest != expected or digest != check["sha256"] or asset.stat().st_size != check["bytes"]:
            raise ValueError(f"Recheck changed model {asset.name}")
        runs.append(dict(stage=studies.get(path) or run["stage"], seconds=run["execution_ms"] / 1000,
                         peak=run["sampled_peak_gpu_mib"], triangles=check["triangles"],
                         size=check["bytes"], images=len(check["embedded_pngs"])))
    return runs


def offline_copy(folder, snapshot):
    html = (folder / "index.html").read_text(encoding="utf8")
    html = html.replace('href="../" id="project-link"', 'href="https://douglassutherland.com/whs/" id="project-link"')
    style = (folder / "style.css").read_text(encoding="utf8")
    script = (folder / "dashboard.js").read_text(encoding="utf8")
    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>{style}</style>")
    html = html.replace('<script defer src="dashboard.js"></script>', '')
    for image in folder.glob("*.png"):
        encoded = base64.b64encode(image.read_bytes()).decode()
        html = html.replace(f'src="{image.name}"', f'src="data:image/png;base64,{encoded}"')
    data = json.dumps(snapshot).replace("<", "\\u003c")
    html = html.replace("</body>", f"<script>window.snapshot={data};\n{script}</script></body>")
    (ROOT / "production-dashboard.html").write_text(html, encoding="utf8")


def export(folder):
    events = [json.loads(p.read_text(encoding="utf8")) for p in sorted(EVENTS.glob("*.json"))]
    events.sort(key=lambda e: (e["start"] or e["date"], e["logged"], e["id"]))
    snapshot = dict(updated=datetime.now(ZONE).isoformat(timespec="seconds"), trials=trials(),
                    decisions=json.loads((ROOT / "decisions.json").read_text(encoding="utf-8-sig")),
                    stages=STAGES, events=events)
    folder.mkdir(exist_ok=True, parents=True)
    output = folder / "record.json"
    temp = output.with_suffix(".tmp")
    temp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf8")
    temp.replace(output)
    offline_copy(folder, snapshot)
    print(f"{len(events)} events, {len(snapshot['decisions'])} decisions")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    add = actions.add_parser("add")
    for key in ("id", "worker", "title", "evidence"):
        add.add_argument(key)
    add.add_argument("--stage", required=True, choices=STAGES)
    add.add_argument("--scope", required=True, choices=CLASSES)
    add.add_argument("--status", required=True, choices=STATES)
    add.add_argument("--date", default=datetime.now(ZONE).date().isoformat())
    for key in ("start", "end"):
        add.add_argument("--" + key, type=local_time)
    for key in ("compute", "labour", "aud", "usd", "triangles", "bytes"):
        add.add_argument("--" + key, type=number)
    actions.add_parser("export").add_argument("folder", type=Path)
    options = cli.parse_args()
    if options.action == "add":
        record(options)
    else:
        export(options.folder)
