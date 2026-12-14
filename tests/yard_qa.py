"""Static QA for the staged construction-yard extension."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
stage = ROOT / "yard-stage"
html = (stage / "digger-template.html").read_text(encoding="utf-8-sig")
digger = (stage / "digger.js").read_text(encoding="utf-8-sig")
yard = (stage / "yard.js").read_text(encoding="utf-8-sig")

assert len(re.findall(r"^  \['(?:Tracks|Blade|Cab|Counterweight|Boom|Arm|Bucket)'", digger, re.M)) == 7
assert "const questions = [" in digger and "slider endpoints" in digger and "real machine" in digger
assert "import {attachYard} from './yard.js';" in digger
assert "attachYard(T,{scene,model,camera,controls,draw});" in digger
for element_id in ("yard-toggle", "sweep-toggle", "cab-view", "overhead-view", "yard-quiz", "yard-task", "yard-answers", "yard-feedback"):
    assert f'id="{element_id}"' in html, element_id
for geometry in ("BoxGeometry", "CylinderGeometry", "SphereGeometry", "RingGeometry"):
    assert f"T.{geometry}" in yard, geometry
for unsupported in ("CapsuleGeometry", "ShapeGeometry", "PlaneGeometry", "BufferGeometry", "new T.Line("):
    assert unsupported not in yard, unsupported
assert "Moving upper structure trace" in yard
assert "cannot establish" in html
assert "cannot" in html and "operating limits" in html
assert "The blade" in digger and "The counterweight" in digger and "The tracks" in digger

node = subprocess.run(["node", "--check", str(stage / "yard.js")], capture_output=True, text=True)
if node.returncode:
    print(node.stderr, file=sys.stderr)
    raise SystemExit(node.returncode)
print("yard staging static checks passed; JavaScript syntax passed")
