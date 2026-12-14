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
        def snap(label):
            t.screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{label}.png'),full_page=True)
            assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        snap('digger')
        if width==1280:
            t.locator('canvas').click(position={'x':205,'y':250})
            assert t.inner_text('h2')=='Arm',t.inner_text('h2')
        def point():
            assert t.is_visible('#pin')
            box=t.locator('#pin').bounding_box()
            assert 0 < box['y'] < 840,box
            return box
        stage=t.locator('canvas').bounding_box()
        x,y=stage['x']+stage['width']/2,stage['y']+stage['height']/2
        before=point()
        t.mouse.move(x,y)
        t.mouse.down()
        t.mouse.move(x+80,y+20,steps=5)
        t.mouse.up()
        assert before!=point()
        t.click('#home')
        for i in range(7):
            t.locator('#parts button').nth(i).click()
            assert t.inner_text('#tag')==t.inner_text('h2')
            point()
            t.click('#close')
            point()
            t.click('#home')
        t.click('#top')
        before=point()
        t.locator('#pose-upper').press('Home')
        assert before!=point()
        t.click('#side')
        for joint,key in [('boom','Home'),('arm','End')]:
            before=point()
            t.locator('#pose-'+joint).press(key)
            assert before!=point()
        t.click('#close')
        before=point()
        t.locator('#pose-bucket').press('End')
        assert before!=point()
        snap('bucket')
        t.click('#home')
        before=point()
        t.click('#left')
        assert before!=point()
        t.click('#quiz')
        for answer in [1,0,2]:
            buttons=t.locator('#answers button')
            buttons.nth((answer+1)%3).click()
            assert t.is_hidden('#next')
            buttons.nth(answer).click()
            assert 'Correct' in t.inner_text('#feedback')
            t.click('#next')
        assert t.inner_text('h2')=='Tracks'
        assert not errors,errors
        t.close()
        print(width,'passed')
    b.close()
