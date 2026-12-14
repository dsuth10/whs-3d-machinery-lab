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
    t=b.new_page()
    t.goto(base+'delivery.html')
    result=t.evaluate("""async()=>{
      const T=await import('./three.module.js');
      const {headset}=await import('./spatial.js');
      const {scene:model}=await new T.GLTFLoader().loadAsync('./reference.glb');
      const {parts}=await (await fetch('./forklift.json')).json();
      const session=new EventTarget();
      Object.defineProperty(navigator,'xr',{value:{requestSession:async()=>session}});
      const host=document.createElement('div');
      host.innerHTML='<button id="vr"></button><p id="xrStatus"></p>';
      document.body.append(host);
      let loop,world,resumed=false;
      const renderer={xr:{setSession:async()=>{},setReferenceSpaceType(){}},
        setAnimationLoop(fn){loop=fn;},render(s){world=s;}};
      headset(renderer,model,parts,()=>{resumed=true;});
      await document.getElementById('vr').onclick();
      loop();
      const group=world.children.find(o=>o.isGroup);
      const pin=group.children[0].children.at(-1);
      const positions=[];
      for(let i=0;i<8;i++){
        positions.push(pin.position.equals(new T.Vector3(...parts[i].anchor)));
        session.dispatchEvent(new Event('select'));
      }
      session.dispatchEvent(new Event('squeeze'));
      session.dispatchEvent(new Event('end'));
      return {positions,rotation:group.rotation.y,ended:resumed&&loop===null};
    }""")
    assert all(result['positions']) and abs(result['rotation']-.7854)<.001 and result['ended'],result
    print('Mock XR events, no headset',result)
    b.close()
