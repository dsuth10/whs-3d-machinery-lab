"""Check the actual GLB attachment geometry with the slew and camera removed."""
from pathlib import Path
import numpy as np
import trimesh
import argparse, base64, json, re

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--original',action='store_true')
parser.add_argument('--stage',action='store_true')
parser.add_argument('--start',type=float,default=0)
parser.add_argument('--end',type=float)
parser.add_argument('--boom',type=float,default=-45)
parser.add_argument('--arm',type=float,default=105)
args=parser.parse_args()
folder=root/('output/scroll-kubota' if args.stage else 'Scroll-preview')
source=root/'tests/kubota'/('motion/excavator-motion.glb' if args.original else 'corrected/excavator.glb')
if not args.original:
    poses=json.loads((source.parent/'checks.json').read_text())['interactive_gltf_degrees']
    args.boom=poses['curl_start']['boom']
    args.arm=-poses['curl_start']['arm']
    args.start=poses['curl_start']['bucket']
    args.end=poses['curl_end']['bucket']
else:
    args.end=-105
model=trimesh.load_scene(source)
pivot=model.graph['bucket'][0][:3,3]
def local(name):
    matrix,mesh=model.graph[name]
    return (trimesh.transform_points(model.geometry[mesh].vertices,matrix)-pivot)[:,:2]
def rotation(angle):
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    return np.array([[c,-s],[s,c]])

# In the machine side plane +X is cabwards, +Y is up. The front projects along -X.
edge=local('bucket_cutting_edge').mean(axis=0)
assert len(local('bucket_curved_shell'))
tips=[]
for i in range(1,6):
    tooth=local('bucket_tooth_'+str(i))
    tips.append(tooth[np.argmax(np.linalg.norm(tooth-edge,axis=1))])
    if not args.original:
        # Identify the long cutting flank in the exported mesh at Reach.
        matrix,mesh=model.graph['bucket_tooth_'+str(i)]
        solid=model.geometry[mesh].copy()
        solid.merge_vertices(merge_norm=True)
        # Ignore coplanar triangle diagonals introduced by GLB export.
        edges=solid.face_adjacency_edges[solid.face_adjacency_angles>.05]
        pts=trimesh.transform_points(solid.vertices,matrix)
        diff=pts[edges[:,1]]-pts[edges[:,0]]
        lines=diff[np.abs(diff[:,2])<.0001,:2]@rotation(-133).T
        lines*=np.sign(lines[:,0:1])
        candidates=lines[(lines[:,0]>.12)&(lines[:,1]<-.03)]
        flank=candidates[np.argmax(np.linalg.norm(candidates,axis=1))]
        opened=rotation(-69)@flank
        assert opened[1]<-.18 and abs(opened[0])<.001,opened
angles=args.boom-args.arm+np.linspace(args.start,args.end,35)
path=np.array([tips@rotation(a).T for a in angles])
print('Cabward travel of each tooth (mm)',np.round(1000*(path[-1,:,0]-path[0,:,0]),1))
print('Tip relative to hinge, start and end (mm)',np.round(path[[0,-1],2,:]*1000,1))
print('Lip to tip, start (mm)',np.round((path[0,2]-rotation(angles[0])@edge)*1000,1))
assert np.all(path[-1,:,0]>path[0,:,0]), 'Teeth moved away from the cab'
assert np.all(path[0,:,1]<0), 'Teeth must be below the pivot at the start of the curl'
assert np.all(path[0,:,0]>(rotation(angles[0])@edge)[0]), 'Teeth must point cabwards in the digging pose'
assert np.all(np.diff(path[:,:,0],axis=0)>=-1e-5), 'Tooth path reversed'
if not args.original:
    html=(folder/'digger.html').read_text(encoding='utf8')
    data=json.loads(re.search(r'id="machines">(.*?)</script>',html)[1])
    assert base64.b64decode(data['geometry'])==source.read_bytes()
    print('Embedded lesson matches the corrected GLB')
