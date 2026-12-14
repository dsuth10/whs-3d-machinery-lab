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
    from zipfile import ZipFile
    from xml.etree import ElementTree
    from tempfile import TemporaryDirectory
    for width in [1280,390]:
        t=b.new_page(viewport={'width':width,'height':840})
        errors=[]
        t.set_default_timeout(12000)
        t.on('pageerror',lambda e: errors.append(str(e)))
        t.goto(base+'lesson.html'+('' if width==1280 else '?machine=toyota'))
        t.wait_for_selector('canvas')
        for btn in ['dock','lorry','top']:
            t.click('#'+btn)
            t.locator('.visual').screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{btn}-new.png'))
        t.click('#dock')
        t.click('#vr')
        t.wait_for_selector('#xrStatus')
        t.click('#lab')
        t.select_option('#experiment','corner')
        t.click('#trace')
        t.click('#play')
        t.click('#play')
        t.locator('#progress').press('Home')
        print(t.inner_text('#evidence'))
        t.click('#perspective')
        t.click('#shift')
        print(t.inner_text('#evidence'))
        t.click('#perspective')
        t.locator('#progress').press('End')
        t.locator('.visual').screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-corner.png'))
        t.locator('#progress').press('Home')
        for kind in ['curve','stop','height']:
            t.select_option('#experiment',kind)
            t.locator('#parameter').press('End')
            t.click('#play')
            t.wait_for_timeout(330)
            assert t.is_hidden('#pins button:first-child')
            assert 'm' in t.inner_text('#result')
            assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
            t.locator('.visual').screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{kind}.png'))
        t.click('#lab')
        t.click('#edit')
        t.get_by_label('Lesson title',exact=True).fill('Test </script> lesson')
        t.get_by_label('Part name',exact=True).fill('Test part')
        t.get_by_label('Inspection order',exact=False).fill('1,2,3,4,5,6,7,8')
        t.get_by_label('Image description').fill('Model example')
        t.locator('#fields input[type=file]').first.set_input_files(site/'whs/production/forklift.png')
        t.get_by_text('Remove image').wait_for()
        t.click('#apply')
        assert t.inner_text('#name')=='Test part',t.inner_text('#editStatus')
        assert t.locator('#media img').evaluate('x=>x.naturalWidth>0')
        assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        with TemporaryDirectory() as tmp:
            for id,path in [('save','draft.json'),('standalone','index.html')]:
                with t.expect_download() as d:t.click('#'+id)
                d.value.save_as(Path(tmp)/path)
            t.set_input_files('#import',Path(tmp)/'draft.json')
            t.wait_for_function("document.querySelector('#editStatus').textContent.includes('loaded')")
            t.set_input_files('#import',Path(tmp)/'index.html')
            t.wait_for_function("document.querySelector('#editStatus').textContent.includes('rejected')")
            t.context.set_offline(True)
            t.goto((Path(tmp)/'index.html').as_uri())
            t.wait_for_selector('canvas')
            assert t.inner_text('h1')=='Test </script> lesson'
            t.click('[data-mode="1"]')
            assert t.inner_text('#panel h2')=='Test part'
        assert not errors,errors
        print(width,'editor, media, portable file, path lab, XR fallback passed',flush=True)
        t.close()
    b.close()
