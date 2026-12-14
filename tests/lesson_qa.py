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
    for width in ([1280,390] if '--live' in sys.argv or '--offline' in sys.argv else [1280,768,390]):
        t=b.new_page(viewport=dict(width=width,height=840),has_touch=width<600)
        t.set_default_timeout(18000)
        errors=[]
        t.on('pageerror',lambda e:errors.append(str(e)))
        t.on('console',lambda m:print(m.text[:200]) if m.type=='error' else None)
        if '--offline' in sys.argv:
            t.context.set_offline(True)
            t.goto(Path('toyota-offline.html' if '--toyota' in sys.argv else 'forklift-offline.html').resolve().as_uri())
        else:
            t.goto(base+'lesson.html'+('?machine=toyota' if '--toyota' in sys.argv else ''),wait_until='domcontentloaded')
        t.wait_for_selector('canvas')
        if '--toyota' in sys.argv: assert '8FG25' in t.locator('h1').inner_text()
        def snap(label):
            t.screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{label}.png'),full_page=True)
            assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        snap('start')
        t.locator('#pins button').nth(1).tap() if width==390 else t.locator('#pins button').nth(1).click()
        assert t.locator('#panel h2').inner_text()=='Front tyre'
        for i in range(8):
            t.locator('.list button').nth(i).click()
            assert t.locator('#pins button').nth(i).get_attribute('aria-pressed')=='true'
        for id in ['home','setting','swing','blind','cab','move','top']:
            t.click('#'+id)
            if id=='swing' and '--v1' not in sys.argv:
                t.locator('#angle').press('End')
                assert t.locator('#degrees').inner_text()=='36°'
                snap('turn')
            if id in ['cab','move','top']:snap(id)
        t.click('[data-mode="1"]')
        for i in range(8):
            t.click('.answers button')
            assert t.locator('.feedback').inner_text()
            t.click('.actions .primary')
        assert 'Eight' in t.locator('#panel h2').inner_text()
        t.click('.actions .primary')
        for i,answer in enumerate([1,0,2]):
            snap(str(i))
            t.locator('.answers button').nth(answer).click()
            assert t.locator('.feedback').inner_text().startswith('Correct')
            t.click('.actions .primary')
        assert '3 of 3' in t.locator('#panel h2').inner_text()
        t.click('.actions button:first-child')
        t.click('.answers button:first-child')
        assert t.locator('.wrong').count()==1
        assert not errors,errors
        print(base,width,'passed',flush=True)
        if '--toyota' not in sys.argv and '--offline' not in sys.argv:
            t.goto(base+'library.html',wait_until='domcontentloaded')
            t.wait_for_selector('#stage canvas:visible')
            for model in ['reference','texture','repeat','hybrid']:
                t.click('[data-id="'+model+'"]')
                t.wait_for_selector('#reset:visible')
                assert t.locator('#download').get_attribute('href')==model+'.glb'
                t.click('#reset')
            t.click('a[href="excavator.html"]')
            t.wait_for_selector('#reset:visible')
            assert t.locator('#download').get_attribute('href')=='kubota.glb'
            t.locator('#stage').screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-kubota.png'))
            assert not errors, errors
        if '--offline' not in sys.argv and '--v1' not in sys.argv:
            t.goto(base+'toyota.html',wait_until='domcontentloaded')
            for choice in ['toyota','reconstruction']:
                t.click('[data-id="'+choice+'"]')
                t.wait_for_selector('#reset:visible')
                assert t.locator('#download').get_attribute('href')==choice+'.glb'
                t.locator('#stage').screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{choice}.png'))
            assert not errors, errors
        t.close()
    b.close()
