"""Build the self-contained web lesson or either portable single-machine copy."""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HUB = ROOT.parents[1] / "Code Projects/douglassutherland.com/site/whs"


def read(name):
    return (HUB / name).read_text(encoding="utf-8-sig")


def uri(name, mime):
    return f"data:{mime};base64," + base64.b64encode((HUB / name).read_bytes()).decode()


def replace(text, old, new):
    if old not in text:
        raise ValueError(f"Source changed. Check {old}")
    return text.replace(old, new)


def build(package):
    if package == 'digger':
        html = (ROOT/'digger-template.html').read_text(encoding='utf-8-sig')
        data = {'geometry': base64.b64encode((HUB/'excavator.glb').read_bytes()).decode()}
        return bundle(html, data, 'digger.js', HUB/'digger.html')
    machines = {}
    for name in (['forklift','toyota'] if package=='web' else [package]):
        data=json.loads(read(name+'.json'))
        data['geometry']=base64.b64encode((HUB/data['model']).read_bytes()).decode('ascii')
        machines[name]=data
    html=(ROOT/'lesson-template.html').read_text(encoding='utf-8-sig')
    if package!='web':
        html=html.replace('href="./"', 'href="https://douglassutherland.com/whs/"')
        html=html.replace('href="workflow.html"', 'href="https://douglassutherland.com/whs/workflow.html"')
    html=replace(html,'<link rel="stylesheet" href="lesson.css">','<style>'+read('lesson.css')+'</style>')
    html=replace(html,'<script type="module" src="lesson.js"></script>','')
    output=HUB/'lesson.html' if package=='web' else ROOT/(package+'-offline.html')
    bundle(html, machines, 'lesson.js', output)


def bundle(html, machines, entry, output):
    binary=Path(tempfile.gettempdir())/'whs-viewer-deps/node_modules/@esbuild/win32-x64/esbuild.exe'
    exe=os.environ.get('ESBUILD') or (str(binary) if binary.is_file() else shutil.which('esbuild'))
    if not exe:
        raise RuntimeError('Install esbuild 0.28.2 locally and set ESBUILD to its executable.')
    js=subprocess.check_output([exe,entry,'--bundle','--format=iife','--minify','--target=es2020'],cwd=HUB).decode()
    js=re.sub(r'</script',r'<\\/script',js,flags=re.I)
    # Normalise whitespace in the bundled multiline GLSL sources.
    js='\n'.join(line.expandtabs(2).rstrip() for line in js.split('\n'))
    body='<!--\n'+read('three-LICENSE.txt')+'\n-->'
    body+='<script type="application/json" id="machines">'+json.dumps(machines).replace('<','\\u003c')+'</script>'
    body+='<script>'+js+'</script>'
    html=replace(html,'</body>',body+'</body>')
    output.write_bytes(html.encode('utf8'))
    print(output.name,output.stat().st_size)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",nargs="?",default="forklift",choices=["digger","web","forklift","toyota"])
    build(parser.parse_args().package)
