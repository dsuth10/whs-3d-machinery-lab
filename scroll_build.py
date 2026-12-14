"""Build the local scroll presentation after reviewing the production entries."""
from pathlib import Path
import base64, json, os, shutil, subprocess, tempfile, sys
import trimesh

root=Path(__file__).resolve().parent
src=root/'tests/scroll-film'
corrected=root/'tests/kubota/corrected'
out=root/('output/scroll-kubota' if '--stage' in sys.argv else 'Scroll-preview')
site=root.parents[1]/'Code Projects/douglassutherland.com/site/whs'
exe=Path(tempfile.gettempdir())/'whs-viewer-deps/node_modules/@esbuild/win32-x64/esbuild.exe'
command=os.environ.get('ESBUILD',str(exe))
if '--log' not in sys.argv:
    subprocess.run([command,'--bundle','--minify','--format=iife','--outfile='+str(out/'models.js')],
        cwd=site,input=(root/'scroll_models.js').read_bytes(),check=True)
    shutil.copy(site/'three-LICENSE.txt',out)
    # Embed the corrected GLB in a local lesson without overwriting the published study.
    import offline_lesson
    html=(root/'digger-template.html').read_text(encoding='utf-8-sig')
    html=offline_lesson.replace(html,'href="./#kubota"','href="index.html#kubota"')
    html=offline_lesson.replace(html,'href="excavator.html"','href="index.html#breakdown"').replace('Compare models','View movement stills')
    data={'geometry':base64.b64encode((corrected/'excavator.glb').read_bytes()).decode()}
    offline_lesson.bundle(html,data,'digger.js',out/'digger.html')
if '--lesson-only' in sys.argv: sys.exit(0)
proofs=['side-curl-start.jpg','side-curled.jpg']
for proof in proofs:
    shutil.copy(corrected/proof,out)
assets=[]
for stem,name in [('cone','Traffic cone'),('bollard','Protective bollard'),('rail','Barrier rail')]:
    file=src/(stem+'.glb')
    mesh=trimesh.load_scene(file).to_geometry()
    assert len(mesh.faces)>0
    print(name,mesh.extents,len(mesh.faces))
    shutil.copy(file,out)
    assets.append(dict(event=str(63+len(assets))+"-"+stem,name=name,file=file.name,height=round(float(mesh.extents[1])*1000),
        triangles=len(mesh.faces),bytes=file.stat().st_size,data=base64.b64encode(file.read_bytes()).decode()))
shots=[]
inputs=[]
scenes=[
    ('frames',84,42,'67-hero','Toyota 8FG25','The camera moves from a low view of the forklift towards the overhead guard. The forklift is the same model used in the interactive lesson.'),
    ('detail',64,64,'68-detail','Cones, bollard and rail','The second camera follows the line of cones. Watch how the light picks out the bands on the bollard and the edges of the rail.'),
    ('kubota',144,80,'74-bucket','Kubota KX080-4','Look for the pin at the top of the bucket. Follow the teeth as the bucket curls towards the cab. These poses illustrate the rig and do not establish operating limits.'),
]
for directory,count,cover,event,label,description in scenes:
    folder=(corrected if directory=='kubota' else src)/directory
    files=sorted(folder.glob('frame_*.jpg'))
    assert [f.name for f in files]==[f'frame_{i:04d}.jpg' for i in range(1,count+1)],directory
    inputs.extend(['-framerate','24','-start_number','1','-i',str(folder/'frame_%04d.jpg')])
    image=directory+'.jpg'
    shutil.copy(files[cover-1],out/image)
    if not shots:shutil.copy(files[0],out/'poster.jpg')
    shots.append(dict(event=event,label=label,description=description,frames=count,image=image))
movements=[]
for frame,name in [(20,'Upper rotation'),(43,'Boom lift'),(78,'Arm extension'),(135,'Bucket curl')]:
    image=f'joint-{frame}.jpg'
    shutil.copy(corrected/'kubota'/f'frame_{frame:04d}.jpg',out/image)
    movements.append(dict(frame=frame,name=name,image=image))
shots[-1]['movements']=movements
if '--log' not in sys.argv:
    concat=''.join(f'[{i}:v]' for i in range(len(shots)))+f'concat=n={len(shots)}:v=1:a=0,format=yuv420p'
    subprocess.run(['ffmpeg','-loglevel','error','-y',*inputs,'-filter_complex',concat,
        '-c:v','libx264','-crf','16','-g','4','-bf','0','-movflags','+faststart',str(out/'workplace.mp4')],check=True)
events=[json.loads(f.read_text(encoding='utf-8-sig')) for f in (root/'production-events').glob('*.json')]
events.sort(key=lambda e:int(e['id'].split('-')[0]), reverse=True)
data=dict(shots=shots,assets=assets,events=events)
(out/'data.js').write_text('window.production='+json.dumps(data)+';\n',encoding='utf8')
print(len(events),'entries',sum(s['frames'] for s in shots),'frames')


from zipfile import ZipFile, ZIP_DEFLATED
files=['index.html','digger.html',*proofs,'film.css','film.js','data.js','models.js','three-LICENSE.txt',
       'cone.glb','rail.glb','bollard.glb','poster.jpg','workplace.mp4',*[s['image'] for s in shots+movements]]
archive=out.parent/'Scroll-preview.zip'
with ZipFile(archive,'w',compression=ZIP_DEFLATED) as z:
    for name in files:
        z.write(out/name,'Scroll-preview/'+name)
with ZipFile(archive) as z:
    assert all(z.read('Scroll-preview/'+name)==(out/name).read_bytes() for name in files)
print(len(files),'archive files verified')

