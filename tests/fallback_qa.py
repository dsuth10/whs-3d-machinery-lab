"""Check lesson access without WebGL and battery of keyboard-only interactions."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge', args=['--disable-webgl'])
    for name in ['forklift','toyota']:
        t=browser.new_page(viewport={'width':320,'height':700})
        t.context.set_offline(True)
        t.goto((Path(__file__).resolve().parents[1]/'Meeting-demo'/(name+'-offline.html')).as_uri())
        t.wait_for_selector('canvas:visible')
        assert t.locator('#left').is_visible()
        t.locator('#left').press('Enter')
        print(name,'width',t.evaluate('document.documentElement.scrollWidth'))
        t.locator('[data-mode="1"]').press('Enter')
        t.locator('.answers button').press('Enter')
        assert t.locator('.feedback').is_visible()
        t.locator('[data-mode="2"]').press('Enter')
        for answer in (1,0,2):
            t.locator('.answers button').nth(answer).press('Enter')
            assert t.locator('.feedback').inner_text().startswith('Correct')
            t.locator('.actions .primary').press('Enter')
        assert '3 of 3' in t.locator('#panel h2').inner_text()
        assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(name,'keyboard activation and software-rendered lesson passed')
        t.close()
    browser.close()
