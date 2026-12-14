"""Stage only reviewed presentation files. Publication still uses the website repository."""
from pathlib import Path
from shutil import copyfile
import json, re
from offline_lesson import HUB,ROOT

src=ROOT/'Scroll-preview'
data=(src/'data.js').read_text(encoding='utf8')
record=json.loads(data.removeprefix('window.production=').strip().removesuffix(';'))
events=json.loads((HUB/'production/record.json').read_text(encoding='utf8'))['events']
assert {e['id']:e for e in record['events']}=={e['id']:e for e in events}
assert not re.search(r'(?i)C:\\\\Users|@|Review-records|Meeting-demo',json.dumps(events))
assets=['film.css','film.js','data.js','models.js','cone.glb','bollard.glb','rail.glb','poster.jpg','workplace.mp4','side-curl-start.jpg','side-curled.jpg']
assets.extend(s['image'] for s in record['shots']+record['shots'][-1]['movements'])
for name in assets:
    assert Path(name).name==name
    if name=='film.js':
        (HUB/name).write_text((src/name).read_text(encoding='utf8').rstrip()+'\n',encoding='utf8')
    else:
        copyfile(src/name,HUB/name)
html=(src/'index.html').read_text(encoding='utf8')
html=html.replace('https://douglassutherland.com/whs/"','library.html"').replace('https://douglassutherland.com/whs/','')
html=html.replace('Library ↗','Library →').replace('Published dashboard ↗','Production dashboard →')
html=html.replace('<main>', """<main>
<span hidden id="kubota"></span><span hidden id="compare"></span><span hidden id="learning"></span><span hidden id="research"></span>
<script>
function legacyRoute(){
  if(['#compare','#learning','#research'].includes(location.hash))location.replace('library.html'+location.hash)
}
legacyRoute()
addEventListener('hashchange',legacyRoute)
</script>""")
html=html.replace('loading="lazy" ','')
html=html.replace('<section id="models"', '''<section class="loader-feature" aria-label="Build a scissor lift"><a href="workshop.html"><div><small>Interactive workshop &nbsp; / &nbsp; Genie GS-1932</small><h2>Build a <em>scissor lift</em></h2>Explore seven machine studies →</div><svg viewBox="0 0 400 230" aria-hidden="true"><g fill="none" stroke-width="7"><path stroke="#d3e5ee" d="M122 190L272 150L122 110L272 70M272 190L122 150L272 110L122 70"/><path stroke="#29adff" d="M100 70V20H295V70Z M100 45H295M165 20V70M230 20V70"/><path stroke="#ffbd38" d="M295 70H352V20H295M295 45H352"/></g><rect x="100" y="186" width="195" height="28" fill="#268bca"/><g stroke="#a7baca" stroke-width="4" fill="#161c26"><circle cx="125" cy="211" r="14"/><circle cx="270" cy="211" r="14"/></g></svg></a></section>
<section class="loader-feature" aria-label="Latest machinery study">
<a href="cat-950.html"><div><small>New study &nbsp; / &nbsp; Standard Lift</small><h2>Cat <em>950</em></h2>Inspect the wheel loader and its measurements →</div><img src="cat-950.jpg" alt="Blender study of the Cat 950 wheel loader"></a></section>
<section id="models"''')
html=html.replace('href="digger.html#bucket">Inspect the bucket in 3D →</a>', 'href="digger.html#bucket">Inspect the bucket in 3D →</a> &nbsp; <a href="digger.html#teeth-down">Teeth down →</a>')
html=html.replace('<nav><a href="#models">3D assets</a>', '<nav><a href="cat-950.html">Cat 950</a><a href="#models">3D assets</a>')
(HUB/'index.html').write_text(html.rstrip()+'\n',encoding='utf8')
with (HUB/'film.css').open('a',encoding='utf8') as out:
    out.write("""
.loader-feature a{display:grid;align-items:center;grid-template-columns:2fr 3fr;gap:3vw;padding:4vw var(--edge);background:#090b0e;font-weight:bold}
.loader-feature svg,.loader-feature img{width:100%;display:block}
.loader-feature h2{margin:.18em 0}
@media(max-width:760px){.loader-feature a{grid-template-columns:1fr;padding:10vw var(--edge)}header nav{gap:3vw}header nav a{font-size:clamp(11px,3vw,14px)}}
""")
print('Staged film and',len(assets),'assets for',len(events),'events')
