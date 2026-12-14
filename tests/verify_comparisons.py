"""Check the source and served GLB assets, then reproduce the published width comparison."""
import hashlib
import json
import struct
from pathlib import Path
import numpy as np

tests = Path(__file__).resolve().parent
site = tests.parents[2] / "Code Projects/douglassutherland.com/site/whs"
models = {
    "reference": "input/forklift.glb",
    "hybrid": "hybrid/hybrid.glb",
    "toyota": "toyota/model/toyota.glb",
    "reconstruction": "toyota/trellis/generated.glb",
    "kubota": "kubota/trial/03-trellis-textured/kubota-kx080-4.glb",
}
if (site / 'excavator.glb').exists():
    models['excavator'] = 'kubota/corrected/excavator.glb'


def load(name):
    raw = (tests / models[name]).read_bytes()
    assert raw == (site / (name + '.glb')).read_bytes(), name
    magic, version, size, length, kind = struct.unpack_from('<4sIII4s', raw)
    assert (magic,version,size,kind) == (b'glTF',2,len(raw),b'JSON')
    doc = json.loads(raw[20:20+length])
    assert all('uri' not in item for key in ['buffers','images'] for item in doc.get(key,[]))
    print(name, len(raw), hashlib.sha256(raw).hexdigest()[:12])
    return doc,raw[28+length:]


docs = {name:load(name) for name in models}
doc,raw = docs['reconstruction']
assert len(doc['nodes'])==1 and set(doc['nodes'][0]).isdisjoint({'translation','scale','matrix','rotation'})
prim=doc['meshes'][0]['primitives']
assert len(prim)==1
a=doc['accessors'][prim[0]['attributes']['POSITION']]
view=doc['bufferViews'][a['bufferView']]
assert a['type']=='VEC3' and a['componentType']==5126
points=np.ndarray((a['count'],3),dtype='<f4',buffer=raw,
                  offset=view.get('byteOffset',0)+a.get('byteOffset',0),
                  strides=(view.get('byteStride',12),4))
assert np.isfinite(points).all()
extent=np.ptp(points.astype(float),axis=0)
assert extent.argmax()==2
aligned=extent*3690/extent[2]
print('Width, height, length (mm)',aligned.round(2))
print('Width difference (mm)', round(aligned[0]-1150,2))
assert tuple(aligned.round())==(1370,2292,3690)
for name in ['toyota','kubota','reconstruction']:
    evidence=tests/models[name]
    if name=='toyota':
        evidence=tests/'toyota/trellis/run.json'
        digest=hashlib.sha256((site/'production/toyota.png').read_bytes()).hexdigest()
        assert digest==json.loads(evidence.read_text(encoding='utf-8-sig'))['registered_sha256']
    else:
        digest=hashlib.sha256(evidence.read_bytes()).hexdigest()
        assert digest==json.loads(evidence.with_name('glb-validation.json').read_text(encoding='utf-8-sig'))['sha256']
