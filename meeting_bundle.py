"""Build a portable presentation from reviewed HTML, GLBs and a private speaker sheet."""
from pathlib import Path
import json
import re
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED
from offline_lesson import HUB, ROOT, read, replace, uri, build

OUT = ROOT / "Meeting-demo"
OUT.mkdir(exist_ok=True)
FILES = []
WEB = "https://douglassutherland.com/whs/"


def save(name, text):
    path = OUT / name
    path.write_text(text, encoding="utf-8")
    FILES.append(path)


def copy(path):
    dest = OUT / path.name
    copyfile(path, dest)
    FILES.append(dest)


def viewer(page, models, filename):
    html = read(page)
    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', lambda m: '<style>' + read(m[1]) + '</style>', html)
    html = re.sub(r'<img ([^>]*?)src="([^"]+)"', lambda m:'<img '+m[1]+'src="'+uri(m[2],"image/jpeg" if m[2].endswith(".jpg") else "image/png")+'"',html)
    html = replace(html, '<script type="module" src="viewer.js"></script>', '')
    html = html.replace('href="./#research"', 'href="START.html"').replace('href="./"', 'href="START.html"')
    html = html.replace('→ Film','→ Menu').replace('← Film','← Menu')
    html = html.replace('href="lesson.html?machine=toyota"','href="toyota-offline.html"').replace('href="lesson.html"','href="forklift-offline.html"')
    html = html.replace('href="production/', 'href="production-dashboard.html')
    html = html.replace('href="toyota.html"', 'href="8FG25.html"').replace('href="excavator.html"', 'href="Kubota.html"')
    for name in ['delivery','workflow','machinery','compute','manufacturers','environments']:
        html=html.replace('href="'+name+'.html"', 'href="'+WEB+name+'.html"')
    js=read("viewer.js")
    for module in ["three.module.js","joints.js"]:
        js=replace(js,'"./'+module+'"','"'+uri(module,'text/javascript')+'"')
    resources={name+'.glb':uri(name+'.glb','model/gltf-binary') for name in models}
    for name in models:
        image={'reference':'forklift','repeat':'reseed'}.get(name,name)
        resources[image+'.png']=uri('production/'+image+'.png','image/png')
    js=replace(js,'id + ".glb"','assets[id + ".glb"]')
    js=replace(js,'"production/" + image + ".png"','assets[image + ".png"]')
    js=replace(js,'download.textContent =','download.download = id + ".glb"; download.textContent =')
    script='const assets='+json.dumps(resources)+';\n'+js
    save(filename,replace(html,'</body>','<script type="module">'+script+'</script></body>'))


def loader():
    html=read('cat-950.html').replace('href="./">← Scroll presentation','href="START.html">← Menu')
    html=html.replace('href="library.html"','href="Models.html"')
    html=replace(html,'src="cat-950.jpg"','src="'+uri('cat-950.jpg','image/jpeg')+'"')
    js=replace(read('cat-950.js'),'./three.module.js',uri('three.module.js','text/javascript'))
    js=replace(js,'cat-950.glb',uri('cat-950.glb','model/gltf-binary'))
    save('cat-950.html',replace(html,'<script type="module" src="cat-950.js"></script>',
                                '<script type="module">'+js+'</script>'))


if __name__ == '__main__':
    for model in ('forklift','toyota'):
        build(model)
        copy(ROOT/(model+'-offline.html'))
    save('digger.html',read('digger.html').replace('href="./#kubota"', 'href="START.html"').replace('href="excavator.html"', 'href="Kubota.html"'))
    copy(ROOT/'production-dashboard.html')
    copy(ROOT/'bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/04-Meeting-walkthrough.pdf')
    copy(ROOT/'bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/05-Evidence-and-limits.pdf')
    copy(HUB/'three-LICENSE.txt')
    viewer('toyota.html',['toyota','reconstruction'],'8FG25.html')
    viewer('excavator.html',['kubota','excavator'],'Kubota.html')
    loader()
    save("workshop.html", read("workshop.html").replace('href="./">← Scroll presentation','href="START.html">← Menu'))
    viewer('library.html',['reference','shape','texture','repeat','hybrid'],'Models.html')
    save('START.html',"""<!doctype html><html lang="en-AU"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Machinery demonstration</title>
<style>body{background:#eef3ef;color:#183937;max-width:800px;margin:6vh auto;padding:0 5%;font:18px/1.5 system-ui}a{display:block;color:#13574e;background:white;border-radius:13px;padding:13px 18px;margin:9px 0;text-decoration:none;font-weight:650}a:hover,a:focus{outline:3px solid #d98a36}h1{line-height:1.1}small{color:#185950;letter-spacing:2px}</style>
<small>WORKPLACE LEARNING · OFFLINE</small><h1>From a photograph to a decision</h1>
<p>Use Edge or Chrome. Choose a demonstration, then use the browser’s back button to return. The activities and model comparisons work offline. External sources and QR codes need internet access.</p>
<a href="forklift-offline.html">01 &nbsp; Explore the forklift, path lab and lesson editor</a>
<a href="toyota-offline.html">02 &nbsp; Repeat the inspection on the 8FG25 study</a>
<a href="8FG25.html">03 &nbsp; Compare the measured and generated models</a>
<a href="Kubota.html">04 &nbsp; Compare the excavator models</a>
<a href="digger.html">04b &nbsp; Play the excavator movement and explore the yard</a>
<a href="Models.html#compare">05 &nbsp; Inspect the original, AI and hybrid forklifts</a>
<a href="production-dashboard.html">06 &nbsp; Check the processing times and decisions</a>
<a href="cat-950.html">07 &nbsp; Inspect the Cat 950 wheel loader and trace its dimensions</a>
<a href="workshop.html">08 &nbsp; Build the scissor lift and explore seven candidates</a>
<a href="04-Meeting-walkthrough.pdf">Presenter guide · PDF</a>
<a href="05-Evidence-and-limits.pdf">Evidence and limits · PDF</a>
<p>Discussion prototypes only. Technical review is outstanding.</p></html>""")
    archive = ROOT/'Meeting-demo.zip'
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
        for item in FILES:
            z.write(item, 'Meeting-demo/'+item.name)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        print(len(z.namelist()),'files verified,',archive.stat().st_size,'bytes')

