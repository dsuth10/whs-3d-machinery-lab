"""Local Edge checks for the standalone film and gallery."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
url='http://127.0.0.1:8752/' if '--http' in sys.argv else (root/('output/scroll-kubota/index.html' if '--stage' in sys.argv else 'Scroll-preview/index.html')).as_uri()
if '--live' in sys.argv:url='https://douglassutherland.com/whs/'
if '--site' in sys.argv:url='http://127.0.0.1:8753/whs/'
out=root/'output/playwright'
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',args=['--enable-unsafe-swiftshader'])
    for width,height,reduced in [(1440,900,False),(390,844,False),(1024,768,True)]:
        page=browser.new_page(viewport=dict(width=width,height=height),reduced_motion='reduce' if reduced else 'no-preference')
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda msg:print(msg.text[:140]) if msg.type=='error' else None)
        page.set_default_timeout(30000 if '--live' in sys.argv else 12000)
        page.goto(url)
        page.locator('body').aria_snapshot()
        print(width,errors,flush=True)
        page.wait_for_function("document.querySelector('video').readyState>=2 && document.querySelectorAll('canvas[data-loaded]').length===3")
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        def shot(name):
            page.wait_for_timeout(400)
            page.screenshot(path=out/f'{width}-{name}.jpg',quality=86)
        shot('hero')
        if not reduced:
            for fraction in [.4,.85,.25]:
                page.evaluate("v=>scrollTo(0,v*span())",fraction)
                page.wait_for_function("v=>Math.abs(document.querySelector('video').currentTime/document.querySelector('video').duration-v)<.02",arg=fraction)
                if fraction==.4:shot('detail')
                if fraction>.5:shot('kubota')
        assert page.evaluate('Math.round(video.duration*24)')==292
        for index in (2,1,0):
            page.locator('.chapters button').nth(index).click()
            assert page.locator('.copy').nth(index).is_visible()
        page.goto(url+'#kubota')
        page.wait_for_selector('.digger:visible')
        for f,caption in [(18,'Upper structure turns'),(40,'Boom lifts'),(74,'Arm extends'),(99,'Linkage repositions'),(135,'Bucket curls'),(19,'Upper structure turns')]:
            frame=147+f
            if reduced:
                page.locator('input').evaluate("(el,f)=>{el.value=Math.round(f*1000/291);el.dispatchEvent(new Event('input'))}",frame)
            else:
                page.evaluate("f=>scrollTo(0,Math.round(f/291*span()))",frame)
            page.wait_for_function('f=>!video.seeking && Math.abs(video.currentTime*24-f)<.2',arg=frame)
            assert page.locator('#cue').inner_text()==caption
            if f in (18,74,135):shot('motion-'+str(f))
        page.locator('.chapters button').first.click()
        page.locator('#play').click()
        page.wait_for_timeout(380)
        page.locator('#play').click()
        current=page.evaluate('position')
        page.locator('#back').click()
        page.wait_for_timeout(210)
        assert page.evaluate('position')<current
        page.locator('#fast').click()
        page.wait_for_timeout(300)
        assert page.evaluate('position')>current
        page.locator('#play').click()
        page.locator('input').press('End')
        page.wait_for_function("position===1")
        page.locator('.deck a').click()
        page.wait_for_timeout(700)
        shot('assets')
        page.locator('canvas').first.press('ArrowRight')
        for i,code in enumerate(['63','64','65']):
            page.locator('.notes').nth(i).click()
            assert code in page.locator('details[open] summary').inner_text()
        page.locator('select').select_option('Modelling')
        page.locator('summary').first.click()
        assert page.locator('details[open]').count()==1
        page.locator('select').select_option('')
        page.locator('#more').click()
        assert page.locator('details').count()==20
        page.locator('#record').scroll_into_view_if_needed()
        page.evaluate("location.hash='record'")
        page.wait_for_timeout(700)
        shot('log')
        page.locator('#shots button').last.click()
        assert page.locator('.copy').last.is_visible()
        for n,f in enumerate([20,43,78,135]):
            page.locator('#joints button').nth(n).click()
            page.wait_for_function('f=>!video.seeking && Math.abs(video.currentTime*24-f)<.2',arg=147+f)
        page.locator('#breakdown .cta').click()
        page.wait_for_selector('#pin:visible')
        assert page.inner_text('h2')=='Bucket'
        shot('bucket-close')
        page.locator('#side').click()
        shot('bucket-side')
        page.locator('.poses button').nth(3).click()
        shot('bucket-curl')
        page.locator('header a').first.click()
        page.wait_for_selector('.digger:visible')
        assert not errors,errors
        page.close()
        print('Passed',width)
    browser.close()
