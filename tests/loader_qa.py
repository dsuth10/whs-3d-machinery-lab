"""Test the first loader study, including the static fallback and the original library links."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
base='https://douglassutherland.com/whs/' if '--live' in sys.argv else 'http://127.0.0.1:8753/whs/'
out=Path('output/playwright')
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',args=['--enable-unsafe-swiftshader'])
    for width in [1280,390]:
        page=browser.new_page(viewport=dict(width=width,height=850))
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.on('response',lambda response: errors.append(response.url) if response.status>=400 else None)
        page.goto(base+'cat-950.html')
        assert page.evaluate('document.querySelector("img").naturalWidth>=1280 && document.body.scrollWidth<=innerWidth')
        assert page.locator('a[href*="#page="]').count()==4
        page.screenshot(path=out/f'cat-{width}.jpg',full_page=True)
        page.click('#explore')
        page.wait_for_selector('canvas',timeout=60000)
        assert page.inner_text('#measured')=='8,238 mm long · 2,927 mm wide · 3,736 mm high'
        frames=set()
        for view in ['home','side','front']:
            page.click(f'[data-view="{view}"]')
            frames.add(page.locator('canvas').screenshot(path=out/f'cat-{width}-{view}.jpg'))
        assert len(frames)==3 and page.evaluate('document.body.scrollWidth<=innerWidth')
        assert page.locator('#motion-panel').is_visible()
        page.click('[data-view="side"]')
        page.click('[data-pose="full_lift_carry_60"]')
        page.wait_for_timeout(750)
        lift_shot=page.locator('canvas').screenshot(path=out/f'cat-{width}-lift.jpg')
        page.click('[data-pose="dump_53"]')
        page.wait_for_timeout(750)
        dump_shot=page.locator('canvas').screenshot(path=out/f'cat-{width}-dump.jpg')
        assert lift_shot!=dump_shot and 'Dump' in page.inner_text('#cycle-readout')
        page.click('#play-cycle')
        assert page.get_attribute('#play-cycle','aria-pressed')=='true'
        page.wait_for_timeout(500)
        assert '/ 9.8 s' in page.inner_text('#cycle-readout')
        page.click('#play-cycle')
        assert page.get_attribute('#play-cycle','aria-pressed')=='false'
        assert page.evaluate('document.body.scrollWidth<=innerWidth')
        page.goto(base+'#research')
        page.wait_for_url('**/library.html#research')
        assert page.locator('#research').is_visible()
        assert not errors,errors
        page.close()
        print(width,'poster, 3 views, references and library redirect passed')
    browser.close()
