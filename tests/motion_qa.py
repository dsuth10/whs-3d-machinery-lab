"""Run from the consulting workspace with Python and Playwright for Edge."""
from playwright.sync_api import sync_playwright
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading,sys,tempfile,json
site=Path('../../Code Projects/douglassutherland.com/site').resolve()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
if '--preview' in sys.argv:
    base='http://127.0.0.1:8752/'
elif '--stage' in sys.argv:
    base=(Path('output/scroll-kubota').resolve().as_uri()+'/')
elif '--live' in sys.argv:
    base='https://douglassutherland.com/whs/'
else:
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(site)))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{srv.server_port}/whs/'
curl=json.loads(Path('tests/kubota/corrected/checks.json').read_text())['interactive_gltf_degrees']['curl_end']['bucket']
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',args=['--disable-webgl'] if '--cpu' in sys.argv else ['--enable-unsafe-swiftshader'])
    for width in [1280,390]:
        t=b.new_page(viewport=dict(width=width,height=840),has_touch=width<600)
        errors=[]
        t.on('pageerror',lambda e:errors.append(str(e)))
        t.on('console',lambda m:print(m.text[:200]) if m.type=='error' else None)
        if '--offline' in sys.argv:
            t.context.set_offline(True)
            t.goto(Path('Meeting-demo/START.html').resolve().as_uri())
            t.click('a[href="digger.html"]')
        else:
            t.goto(base+'digger.html',wait_until='domcontentloaded')
        t.wait_for_selector('canvas')
        def pic(id):
            t.locator('#stage').screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{id}.png'))
            assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        t.click('#side')
        t.click('#parts button:last-child')
        bucket=t.locator('#pose-bucket')
        t.get_by_role('button',name='Reach',exact=True).click()
        assert bucket.input_value()=='0'
        bucket.press('Home')
        assert t.locator('#joints output').all_text_contents()==['0°','-30°','103°','-69°']
        pic('teeth-down')
        bucket.press('End')
        assert bucket.input_value()=='36'
        t.get_by_role('button',name='Teeth down',exact=True).click()
        assert bucket.input_value()=='-69'
        t.click('#joints>button')
        assert bucket.input_value()=='0'
        t.locator('.poses button').last.click()
        t.wait_for_function("document.getElementById('pose-boom').value< -5")
        t.locator('.poses button').last.click()
        if width==1280:
            t.locator('.poses button').last.click()
            t.wait_for_function("document.querySelector('.poses button:last-child').textContent==='Play movement'",timeout=25000)
            assert t.locator('#joints output').all_text_contents()==['0°','-45°','105°',str(curl)+'°']
            pic('curl-end')
        for i in range(4):
            t.locator('.poses button').nth(i).click()
            pic('pose'+str(i))
            assert t.is_visible('#tag')
        t.click('#joints>button')
        t.click('#yard-toggle')
        t.click('#sweep-toggle')
        t.click('#overhead-view')
        pic('yard')
        t.click('#cab-view')
        pic('seat')
        t.click('#yard-quiz')
        t.click('#yard-answers button')
        assert 'illustration' in t.inner_text('#yard-feedback')
        t.click('#side')
        for key in ['arm','bucket','boom','upper']:
            t.locator('#pose-'+key).press('End' if key in ['upper','arm','bucket'] else 'Home')
            pic('after-'+key)
        assert t.locator('#joints output').all_text_contents()==['180°','-65°','125°',str(curl)+'°']
        print(width,t.locator('#joints output').all_text_contents(),errors,flush=True)
        assert not errors
        t.close()
    b.close()
