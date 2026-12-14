"""Run exported course files with controlled same-origin parent APIs."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory

with sync_playwright() as p, TemporaryDirectory() as tmp:
    b=p.chromium.launch(channel='msedge',args=['--disable-webgl'])
    root=Path(tmp)
    from functools import partial
    from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
    import threading
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=tmp))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    models=['forklift','toyota']
    if Path('Course-delivery/custom/SCORM-1.2.zip').exists(): models.append('custom')
    for model in models:
        folder=Path('Course-delivery')/model
        with ZipFile(folder/'SCORM-1.2.zip') as z:
            assert z.testzip() is None
            manifest=ET.fromstring(z.read('imsmanifest.xml'))
            assert manifest.find('.//{*}resource').get('href')=='index.html'
            (root/'scorm.html').write_bytes(z.read('index.html'))
        (root/'storyline.html').write_bytes((folder/'Storyline/index.html').read_bytes())
        for kind in ['scorm','storyline','reject']:
            t=b.new_page()
            t.set_default_timeout(5000)
            t.route('**/*',lambda r:r.continue_() if r.request.url.startswith('http://127.0.0.1:') else r.abort())
            errors=[]
            t.on('pageerror',lambda e:errors.append(str(e)))
            (root/'host.html').write_text("""<script>
            window.log={};
            window.API={LMSInitialize(){log.start=true;return 'true'},
            LMSSetValue(k,v){log[k]=v;return 'true'},
            LMSCommit(){log.commit=true;return 'COMMIT'},
            LMSFinish(){log.end=true;return 'true'}};
            window.GetPlayer=()=>({SetVar(k,v){log[k]=v}});
            </script><iframe width="1150" height="820" src="FILE.html"></iframe>""".replace('COMMIT','false' if kind=='reject' else 'true').replace('FILE','storyline' if kind=='storyline' else 'scorm'))
            t.goto(f'http://127.0.0.1:{srv.server_port}/host.html')
            f=t.frame_locator('iframe')
            f.locator('canvas').wait_for()
            assert not f.locator('#edit').is_visible()
            f.locator('[data-mode="2"]').click()
            for a in [1,0,1]:
                f.locator('.answers button').nth(a).click()
                assert not t.evaluate('log.commit||log.WHSComplete')
                f.locator('.actions .primary').click()
            score=int(f.locator('#panel h2').inner_text().split()[0])
            if model!='custom':assert score==2
            percent=round(score*100/3)
            if kind=='reject':
                assert 'did not confirm' in f.locator('main').inner_text()
            t.evaluate("document.querySelector('iframe').src='about:blank'")
            if kind!='storyline':t.wait_for_function('log.end')
            log=t.evaluate('log')
            if kind=='storyline':assert log=={'WHSScore':percent,'WHSComplete':True}
            else:assert log['start'] and log['commit'] and log['cmi.core.score.raw']==str(percent) and log['cmi.core.lesson_status']=='completed'
            assert not errors,errors
            print(model,kind,log,flush=True)
            t.close()
    b.close()
