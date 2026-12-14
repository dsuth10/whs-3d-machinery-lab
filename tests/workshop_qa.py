from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
live='--live' in sys.argv
base='https://douglassutherland.com/whs/' if live else 'http://127.0.0.1:8753/whs/'
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=not live,args=['--enable-unsafe-swiftshader'])
    for width in [1280,390]:
        t=browser.new_page(viewport=dict(width=width,height=850))
        errors=[]
        t.on('pageerror',lambda e: errors.append(str(e)))
        t.goto(base,wait_until='domcontentloaded')
        t.click('a[href="workshop.html"]')
        for url in [base+'workshop.html', Path('Genie-GS-1932/demonstration.html').resolve().as_uri()]:
            if url.startswith('file:'):
                t.context.set_offline(True)
                t.goto(url)
            t.wait_for_selector('#reset')
            assert t.locator('article').count()==7
            t.click('#reset')
            assert t.is_disabled('#lift') and t.is_disabled('#extend')
            t.locator('.steps button').nth(1).click()
            assert t.inner_text('#floor')=='0.89 m'
            assert t.locator('#arms path').count()==6
            for value in ['Home','PageUp','End']:
                t.press('#lift',value)
                assert t.evaluate("Array.from(document.querySelectorAll('#arms path')).every(p=>Math.abs(p.getTotalLength()-1.82)<0.0001)")
            t.press('#lift','End')
            assert t.inner_text('#floor')=='5.64 m'
            t.locator('.steps button').last.click()
            t.press('#extend','End')
            assert '2.79 m' in t.inner_text('#length')
            assert t.evaluate('document.body.scrollWidth<=innerWidth')
            t.locator('.lab').screenshot(path=f'output/playwright/workshop-{width}.png')
            t.press('#extend','Home')
            t.press('#lift','Home')
            assert t.inner_text('#floor')=='0.89 m' and '1.88 m' in t.inner_text('#length')
            assert not errors,errors
            print(width,url,'passed')
        t.close()
    browser.close()
