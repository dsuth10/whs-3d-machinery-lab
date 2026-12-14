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
    for width in (1280,390):
        t=b.new_page(viewport={'width':width,'height':860})
        errors=[]
        t.on('pageerror',lambda e:errors.append(str(e)))
        t.goto(base+'excavator.html',wait_until='domcontentloaded')
        t.wait_for_selector('#reset:visible')
        t.click('[data-id="excavator"]')
        t.wait_for_selector('#joints:visible')
        stage=t.locator('#stage')
        def pic(label):
            return stage.screenshot(path=str(Path(tempfile.gettempdir())/f'lesson-{width}-{label}.png'))
        if '--live' not in sys.argv:
            gap=t.evaluate("""async () => {
              const T=await import('./three.module.js');
              const {attachControls}=await import('./joints.js');
              const {scene}=await new T.GLTFLoader().loadAsync('excavator.glb');
              scene.scale.setScalar(.48);
              scene.position.set(1,-.6,0);
              const form=document.createElement('div');
              attachControls(scene,form,()=>scene.updateMatrixWorld(true));
              const sliders=[...form.querySelectorAll('input')];
              let maxGap=0;
              for(let bits=0;bits<16;bits++){
                sliders.forEach((s,i)=>{s.value=(bits&(1<<i))?s.max:s.min;s.oninput();});
                for(const name of ['boom','arm','bucket']){
                  const obj=suffix=>scene.getObjectByName(name+'_cylinder_'+suffix);
                  const tip=obj('rod_pin').getWorldPosition(new T.Vector3());
                  const rod=obj('rod');
                  rod.geometry.computeBoundingBox();
                  const end=rod.localToWorld(new T.Vector3(0,rod.geometry.boundingBox.max.y,0));
                  maxGap=Math.max(maxGap,end.distanceTo(tip)*1000/.48);
                }
              }
              return maxGap;
            }""")
            print('Largest rendered cylinder gap (mm)',gap)
            assert gap<0.1,gap
        start=pic('folded')
        last=start
        for name,key in [('upper','End'),('boom','Home'),('arm','End'),('bucket','Home')]:
            t.locator('#pose-'+name).press(key)
            shot=stage.screenshot()
            assert last!=shot,name
            last=shot
        pic('moved')
        t.click('#joints button')
        assert t.locator('#joints output').all_text_contents()==['0°']*4
        assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        t.click('[data-id="kubota"]')
        t.wait_for_selector('#reset:visible')
        assert t.locator('#joints').is_hidden()
        t.locator('summary').first.click()
        t.wait_for_function('[...document.images].every(i=>i.naturalWidth>0)')
        t.goto(base+'production/',wait_until='domcontentloaded')
        t.wait_for_selector('#bench tr')
        assert t.locator('#bench tr').count()==5
        t.select_option('#scope','Machine')
        t.select_option('#stage','Modelling')
        assert t.locator('#events article').count()>1
        assert not errors,errors
        print(width,'Four joints, restore, image comparison and dashboard passed.')
        t.close()
    b.close()
