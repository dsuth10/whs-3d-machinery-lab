"""Open the travelling copy from disk with browser networking disabled."""
from playwright.sync_api import sync_playwright
from pathlib import Path

folder=Path(__file__).resolve().parents[1]/'Meeting-demo'
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',args=['--enable-unsafe-swiftshader'])
    t=b.new_page(viewport={'width':1280,'height':860})
    t.set_default_timeout(12000)
    t.context.set_offline(True)
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)[:120]))
    for name in ['forklift-offline.html','toyota-offline.html','8FG25.html','Kubota.html','Models.html','cat-950.html','workshop.html','digger.html','production-dashboard.html']:
        t.goto((folder/'START.html').as_uri())
        t.click('a[href^="'+name+'"]')
        if '-offline' in name:
            t.wait_for_selector('canvas')
            t.click('[data-mode="2"]')
            t.click('.answers button:nth-child(2)')
            assert 'Correct' in t.locator('.feedback').inner_text()
        elif name=='workshop.html':
            t.press('#lift','End')
            assert t.inner_text('#floor')=='5.64 m'
        elif name=='cat-950.html':
            t.click('#explore')
            t.wait_for_selector('#views:visible')
            t.click('[data-view="side"]')
            assert '8,238 mm' in t.inner_text('#measured')
        elif name=='digger.html':
            t.wait_for_selector('#pin:visible')
            t.get_by_role('button',name='Teeth down',exact=True).click()
            assert t.locator('#pose-bucket').input_value()=='-69'
        elif name=='production-dashboard.html':
            assert t.locator('#bench tr').count()==5
            assert t.locator('#choices details').count()==17
        else:
            t.wait_for_selector('#reset:visible')
            for btn in t.locator('[data-id]').all():
                btn.click()
                print('Selecting',btn.get_attribute('data-id'),t.locator('#download').get_attribute('download'))
                t.wait_for_selector('#reset:visible')
                assert t.locator('#download').get_attribute('download')==btn.get_attribute('data-id')+'.glb'
            if name=='Kubota.html':
                t.locator('#pose-boom').press('Home')
                assert t.locator('#joints output').nth(1).inner_text()==t.locator('#pose-boom').get_attribute('min')+'°'
        assert not errors,errors
        print(name,'OK')
    b.close()
