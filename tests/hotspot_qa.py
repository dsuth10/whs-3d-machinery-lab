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
    for mode in ['software','embedded','gpu']:
        if mode=='embedded' and '--offline' in sys.argv:continue
        b=p.chromium.launch(channel='msedge',args=['--disable-webgl'] if mode=='software' else ['--enable-unsafe-swiftshader'])
        for name,width in [('forklift',1280),('toyota',390)]:
            t=b.new_page(viewport={'width':width,'height':860},has_touch=width<500)
            if mode=='embedded':
                if '--live' in sys.argv:
                    # Allow the hosting provider to finish its browser check before
                    # blocking subresources on the independent lesson navigation.
                    t.goto(base,wait_until='domcontentloaded')
                    t.wait_for_selector('main .intro')
                t.route('**/*',lambda r:r.continue_() if r.request.resource_type=='document' else r.abort())
            t.set_default_timeout(20000)
            if '--offline' in sys.argv:
                t.context.set_offline(True)
                t.goto((Path.cwd()/(name+'-offline.html')).as_uri())
            else:t.goto(base+'lesson.html?machine='+name,wait_until='domcontentloaded')
            t.wait_for_selector('#pins button:visible')
            print(name,mode,t.locator('#hint').inner_text(),flush=True)
            stage=t.locator('#stage')
            def snap(label):
                return stage.screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{mode}-{label}.png'))
            snap('start')
            assert t.locator('canvas:visible').count()==1
            pin=t.locator('#pins button').nth(1)
            if width<500:pin.tap()
            else:pin.click()
            assert 'Front tyre' in t.locator('#part-label').inner_text()
            before=snap('tyre')
            t.click('#left')
            assert before!=snap('turned')
            assert 'Front tyre' in t.locator('#part-label').inner_text()
            t.click('#right')
            if mode!='embedded':
                box=stage.bounding_box()
                x,y=box['x']+.62*box['width'],box['y']+.54*box['height']
                t.mouse.move(x,y);t.mouse.down();t.mouse.move(x-90,y+18,steps=6);t.mouse.up()
                assert before!=snap('drag')
                # Hit-test the mesh itself from the default angle, outside the pin.
                t.click('#home')
                if width==1280:
                    pt=pin.bounding_box()
                    t.mouse.click(pt['x']+pt['width']/2+26,pt['y']+pt['height']/2)
                else:
                    pin.tap()
                assert 'Front tyre' in t.locator('#part-label').inner_text()
                assert t.locator('#part-label').is_visible()
            t.locator('#part-label button').click()
            assert t.locator('#part-label').is_hidden()
            for i in range(8):
                t.locator('.list button').nth(i).click()
                assert t.locator('#panel h2').inner_text() in t.locator('#part-label').inner_text()
                assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
                assert t.locator('#part-label').is_visible()
                assert t.evaluate("""() => {
                    const b=document.querySelector('#part-label').getBoundingClientRect();
                    const a=document.querySelector('#stage').getBoundingClientRect();
                    return b.left>=a.left && b.top>=a.top && b.right<=a.right && b.bottom<=a.bottom;
                }""")
            t.close()
        b.close()
