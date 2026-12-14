"""Run from the consulting workspace with Python and Playwright for Edge."""
from playwright.sync_api import sync_playwright
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading,sys,tempfile,json
site=Path('../../Code Projects/douglassutherland.com/site').resolve()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
if '--live' in sys.argv:
    base='https://douglassutherland.com/whs/'
else:
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(site)))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{srv.server_port}/whs/'
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',args=['--enable-unsafe-swiftshader'])
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse
    hub=site/'whs'
    pages=sorted(hub.rglob('*.html'))
    snapshot=json.loads((hub/'production/record.json').read_text(encoding='utf8'))
    assert len({event['id'] for event in snapshot['events']})==len(snapshot['events'])
    for f in pages:
        parsed=BeautifulSoup(f.read_text(encoding='utf-8'),'html.parser')
        assert len(parsed.select('h1'))==1
        for tag in parsed.select('[href],[src]'):
            url=urlparse(urljoin('https://douglassutherland.com/whs/'+f.relative_to(hub).as_posix(),tag.get('href',tag.get('src'))))
            if not url.path.startswith('/whs/') or url.hostname!='douglassutherland.com': continue
            target=site/url.path.lstrip('/')
            if target.is_dir(): target=target/'index.html'
            assert target.exists(),(f,url)
            if url.fragment and target.suffix=='.html':
                assert BeautifulSoup(target.read_text(encoding='utf-8'),'html.parser').find(id=url.fragment),(f,url)
    for width in [390,1280]:
        t=b.new_page(viewport=dict(width=width,height=860))
        errors=[]
        t.on('pageerror',lambda e:errors.append(str(e)))
        for f in pages:
            path=f.relative_to(hub).as_posix().removesuffix('index.html')
            t.goto(base+path,wait_until='domcontentloaded')
            t.wait_for_selector('main h1')
            t.wait_for_load_state('load')
            t.evaluate('document.fonts.ready')
            t.wait_for_function('document.styleSheets.length>0 && [...document.querySelectorAll("link[rel=stylesheet]")].every(x=>x.sheet)')
            t.evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
            if path=='production/':
                t.wait_for_selector('#bench tr')
                assert t.locator('#bench tr').count()==5
                assert t.locator('#choices details').count()==17
                assert t.locator('#events article').count()==len(snapshot['events'])
            if path=='lesson.html':
                t.wait_for_selector('#pins button:visible')
                t.locator('summary').click()
                t.locator('.list button').nth(1).click()
                assert 'Front tyre' in t.locator('#part-label').inner_text()
            if path=='excavator.html':
                t.wait_for_selector('#reset:visible')
                t.click('[data-id="excavator"]')
                t.wait_for_selector('#joints:visible')
                assert t.locator('img[src="kubota-rigged.png"]').evaluate('im=>im.naturalWidth')==1600
            t.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager')")
            t.wait_for_function('[...document.images].every(i=>i.naturalWidth>0)')
            assert t.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,path,t.title(),t.evaluate('document.documentElement.scrollWidth'))
            print(width,path or '/',flush=True)
        assert not errors,errors
        t.close()
    b.close()
