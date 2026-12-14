"""Measure the exported mesh vertices and pivot centres in glTF axes, in mm."""
from pathlib import Path
from hashlib import sha256
import sys, json
import numpy as np
import trimesh
source=Path(sys.argv[1])
scene=trimesh.load_scene(source,process=False)
low,high=np.full(3,np.inf),np.full(3,-np.inf)
faces=0
for node in scene.graph.nodes_geometry:
    matrix,key=scene.graph[node]
    mesh=scene.geometry[key]
    points=trimesh.transform_points(mesh.vertices,matrix)*1000
    assert np.isfinite(points).all(),node
    low=np.minimum(low,points.min(axis=0))
    high=np.maximum(high,points.max(axis=0))
    faces+=len(mesh.faces)
def pivot(node):
    return scene.graph[node][0][:3,3]*1000
length,height,width=high-low
checks={
    'overall length':(length,8238),
    'overall height including beacon':(height,3736),
    'overall width including cutting edge':(width,2927),
    'lowest surface':(low[1],0),
    'wheelbase':(pivot('rear_axle_oscillation')[0]-pivot('front_axle')[0],3350),
    'rear axle to hitch':(pivot('rear_axle_oscillation')[0]-pivot('front_frame')[0],1675),
}
for axle in ('front','rear'):
    left,right=[pivot(f'wheel_{axle}_{side}') for side in ('left','right')]
    checks[axle+' track']=(abs(left[2]-right[2]),2140)
    for name,point in [('left',left),('right',right)]:
        checks[axle+' '+name+' axle height']=(point[1],734)
record=dict(file=source.name,sha256=sha256(source.read_bytes()).hexdigest(),bytes=source.stat().st_size,
            triangles=faces,instances=len(scene.graph.nodes_geometry),
            reference='AEXQ4424-00 pp. 4 and 11, Standard Lift, 3.1 m³ GP pin-on BOCE',
            dimensions_mm={k:dict(target=b,measured=round(float(a),3),delta=round(float(a-b),3)) for k,(a,b) in checks.items()})
print(json.dumps(record,ensure_ascii=False))
if '--save' in sys.argv:
    Path('Cat-950/export-check.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

