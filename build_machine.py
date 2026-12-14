"""Build an offline lesson from a trusted named forklift GLB and edited JSON."""
import argparse,base64,hashlib,json,math,re,struct
from pathlib import Path
from offline_lesson import ROOT,HUB,read,bundle,replace
from package_forklift import validate

def build(path,mesh,out):
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if not __debug__:raise RuntimeError('Use normal Python so validation assertions run')
    validate(data,mesh)
    raw=mesh.read_bytes()
    graph=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    if any('uri' in item for k in ['buffers','images'] for item in graph.get(k,[])):
        raise ValueError('Use embedded GLB resources')
    assert len(data['parts'])==8 and len({p['node'] for p in data['parts']})==8
    for v in [data[k] for k in ['eye','tyreMark','heelMark']]+[p[k] for p in data['parts'] for k in ['anchor','view']]:
        assert len(v)==3 and all(math.isfinite(n) and abs(n)<10 for n in v)
    assert len(data['scenarios'])==3
    for case in data['scenarios']:
        assert len(case['options'])==3 and case['effect'] in ['fork','tyre','person']
    data['model']=mesh.name
    data['geometry']=base64.b64encode(raw).decode('ascii')
    html=(ROOT/'lesson-template.html').read_text(encoding='utf-8-sig')
    html=re.sub('<header>.*?</header>','',html,flags=re.S)
    html=replace(html,'<html lang=','<html data-portable="true" lang=')
    html=replace(html,'<link rel="stylesheet" href="lesson.css">','<style>'+read('lesson.css')+'</style>')
    html=replace(html,'<script type="module" src="lesson.js"></script>','')
    out.mkdir(parents=True,exist_ok=True)
    target=out/'index.html'
    if target.exists():raise FileExistsError('Choose a fresh output directory')
    bundle(html,{'forklift':data},'lesson.js',target)
    receipt={k:hashlib.sha256(f.read_bytes()).hexdigest() for k,f in [('package',path),('mesh',mesh),('lesson',target)]}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['package','mesh','out']:parser.add_argument(name,type=Path)
    args=parser.parse_args()
    build(args.package,args.mesh,args.out)
